"use client";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  api,
  auth,
  Project,
  Scenario,
  Recommendation,
  Trial,
} from "../lib/client";
import {
  ProjectFields,
  ProjectFilters,
  ImportPanel,
  DecisionHistory,
  ProfilePanel,
  AdminPanel,
  HelpPanel,
} from "../lib/workspace-panels";
import { projectFromForm, parseJSONField } from "../lib/forms";
import { StudyManager } from "../lib/study-manager";
import { copy } from "../lib/i18n";
import {
  ResearchDashboard,
  ResearchSummary,
  ResearchMetrics,
} from "../lib/research";
import { AccountRole, accountLabel, isResearcher } from "../lib/accounts";
import {
  GroundedEvidence,
  ContrastiveExplanation,
  CounterfactualExplanation,
} from "../lib/grounded-evidence";
import { View, viewPaths, viewForPath } from "../lib/navigation";
import { ProjectAnalytics, RecommendationCharts } from "../lib/analytics";

type ConsentDoc = {
  version: string;
  text: string;
  open: boolean;
  instrument?: {
    version: string;
    sus: {
      en: string[];
    };
    source: string;
  } | null;
};
type StudyStatus = {
  enrolled: boolean;
  withdrawn: boolean;
  blocked: boolean;
  period: number;
  total_periods: number;
};
const metrics = [
  "confidence",
  "trust",
  "understanding",
  "usefulness",
  "actionability",
  "mental_effort",
] as const;
function Icon({ kind }: { kind: string }) {
  const paths: Record<string, string> = {
    projects: "M3 5h7l2 3h9v12H3z",
    study: "M8 3h8M10 3v6l-6 10h16L14 9V3M8 15h8",
    administration: "M4 20V10h4v10m4 0V4h4v16m4 0V7",
    about: "M12 11v6m0-10v1M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0",
  };
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[kind] || paths.projects} />
    </svg>
  );
}
export default function Workspace({
  initialView = "projects",
  initialAuth = "login",
  initialProjectId,
  initialRunId,
}: {
  initialView?: View;
  initialAuth?: "login" | "signup" | "recover";
  initialProjectId?: string;
  initialRunId?: string;
}) {
  const t = copy.en;
  const [projectQuery, setProjectQuery] = useState("");
  const [compact, setCompact] = useState(false);
  const [editingScenario, setEditingScenario] = useState<Scenario | null>(null);
  const [historyKey, setHistoryKey] = useState(0);
  const [policies, setPolicies] = useState<{
    terms: { version: string; text: string };
    privacy: { version: string; text: string };
    registration_open: boolean;
    local_evaluation?: boolean;
  } | null>(null);
  const [view, setView] = useState<View>(initialView);
  const navigate = (next: View) => {
    setView(next);
    if (window.location.pathname !== viewPaths[next])
      window.history.pushState({}, "", viewPaths[next]);
  };
  useEffect(() => {
    const onPop = () => setView(viewForPath(window.location.pathname));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);
  const [signed, setSigned] = useState(false);
  const authenticationInProgress = useRef(false);
  const [role, setRole] = useState<AccountRole>("platform_user");
  const [loginWorkspace, setLoginWorkspace] = useState<
    "platform" | "researcher"
  >("platform");
  const researchAccess = signed && isResearcher(role);
  const [engine, setEngine] = useState(false);
  const [checkingEngine, setCheckingEngine] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState<Project | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [scenario, setScenario] = useState("");
  const [projectForm, setProjectForm] = useState(false);
  const [editing, setEditing] = useState<Project | null>(null);
  const [scenarioForm, setScenarioForm] = useState(false);
  const [authMode, setAuthMode] = useState<
    "login" | "signup" | "recover" | "reset"
  >(initialAuth);
  const [consent, setConsent] = useState<ConsentDoc | null>(null);
  const [study, setStudy] = useState<StudyStatus | null>(null);
  const [trial, setTrial] = useState<Trial | null>(null);
  const [results, setResults] = useState<Recommendation[]>([]);
  const [summary, setSummary] = useState<ResearchSummary | null>(null);
  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setBusy(false);
    }
  };
  const load = useCallback(async () => {
    const profile = await api<{
      role: AccountRole;
      preferences: { compact_view?: boolean };
      terms_required: boolean;
    }>("/me");
    setRole(profile.role);
    setCompact(!!profile.preferences?.compact_view);
    if (profile.terms_required) {
      setView("profile");
      setProjects([]);
      return;
    }
    setProjects(
      await api<Project[]>(
        "/projects" + (projectQuery ? "?" + projectQuery : ""),
      ),
    );
  }, [projectQuery]);
  useEffect(() => {
    api<{
      engine_ready: boolean;
    }>("/health")
      .then((h) => setEngine(h.engine_ready))
      .catch(() => setEngine(false))
      .finally(() => setCheckingEngine(false));
    api<typeof policies>("/policies")
      .then(setPolicies)
      .catch(() => setPolicies(null));
    if (!auth) return;
    const { data } = auth.auth.onAuthStateChange((event, session) => {
      if (event === "PASSWORD_RECOVERY") setAuthMode("reset");
      // A password-login event precedes the authoritative backend role check.
      // Do not expose connected navigation until that check finishes.
      if (authenticationInProgress.current && event !== "SIGNED_OUT") return;
      setSigned(!!session);
      if (!session && event !== "INITIAL_SESSION") {
        setRole("platform_user");
        setView("projects");
        setProjects([]);
        setCompact(false);
        setSelected(null);
        setResults([]);
        setTrial(null);
        setStudy(null);
        setSummary(null);
      }
    });
    return () => data.subscription.unsubscribe();
  }, []);
  useEffect(() => {
    if (signed) load().catch((e) => setError(e.message));
  }, [signed, load]);
  useEffect(() => {
    if (view === "study") {
      api<ConsentDoc>("/study/consent")
        .then(setConsent)
        .catch((e) => setError(e.message));
      if (signed)
        api<StudyStatus>("/study/status")
          .then(setStudy)
          .catch((e) => setError(e.message));
    }
  }, [view, signed]);
  async function openProject(p: Project) {
    setSelected(p);
    if (window.location.pathname !== `/projects/${p.id}`)
      window.history.pushState({}, "", `/projects/${p.id}`);
    setScenario("");
    setResults([]);
    setScenarios(await api<Scenario[]>(`/projects/${p.id}/scenarios`));
  }
  useEffect(() => {
    if (!signed) return;
    if (initialProjectId)
      run(async () => {
        await openProject(await api<Project>("/projects/" + initialProjectId));
      });
    if (initialRunId)
      run(async () => {
        const detail = await api<{
          project_id: string;
          scenario_id: string;
          recommendations: Recommendation[];
        }>("/runs/" + initialRunId);
        await openProject(await api<Project>("/projects/" + detail.project_id));
        setScenario(detail.scenario_id);
        setResults(detail.recommendations);
      });
  }, [signed, initialProjectId, initialRunId]);
  async function authenticate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    authenticationInProgress.current = true;
    await run(async () => {
      if (!auth) throw new Error(t.configured);
      if (authMode === "signup" && !policies?.registration_open)
        throw new Error(
          "Registration is closed until approved platform terms and privacy policies are configured.",
        );
      const email = String(f.get("email"));
      const password = String(f.get("password"));
      const redirectTo = window.location.origin;
      const result =
        authMode === "signup"
          ? await auth.auth.signUp({
              email,
              password,
              options: { emailRedirectTo: redirectTo },
            })
          : authMode === "recover"
            ? await auth.auth.resetPasswordForEmail(email, { redirectTo })
            : authMode === "reset"
              ? await auth.auth.updateUser({ password })
              : await auth.auth.signInWithPassword({ email, password });
      if (result.error) throw result.error;
      if (authMode === "login") {
        try {
          const profile = await api<{
            role: AccountRole;
          }>("/me");
          if (loginWorkspace === "researcher" && !isResearcher(profile.role)) {
            throw new Error(
              "This account does not have researcher access. Use Platform user login or contact your administrator.",
            );
          }
          setRole(profile.role);
          setSigned(true);
          setView(
            loginWorkspace === "researcher" ? "administration" : "projects",
          );
        } catch (error) {
          await auth.auth.signOut();
          throw error;
        }
      }
      setMessage(authMode === "reset" ? t.resetSuccess : t.authSuccess);
      if (authMode === "reset") setAuthMode("login");
    }).finally(() => {
      authenticationInProgress.current = false;
    });
  }
  async function saveProject(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    await run(async () => {
      const saved = await api<Project>(
        editing ? `/projects/${editing.id}` : "/projects",
        {
          method: editing ? "PUT" : "POST",
          body: JSON.stringify(projectFromForm(f)),
        },
      );
      setProjectForm(false);
      setEditing(null);
      await load();
      if (selected && editing?.id === selected.id) setSelected(saved);
    });
  }
  async function saveScenario(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    await run(async () => {
      if (!selected) return;
      const item = await api<Scenario>(
        editingScenario
          ? `/scenarios/${editingScenario.id}`
          : `/projects/${selected.id}/scenarios`,
        {
          method: editingScenario ? "PUT" : "POST",
          body: JSON.stringify({
            name: f.get("name"),
            context: parseJSONField(f.get("context"), "Context"),
            risks: parseJSONField(f.get("risks"), "Risks"),
            constraints: parseJSONField(f.get("constraints"), "Constraints"),
          }),
        },
      );
      setScenarios(
        editingScenario
          ? scenarios.map((s) => (s.id === item.id ? item : s))
          : [...scenarios, item],
      );
      setEditingScenario(null);
      setHistoryKey((k) => k + 1);
      setScenario(item.id);
      setScenarioForm(false);
    });
  }
  async function startTrial() {
    await run(async () => {
      const start = await api<{
        id: string;
      }>("/study/trials", {
        method: "POST",
        body: JSON.stringify({}),
      });
      setTrial(await api<Trial>(`/study/trials/${start.id}`));
    });
  }
  async function evaluate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    await run(async () => {
      if (!trial) return;
      const ratings = Object.fromEntries(
        metrics.map((k) => [k, Number(f.get(k))]),
      );
      const sus =
        trial.period === 2
          ? Array.from({ length: 10 }, (_, i) => Number(f.get(`sus${i}`)))
          : null;
      await api(`/study/trials/${trial.id}/evaluation`, {
        method: "POST",
        body: JSON.stringify({
          ...ratings,
          language: "en",
          completed: f.get("completed") === "on",
          sus,
        }),
      });
      setTrial(null);
      setStudy(await api<StudyStatus>("/study/status"));
    });
  }
  useEffect(() => {
    if (trial)
      api(`/study/trials/${trial.id}/events`, {
        method: "POST",
        body: JSON.stringify({
          name: "recommendation_opened",
          idempotency_key: `view-${trial.id}`,
        }),
      }).catch((e) => setError(e.message));
  }, [trial?.id]);
  function record(name: string) {
    if (trial)
      api(`/study/trials/${trial.id}/events`, {
        method: "POST",
        body: JSON.stringify({ name, idempotency_key: crypto.randomUUID() }),
      }).catch((e) => setError(e.message));
  }
  function recommendationList(items: Recommendation[]) {
    return (
      <ol className="recommendations">
        {items.map((r, i) => (
          <li key={r.id}>
            <div className="recommendation-heading">
              <span className="rank">{i + 1}</span>
              <h3>{r.title}</h3>
              <code>{r.id}</code>
              {r.score !== undefined && (
                <strong className="score">{String(r.score)}</strong>
              )}
            </div>
            {r.decomposition && (
              <div className="decomposition">
                <h4>{t.decomposition}</h4>
                <dl>
                  {Object.entries(r.decomposition).map(([k, v]) => (
                    <div key={k}>
                      <dt>{k}</dt>
                      <dd>
                        <span className="score-bar" aria-hidden="true">
                          <span
                            style={{
                              width: `${(Math.abs(v) / Math.max(...Object.values(r.decomposition || {}).map(Math.abs), 1e-12)) * 100}%`,
                              background: v < 0 ? "#a74b38" : "var(--teal)",
                            }}
                          />
                        </span>
                        {String(v)}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>
            )}
            {r.explanation && <p>{r.explanation}</p>}
            {r.evidence && (
              <details
                onToggle={(e) => {
                  if (e.currentTarget.open) record("evidence_opened");
                }}
              >
                <summary>{t.evidence}</summary>
                {r.evidence.map((ev, j) => (
                  <GroundedEvidence key={j} evidence={ev} />
                ))}
              </details>
            )}
            {r.contrastive && (
              <details>
                <summary>{t.contrastive}</summary>
                <ContrastiveExplanation raw={r.contrastive} />
              </details>
            )}
            {r.counterfactual && (
              <details
                onToggle={(e) => {
                  if (e.currentTarget.open) record("counterfactual_opened");
                }}
              >
                <summary>{t.counterfactual}</summary>
                <CounterfactualExplanation raw={r.counterfactual} />
              </details>
            )}
          </li>
        ))}
      </ol>
    );
  }
  return (
    <div className={compact ? "shell compact" : "shell"}>
      <a className="skip" href="#main">
        {"Skip to content"}
      </a>
      <aside className="sidebar">
        <a className="brand" href="/">
          <span className="brand-symbol" aria-hidden="true">
            X<span>R</span>
          </span>
          <span>
            Project<span className="brand-xrs">XRS</span>
            <small>RESEARCH / DECISIONS</small>
          </span>
        </a>
        <div className="workspace-label">{t.workspace}</div>
        <nav aria-label={t.workspace}>
          {(
            [
              "projects",
              ...(!signed || role === "participant" || researchAccess
                ? ["study"]
                : []),
              ...(researchAccess ? ["administration"] : []),
              ...(signed ? ["profile"] : []),
              ...(signed && role === "administrator" ? ["admin"] : []),
              "help",
              "about",
            ] as View[]
          ).map((v) => (
            <button
              key={v}
              className={view === v ? "nav-item active" : "nav-item"}
              aria-current={view === v ? "page" : undefined}
              onClick={() => {
                navigate(v);
                setError("");
                setMessage("");
              }}
            >
              <Icon kind={v} />
              {t[v]}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="version">
            ProjectXRS <span>v2.1</span>
          </div>
          <p>{t.privacy}</p>
          <div className="account">
            <span className="avatar">{signed ? "U" : "·"}</span>
            <span>
              {signed ? t.authenticated : t.local}
              <small>{signed ? accountLabel(role) : "ProjectXRS"}</small>
            </span>
            {signed && (
              <button
                className="text-button"
                onClick={() =>
                  run(async () => {
                    await api("/me/revoke-sessions", { method: "POST" });
                    await auth?.auth.signOut({ scope: "global" });
                  })
                }
              >
                {t.signOut}
              </button>
            )}
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <span className="breadcrumb">
            ProjectXRS <span>/</span> {t[view]}
          </span>
          <div className="topbar-actions">
            {signed ? (
              <>
                <span className="account-type">{accountLabel(role)}</span>
                <button
                  className="mobile-signout"
                  onClick={() =>
                    run(async () => {
                      await api("/me/revoke-sessions", { method: "POST" });
                      await auth?.auth.signOut({ scope: "global" });
                    })
                  }
                >
                  Sign out
                </button>
              </>
            ) : (
              <button
                className="login-link"
                onClick={() => {
                  setView("projects");
                  setAuthMode("login");
                  document
                    .getElementById("account-access")
                    ?.scrollIntoView({ behavior: "smooth", block: "center" });
                }}
              >
                {"Log in"}
              </button>
            )}
          </div>
        </header>
        <main id="main" tabIndex={-1} aria-busy={busy}>
          <div className="notifications" aria-live="polite">
            {busy && <p className="notice">{t.loading}</p>}
            {message && <p className="notice success">{message}</p>}
          </div>
          {error && (
            <p className="notice error" role="alert">
              {error}
            </p>
          )}
          {view === "projects" && (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">PROJECT MANAGEMENT / XRS</p>
                  <h1>{t.title}</h1>
                  <p className="lede">{t.intro}</p>
                </div>
                <div className="actions">
                  <button
                    className="primary"
                    disabled={!signed || busy}
                    onClick={() => {
                      setEditing(null);
                      setProjectForm(true);
                    }}
                  >
                    ＋ {t.create}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      const panel = document.getElementById("project-import");
                      panel?.scrollIntoView({
                        behavior: "smooth",
                        block: "start",
                      });
                      panel?.focus();
                    }}
                  >
                    Import Projects
                  </button>
                </div>
              </div>
              <div className={`engine-banner ${engine ? "connected" : ""}`}>
                <span className="engine-icon" aria-hidden="true">
                  ⌘
                </span>
                <div>
                  <strong>
                    {checkingEngine
                      ? "Connecting to the scientific engine"
                      : engine
                        ? t.ready
                        : t.engineTitle}
                  </strong>
                  <p>
                    {checkingEngine
                      ? "The service may take a few minutes to wake up after inactivity. Recommendations remain locked until validation completes."
                      : engine
                        ? "ProjectXRS v2.1"
                        : t.engineBody}
                  </p>
                </div>
                <span className="engine-label">
                  {checkingEngine
                    ? "Checking availability…"
                    : engine
                      ? t.ready
                      : t.pending}
                </span>
              </div>
              {(!signed || authMode === "reset") && (
                <section
                  className="auth-section"
                  id="account-access"
                  aria-label={"Account access"}
                >
                  <div>
                    <p className="eyebrow">{"SECURE ACCOUNT ACCESS"}</p>
                    <h2>
                      {authMode === "signup"
                        ? t.signUp
                        : authMode === "recover"
                          ? t.recover
                          : authMode === "reset"
                            ? t.reset
                            : t.signIn}
                    </h2>
                    <p>
                      {loginWorkspace === "platform"
                        ? "Manage your projects, define scenarios and use knowledge-grounded decision support."
                        : "Access study administration, participant progress and research exports. Researcher access is assigned by an administrator."}
                    </p>
                    <div className="access-summary">
                      <strong>
                        {"Separate workspaces. Verified permissions."}
                      </strong>
                      <p>
                        {
                          "Platform accounts cannot access participant records or research exports. Study participant accounts retain their assigned experimental conditions."
                        }
                      </p>
                    </div>
                    {!auth && (
                      <p className="configuration-note">{t.configured}</p>
                    )}
                  </div>
                  <form onSubmit={authenticate}>
                    {authMode === "login" && (
                      <fieldset className="access-options">
                        <legend>{"Sign in to"}</legend>
                        {(["platform", "researcher"] as const).map((option) => (
                          <label
                            key={option}
                            className={
                              loginWorkspace === option ? "selected" : ""
                            }
                          >
                            <input
                              type="radio"
                              name="workspace"
                              value={option}
                              checked={loginWorkspace === option}
                              onChange={() => setLoginWorkspace(option)}
                            />
                            {option === "platform"
                              ? "Platform user"
                              : "Researcher"}
                          </label>
                        ))}
                      </fieldset>
                    )}
                    {authMode === "signup" && (
                      <p className="helper">
                        {
                          "New accounts are created as Platform users. Researcher privileges require administrator approval."
                        }
                      </p>
                    )}
                    {authMode === "signup" && (
                      <>
                        <details>
                          <summary>
                            {policies?.local_evaluation
                              ? "Local testing and privacy notice"
                              : "Platform terms and privacy"}
                          </summary>
                          <p className="policy-text">
                            {policies?.terms.text ||
                              "Approved terms have not been configured. Registration is closed."}
                          </p>
                          <p className="policy-text">
                            {policies?.privacy.text ||
                              "Approved privacy policy has not been configured."}
                          </p>
                        </details>
                        <label className="checkbox">
                          <input
                            name="terms"
                            type="checkbox"
                            required
                            disabled={!policies?.registration_open}
                          />
                          {policies?.local_evaluation
                            ? "I acknowledge the local technical testing and privacy notice. This does not enroll me in research."
                            : "I accept the platform terms and privacy notice. This does not enroll me in research."}
                        </label>
                      </>
                    )}
                    {authMode !== "reset" && (
                      <label>
                        {t.email}
                        <input
                          name="email"
                          type="email"
                          autoComplete="email"
                          required
                          maxLength={254}
                        />
                      </label>
                    )}
                    {authMode !== "recover" && (
                      <label>
                        {t.password}
                        <input
                          name="password"
                          type="password"
                          autoComplete={
                            authMode === "login"
                              ? "current-password"
                              : "new-password"
                          }
                          required
                          minLength={authMode === "login" ? 1 : 12}
                        />
                      </label>
                    )}
                    <button
                      className="primary"
                      disabled={
                        !auth ||
                        busy ||
                        (authMode === "signup" && !policies?.registration_open)
                      }
                    >
                      {authMode === "signup"
                        ? t.signUp
                        : authMode === "recover"
                          ? t.recover
                          : authMode === "reset"
                            ? t.reset
                            : `${t.signIn} · ${loginWorkspace === "researcher" ? "Researcher" : "Platform"}`}
                    </button>
                    <div className="auth-links">
                      <button
                        type="button"
                        className="text-button"
                        onClick={() => {
                          setLoginWorkspace("platform");
                          setAuthMode(
                            authMode === "signup" ? "login" : "signup",
                          );
                        }}
                      >
                        {authMode === "signup" ? t.signIn : t.signUp}
                      </button>
                      <button
                        type="button"
                        className="text-button"
                        onClick={() => setAuthMode("recover")}
                      >
                        {t.recover}
                      </button>
                    </div>
                  </form>
                </section>
              )}
              {projectForm && (
                <section className="form-panel">
                  <h2>{editing ? t.edit : t.create}</h2>
                  <form onSubmit={saveProject}>
                    <ProjectFields initial={editing} />
                    <div className="actions">
                      <button className="primary" disabled={busy}>
                        {t.save}
                      </button>
                      <button
                        type="button"
                        onClick={() => setProjectForm(false)}
                      >
                        {t.cancel}
                      </button>
                    </div>
                  </form>
                </section>
              )}
              <section className="project-section">
                <div className="section-heading">
                  <h2>
                    {t.projects}{" "}
                    <span className="count">{projects.length}</span>
                  </h2>
                </div>
                <ProjectFilters onApply={setProjectQuery} />
                <ImportPanel enabled={signed} onImported={load} />
                {!projects.length ? (
                  <div className="empty-state">
                    <div className="empty-diagram" aria-hidden="true">
                      <span />
                      <span />
                      <span />
                    </div>
                    <h3>{t.empty}</h3>
                    <p>{t.emptyBody}</p>
                    <button
                      disabled={!signed || busy}
                      onClick={() => {
                        setEditing(null);
                        setProjectForm(true);
                      }}
                    >
                      {t.create}
                    </button>
                  </div>
                ) : (
                  <div className="project-list">
                    {projects.map((p) => (
                      <article
                        key={p.id}
                        className={
                          selected?.id === p.id
                            ? "project-row selected"
                            : "project-row"
                        }
                      >
                        <button
                          className="project-open"
                          onClick={() => run(() => openProject(p))}
                        >
                          <Icon kind="projects" />
                          <span>
                            <strong>{p.name}</strong>
                            <small>
                              {p.description || "—"} · {p.status} ·{" "}
                              {p.project_type || "Type not specified"} ·{" "}
                              {p.phase || "Phase not specified"}
                            </small>
                          </span>
                        </button>
                        <div className="row-actions">
                          <button
                            onClick={() =>
                              run(async () => {
                                const updated = await api<Project>(
                                  `/projects/${p.id}/status?status=${p.status === "archived" ? "active" : "archived"}`,
                                  { method: "PATCH" },
                                );
                                if (selected?.id === p.id) setSelected(updated);
                                await load();
                              })
                            }
                          >
                            {p.status === "archived" ? "Restore" : "Archive"}
                          </button>
                          <button
                            onClick={() => {
                              setEditing(p);
                              setProjectForm(true);
                            }}
                          >
                            {t.edit}
                          </button>
                          <button
                            className="danger"
                            onClick={() => {
                              if (window.confirm(t.deletePrompt))
                                run(async () => {
                                  await api(`/projects/${p.id}`, {
                                    method: "DELETE",
                                  });
                                  if (selected?.id === p.id) {
                                    setSelected(null);
                                    setScenarios([]);
                                    setScenario("");
                                    setResults([]);
                                    navigate("projects");
                                  }
                                  await load();
                                });
                            }}
                          >
                            {t.remove}
                          </button>
                        </div>
                      </article>
                    ))}
                  </div>
                )}
              </section>
              {selected && (
                <section className="scenario-section">
                  <div className="section-heading">
                    <div>
                      <p className="eyebrow">{selected.name}</p>
                      <h2>{t.scenarios}</h2>
                    </div>
                    <button
                      onClick={() => {
                        setEditingScenario(null);
                        setScenarioForm(!scenarioForm);
                      }}
                    >
                      {t.newScenario}
                    </button>
                  </div>
                  {scenarioForm && (
                    <form
                      key={editingScenario?.id || "new-scenario"}
                      className="form-panel"
                      onSubmit={saveScenario}
                    >
                      <label>
                        {t.scenarioName}
                        <input
                          name="name"
                          defaultValue={editingScenario?.name}
                          required
                          maxLength={160}
                        />
                      </label>
                      <div className="form-columns">
                        <label>
                          {t.context}
                          <textarea
                            name="context"
                            required
                            defaultValue={JSON.stringify(
                              editingScenario?.context || {},
                              null,
                              2,
                            )}
                            rows={5}
                          />
                          <small>{t.contextHelp}</small>
                        </label>
                        <label>
                          {t.risks}
                          <textarea
                            name="risks"
                            required
                            defaultValue={JSON.stringify(
                              editingScenario?.risks || [],
                              null,
                              2,
                            )}
                            rows={5}
                          />
                          <small>{t.riskHelp}</small>
                        </label>
                        <label>
                          {t.constraints}
                          <textarea
                            name="constraints"
                            required
                            defaultValue={JSON.stringify(
                              editingScenario?.constraints || {},
                              null,
                              2,
                            )}
                            rows={5}
                          />
                          <small>{t.contextHelp}</small>
                        </label>
                      </div>
                      <button className="primary" disabled={busy}>
                        {editingScenario
                          ? "Save new scenario version"
                          : t.newScenario}
                      </button>
                    </form>
                  )}
                  <label>
                    {t.scenarios}
                    <select
                      value={scenario}
                      onChange={(e) => {
                        setScenario(e.target.value);
                        setResults([]);
                      }}
                    >
                      <option value="">—</option>
                      {scenarios.map((s) => (
                        <option value={s.id} key={s.id}>
                          {s.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <div className="actions">
                    <button
                      disabled={!scenario}
                      onClick={() => {
                        setEditingScenario(
                          scenarios.find((s) => s.id === scenario) || null,
                        );
                        setScenarioForm(true);
                      }}
                    >
                      Edit scenario as new version
                    </button>
                  </div>
                  {role !== "participant" && (
                    <DecisionHistory
                      key={historyKey}
                      projectId={selected.id}
                      scenarioId={scenario}
                      enabled={engine && selected.status === "active"}
                      onResults={setResults}
                    />
                  )}
                  {role !== "participant" && (
                    <ProjectAnalytics
                      projectId={selected.id}
                      scenarios={scenarios}
                      results={results}
                      active={selected.status === "active"}
                      onLoaded={() => openProject(selected)}
                    />
                  )}
                  {role !== "participant" && (
                    <RecommendationCharts results={results} />
                  )}
                  {recommendationList(results)}
                </section>
              )}
              <section className="protocol-strip">
                <div>
                  <p className="eyebrow">{t.protocol}</p>
                  <h2>{t.conditions}</h2>
                </div>
                <ol>
                  <li>
                    <strong>A</strong>
                    {t.a}
                  </li>
                  <li>
                    <strong>B</strong>
                    {t.b}
                  </li>
                  <li>
                    <strong>C</strong>
                    {t.c}
                  </li>
                </ol>
                <p>{t.sequence}</p>
              </section>
            </>
          )}
          {view === "study" && (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">{t.protocol}</p>
                  <h1>{t.study}</h1>
                  <p className="lede">{t.trialHelp}</p>
                </div>
              </div>
              {!consent?.open && <p className="notice">{t.closed}</p>}
              {!signed && <p>{t.authHelp}</p>}
              {signed && role !== "participant" && (
                <p className="notice">
                  {
                    "This workspace is reserved for study participant accounts. Platform users use the Projects workspace; researchers use Research administration."
                  }
                </p>
              )}
              {signed && role === "participant" && !study?.enrolled && (
                <section className="consent-panel">
                  <h2>{t.consent}</h2>
                  <div className="consent-text">
                    {consent?.text || t.closed}
                  </div>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      run(async () => {
                        await api("/study/consent", {
                          method: "POST",
                          body: JSON.stringify({
                            accepted: true,
                            version: consent?.version,
                          }),
                        });
                        setStudy(await api<StudyStatus>("/study/status"));
                      });
                    }}
                  >
                    <label className="checkbox">
                      <input
                        type="checkbox"
                        required
                        disabled={!consent?.open}
                      />
                      {t.accept}
                    </label>
                    <button
                      className="primary"
                      disabled={!consent?.open || busy}
                    >
                      {t.enroll}
                    </button>
                  </form>
                </section>
              )}
              {study?.blocked && (
                <section className="form-panel">
                  <p className="notice error" role="alert">
                    This study session is blocked after an integrity failure. No
                    further responses can be submitted. Contact the researcher;
                    withdrawal remains available.
                  </p>
                  {!study.withdrawn && (
                    <button
                      className="danger"
                      onClick={() => {
                        if (window.confirm("Withdraw from the study?"))
                          run(async () => {
                            await api("/study/consent", { method: "DELETE" });
                            setStudy(await api<StudyStatus>("/study/status"));
                            setTrial(null);
                          });
                      }}
                    >
                      Withdraw consent
                    </button>
                  )}
                </section>
              )}
              {study?.enrolled && !study.withdrawn && !study.blocked && (
                <>
                  <div
                    className="study-progress"
                    aria-label={`${t.period} ${Math.min(study.period + 1, 3)} / 3`}
                  >
                    {[0, 1, 2].map((n) => (
                      <span
                        className={n <= study.period ? "reached" : ""}
                        key={n}
                      >
                        {t.period} {n + 1}
                      </span>
                    ))}
                  </div>
                  {study.period >= 3 ? (
                    <p className="notice success">{t.complete}</p>
                  ) : !trial ? (
                    <section className="form-panel">
                      <p>
                        Your task is selected from the approved frozen study
                        package. Professional projects are not used in this
                        experiment.
                      </p>
                      <button
                        className="primary"
                        disabled={!consent?.open || busy}
                        onClick={startTrial}
                      >
                        {t.start}
                      </button>
                    </section>
                  ) : (
                    <>
                      <div className="trial-heading">
                        <h2>
                          {t.period} {trial.period + 1} / 3
                        </h2>
                        <span>
                          {t[trial.condition.toLowerCase() as "a" | "b" | "c"]}
                        </span>
                      </div>
                      <p className="notice">{trial.instruction}</p>
                      <div className="actions">
                        <button
                          onClick={() =>
                            run(async () => {
                              await api(
                                `/study/trials/${trial.id}/${trial.paused ? "resume" : "pause"}`,
                                { method: "POST" },
                              );
                              setTrial({ ...trial, paused: !trial.paused });
                            })
                          }
                        >
                          {trial.paused ? "Resume task" : "Pause task"}
                        </button>
                        <button
                          className="danger"
                          onClick={() => {
                            if (
                              window.confirm(
                                "Abandon this task? It cannot be silently restarted.",
                              )
                            )
                              run(async () => {
                                await api(`/study/trials/${trial.id}/abandon`, {
                                  method: "POST",
                                });
                                setTrial(null);
                                setMessage(
                                  "Task abandoned. Contact the researcher for the approved next step.",
                                );
                              });
                          }}
                        >
                          Abandon task
                        </button>
                      </div>
                      {!trial.paused ? (
                        recommendationList(trial.recommendations)
                      ) : (
                        <p className="notice">
                          Task paused. Resume to view recommendations and submit
                          responses.
                        </p>
                      )}
                      <section className="form-panel">
                        <h2>{t.evaluation}</h2>
                        <p>{t.scale}</p>
                        <form onSubmit={evaluate}>
                          <div className="rating-grid">
                            {metrics.map((k) => (
                              <label key={k}>
                                {t[k]}
                                <select name={k} required defaultValue="">
                                  <option value="">—</option>
                                  {[1, 2, 3, 4, 5, 6, 7].map((v) => (
                                    <option key={v}>{v}</option>
                                  ))}
                                </select>
                              </label>
                            ))}
                          </div>
                          <label className="checkbox">
                            <input type="checkbox" name="completed" />
                            {t.completed}
                          </label>
                          {trial.period === 2 && (
                            <>
                              <h3>{t.sus}</h3>
                              <p>{t.susHelp}</p>
                              {Array.from({ length: 10 }, (_, i) => (
                                <label key={i}>
                                  {consent?.instrument?.sus.en[i] ||
                                    `SUS ${i + 1}`}
                                  <select
                                    name={`sus${i}`}
                                    required
                                    defaultValue=""
                                  >
                                    <option value="">—</option>
                                    {[1, 2, 3, 4, 5].map((v) => (
                                      <option key={v}>{v}</option>
                                    ))}
                                  </select>
                                </label>
                              ))}
                            </>
                          )}
                          <button
                            className="primary"
                            disabled={
                              busy ||
                              trial.paused ||
                              (trial.period === 2 && !consent?.instrument)
                            }
                          >
                            {t.submit}
                          </button>
                        </form>
                      </section>
                    </>
                  )}
                  <button
                    className="text-button danger"
                    onClick={() => {
                      if (window.confirm(t.withdraw))
                        run(async () => {
                          await api("/study/consent", { method: "DELETE" });
                          setStudy(await api<StudyStatus>("/study/status"));
                          setTrial(null);
                        });
                    }}
                  >
                    {t.withdraw}
                  </button>
                </>
              )}
              {study?.withdrawn && <p className="notice">{t.withdraw}</p>}
            </>
          )}
          {view === "administration" && researchAccess && (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">RESEARCH / ADMIN</p>
                  <h1>{t.administration}</h1>
                  <p className="lede">{t.sequence}</p>
                </div>
              </div>
              <StudyManager administrator={role === "administrator"} />
              <div className="actions">
                <button
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      const data = await api("/research/export/aggregate");
                      const url = URL.createObjectURL(
                        new Blob([JSON.stringify(data, null, 2)], {
                          type: "application/json",
                        }),
                      );
                      const link = document.createElement("a");
                      link.href = url;
                      link.download = "projectxrs-aggregate.json";
                      link.click();
                      URL.revokeObjectURL(url);
                    })
                  }
                >
                  {t.aggregateExport}
                </button>
                <button
                  onClick={() =>
                    run(async () => setSummary(await api("/research/summary")))
                  }
                  disabled={busy}
                >
                  {t.reload}
                </button>
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      const data = await api("/research/export");
                      const link = document.createElement("a");
                      const url = URL.createObjectURL(
                        new Blob([JSON.stringify(data, null, 2)], {
                          type: "application/json",
                        }),
                      );
                      link.href = url;
                      link.download = "projectxrs-research.json";
                      link.click();
                      URL.revokeObjectURL(url);
                    })
                  }
                >
                  {t.export}
                </button>
              </div>
              {summary ? (
                <>
                  <ResearchDashboard data={summary} />
                  <ResearchMetrics />
                </>
              ) : (
                <p>{t.noData}</p>
              )}
            </>
          )}
          {view === "profile" && signed && (
            <ProfilePanel
              onSaved={async () => {
                await load();
                setError("");
              }}
            />
          )}
          {!signed && ["profile", "admin", "administration"].includes(view) && (
            <section className="form-panel">
              <h1>Sign in required</h1>
              <p>Use an authorized account to open this workspace.</p>
              <button className="primary" onClick={() => navigate("projects")}>
                Open account access
              </button>
            </section>
          )}
          {view === "admin" && signed && role === "administrator" && (
            <AdminPanel />
          )}
          {view === "help" && <HelpPanel />}
          {view === "about" && (
            <section className="about">
              <p className="eyebrow">PROJECTXRS / SCIENTIFIC SOFTWARE</p>
              <h1>
                Knowledge-grounded.
                <br />
                Context-aware.
                <br />
                <em>Explainable.</em>
              </h1>
              <p className="lede">{t.researchDescription}</p>
              <div className="authors">
                <p>Jhon Wilder Sanchez Obando</p>
                <p>Nestor Dario Duque Mendez</p>
                <p>Luis Ariosto Serna Cardona</p>
              </div>
              <h2>{t.status}</h2>
              <p>
                {checkingEngine
                  ? "Checking scientific engine availability…"
                  : engine
                    ? t.ready
                    : t.pending}
              </p>
              <p>{t.engineBody}</p>
              <a
                href="https://github.com/jhnsanchez85-tech/Project-XRS"
                target="_blank"
                rel="noreferrer"
              >
                Project-XRS / GitHub
              </a>
            </section>
          )}
          <footer>
            <span>ProjectXRS</span>
            <p>{t.researchDescription}</p>
            <span>English</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
