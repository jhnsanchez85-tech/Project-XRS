"use client";
import { FormEvent, useEffect, useState, useRef } from "react";
import {
  api,
  auth,
  download,
  Project,
  Scenario,
  Recommendation,
} from "./client";
import { accountLabel, AccountRole } from "./accounts";
import { OperationalPerformance } from "./operational-performance";

export function ProjectFields({ initial }: { initial?: Project | null }) {
  return (
    <>
      <label>
        Project name
        <input
          name="name"
          required
          maxLength={160}
          defaultValue={initial?.name}
        />
      </label>
      <label>
        Description
        <textarea
          name="description"
          rows={3}
          maxLength={4000}
          defaultValue={initial?.description}
        />
      </label>
      <div className="form-columns">
        <label>
          Project type
          <input
            name="project_type"
            maxLength={80}
            defaultValue={initial?.project_type}
          />
        </label>
        <label>
          Phase
          <input name="phase" maxLength={80} defaultValue={initial?.phase} />
        </label>
        <label>
          Responsible person
          <input
            name="responsible"
            maxLength={160}
            defaultValue={initial?.responsible}
          />
        </label>
      </div>
      <label>
        Objectives
        <textarea
          name="objectives"
          maxLength={4000}
          rows={3}
          defaultValue={initial?.objectives}
        />
      </label>
      <div className="form-columns">
        <label>
          Start date
          <input
            name="start_date"
            type="date"
            defaultValue={initial?.start_date || ""}
          />
        </label>
        <label>
          End date
          <input
            name="end_date"
            type="date"
            defaultValue={initial?.end_date || ""}
          />
        </label>
      </div>
      <label>
        Operational constraints
        <textarea
          name="operational_constraints"
          rows={3}
          defaultValue={JSON.stringify(
            initial?.operational_constraints || {},
            null,
            2,
          )}
        />
        <small>
          JSON object with text values. These project fields are operational
          records; only explicitly mapped scenario inputs are sent to the
          scientific engine.
        </small>
      </label>
    </>
  );
}

export function ProjectFilters({
  onApply,
}: {
  onApply: (query: string) => void;
}) {
  return (
    <form
      className="project-filters"
      onSubmit={(e) => {
        e.preventDefault();
        const form = new FormData(e.currentTarget);
        const params = new URLSearchParams();
        for (const key of ["q", "status", "project_type", "phase"])
          if (form.get(key)) params.set(key, String(form.get(key)));
        onApply(params.toString());
      }}
    >
      <label>
        Search projects
        <input name="q" type="search" maxLength={160} />
      </label>
      <label>
        Status
        <select name="status">
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="archived">Archived</option>
        </select>
      </label>
      <label>
        Type
        <input name="project_type" maxLength={80} />
      </label>
      <label>
        Phase
        <input name="phase" maxLength={80} />
      </label>
      <button>Apply filters</button>
    </form>
  );
}

type Preview = {
  id: string;
  status: string;
  rows: Partial<Project>[];
  already_imported: boolean;
  conflicts: {
    row: number;
    kind: "exact_duplicate" | "same_name";
    message: string;
  }[];
};
export function ImportPanel({
  enabled,
  onImported,
}: {
  enabled: boolean;
  onImported: () => Promise<void>;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const selectedFormat = useRef<string | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState<number[]>([]);
  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed");
    } finally {
      setBusy(false);
    }
  };
  return (
    <section
      className="import-panel"
      id="project-import"
      tabIndex={-1}
      aria-label="Project import workflow"
    >
      <div>
        <h3>Import projects</h3>
        <ol aria-label="Import steps">
          <li>Download a template and replace the fictional example row.</li>
          <li>Select a CSV, XLSX or JSON file.</li>
          <li>Review validated records and resolve duplicate names.</li>
          <li>Confirm the selected records to create your projects.</li>
          <li>Read the import summary and open your projects.</li>
        </ol>
        {!enabled && (
          <p className="notice" role="status">
            Sign in to enable CSV, XLSX and JSON imports. Your files are
            imported into your own project workspace.{" "}
            <a href="/login">Open sign in</a>.
          </p>
        )}
        <p className="helper">
          Upload CSV, XLSX or JSON. Review every row before confirming.
          Identical files and project rows are not silently imported twice.
          Maximum 2 MiB and 100 rows. English and Spanish column names are
          accepted. Confirming the preview creates the projects directly; no
          manual project form is required.
        </p>
        <p className="helper">
          Required: name (1–160 characters). Dates: YYYY-MM-DD, end on or after
          start. Type and phase are optional operational labels (up to 80
          characters), not scientific engine codes. Constraints must be a JSON
          object with up to 30 text values. Project imports do not generate
          recommendations.
        </p>
        <div
          className="actions"
          role="group"
          aria-label="Import a project file"
        >
          {["xlsx", "csv", "json"].map((format) => (
            <button
              type="button"
              className="primary"
              key={format}
              disabled={!enabled || busy}
              onClick={() => {
                selectedFormat.current = format;
                if (fileInput.current) {
                  fileInput.current.accept = "." + format;
                  fileInput.current.click();
                }
              }}
            >
              Import {format.toUpperCase()}
            </button>
          ))}
        </div>
        <details open>
          <summary>Download templates and examples</summary>
          <div className="actions">
            {["csv", "xlsx", "json"].map((format) => (
              <button
                key={format}
                disabled={!enabled || busy}
                onClick={() =>
                  run(() =>
                    download(
                      "/imports/template?format=" + format,
                      "projectxrs-template." + format,
                    ),
                  )
                }
              >
                Download {format.toUpperCase()} template
              </button>
            ))}
          </div>
          <p>
            Technical examples (fictional inputs only):{" "}
            <a href="/examples/technical-projects.json" download>
              Download example JSON
            </a>
            {" · "}
            <a href="/examples/technical-projects.csv" download>
              Download example CSV
            </a>
            . Import, review the preview, then confirm.
          </p>
        </details>
        <input
          ref={fileInput}
          hidden
          aria-label="Import projects"
          type="file"
          accept=".csv,.xlsx,.json"
          disabled={!enabled || busy}
          onChange={(e) => {
            const file = e.target.files?.[0];
            setPreview(null);
            if (file)
              run(async () => {
                if (
                  selectedFormat.current &&
                  !file.name
                    .toLowerCase()
                    .endsWith("." + selectedFormat.current)
                )
                  throw new Error(
                    "Select a ." +
                      selectedFormat.current +
                      " file for this import button.",
                  );
                if (file.size > 2 * 1024 * 1024)
                  throw new Error("Maximum import size is 2 MiB");
                const form = new FormData();
                form.set("file", file);
                const result = await api<Preview>("/imports/preview", {
                  method: "POST",
                  body: form,
                });
                setPreview(result);
                setSelected(
                  result.rows
                    .map((_, i) => i + 1)
                    .filter(
                      (row) => !result.conflicts?.some((c) => c.row === row),
                    ),
                );
              });
            e.target.value = "";
          }}
        />
        {error && (
          <p role="alert" className="notice error">
            {error}
          </p>
        )}
        {busy && (
          <p role="status">
            Processing import… Please wait before selecting another file.
          </p>
        )}
        {message && (
          <p role="status" className="notice success">
            {message}
          </p>
        )}
        {preview && (
          <>
            <h3>Import preview · {preview.rows.length} rows</h3>
            <p className="notice">
              Validation passed. {selected.length} records selected. Identical
              content is skipped. Same-name records are unchecked by default;
              select one only to keep it as a separate project. Existing
              projects are never overwritten.
            </p>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Row</th>
                    <th scope="col">Import</th>
                    <th scope="col">Name</th>
                    <th scope="col">Type</th>
                    <th scope="col">Phase</th>
                    <th scope="col">Status</th>
                    <th scope="col">Dates</th>
                    <th scope="col">Validation / conflicts</th>
                  </tr>
                </thead>
                <tbody>
                  {preview.rows.map((row, i) => (
                    <tr key={i}>
                      <td>{i + 1}</td>
                      <td>
                        <input
                          type="checkbox"
                          aria-label={`Import row ${i + 1}`}
                          disabled={
                            busy ||
                            preview.already_imported ||
                            preview.conflicts?.some(
                              (c) =>
                                c.row === i + 1 && c.kind === "exact_duplicate",
                            )
                          }
                          checked={selected.includes(i + 1)}
                          onChange={(e) =>
                            setSelected((current) =>
                              e.target.checked
                                ? [...current, i + 1]
                                : current.filter((n) => n !== i + 1),
                            )
                          }
                        />
                      </td>
                      <td>{row.name}</td>
                      <td>{row.project_type || "—"}</td>
                      <td>{row.phase || "—"}</td>
                      <td>{row.status || "active"}</td>
                      <td>
                        {row.start_date || "—"} / {row.end_date || "—"}
                      </td>
                      <td>
                        {preview.conflicts?.find((c) => c.row === i + 1)
                          ?.message || "Valid"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {preview.already_imported ? (
              <p className="notice">
                This file has already been confirmed. No duplicate projects were
                added.
              </p>
            ) : (
              <button
                className="primary"
                disabled={busy || !selected.length}
                onClick={() =>
                  run(async () => {
                    const result = await api<{
                      imported: number;
                      duplicates: number;
                      skipped: number;
                    }>(`/imports/${preview.id}/confirm`, {
                      method: "POST",
                      body: JSON.stringify({
                        selected_rows: selected,
                        allow_name_conflicts: selected.filter((row) =>
                          preview.conflicts?.some(
                            (c) => c.row === row && c.kind === "same_name",
                          ),
                        ),
                      }),
                    });
                    setMessage(
                      `${result.imported} projects imported; ${result.duplicates || 0} duplicate rows skipped.${result.skipped ? ` ${result.skipped} unselected rows skipped.` : ""}`,
                    );
                    setPreview(null);
                    await onImported();
                  })
                }
              >
                Confirm import
              </button>
            )}
            <button disabled={busy} onClick={() => setPreview(null)}>
              Dismiss preview
            </button>
          </>
        )}
      </div>
    </section>
  );
}

export type Version = {
  id: string;
  number: number;
  payload: Omit<Scenario, "id">;
  hash: string;
  created_at: string;
};
export type DecisionRun = {
  id: string;
  version_id: string;
  status: string;
  recommendations: Recommendation[];
  identity: string | null;
  engine_fingerprint: string | null;
  failure_code: string | null;
  created_at: string;
  limits: string;
  timings?: { ranking_seconds: number | null; total_seconds: number | null };
  decision?: { action_id: string; justification: string } | null;
};
export function DecisionHistory({
  projectId,
  scenarioId,
  enabled,
  onResults,
}: {
  projectId: string;
  scenarioId: string;
  enabled: boolean;
  onResults: (items: Recommendation[]) => void;
}) {
  const pendingKeys = useRef<Record<string, string>>({});
  const [versions, setVersions] = useState<Version[]>([]);
  const [selectedVersion, setSelectedVersion] = useState("");
  const [runs, setRuns] = useState<DecisionRun[]>([]);
  const [active, setActive] = useState<DecisionRun | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const load = async () =>
    setRuns(await api<DecisionRun[]>(`/projects/${projectId}/runs`));
  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    setActive(null);
    setVersions([]);
    setSelectedVersion("");
    load().catch((e) => setError(e.message));
    if (scenarioId)
      api<Version[]>(`/scenarios/${scenarioId}/versions`)
        .then((items) => {
          setVersions(items);
          setSelectedVersion(items[0]?.id || "");
        })
        .catch((e) => setError(e.message));
  }, [projectId, scenarioId]);
  return (
    <section className="history-panel">
      <div className="section-heading">
        <h2>Decisions and history</h2>
        <button
          disabled={busy}
          onClick={() =>
            run(() =>
              download(
                `/projects/${projectId}/export`,
                "projectxrs-project.json",
              ),
            )
          }
        >
          Export project and decisions
        </button>
      </div>
      <p className="helper">
        Every evaluation references an immutable scenario version. Failed
        scientific runs stay explicit; no substitute results are generated.
      </p>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      {versions.length > 0 && (
        <>
          <label>
            Scenario version
            <select
              value={selectedVersion}
              onChange={(e) => setSelectedVersion(e.target.value)}
            >
              {versions.map((v) => (
                <option value={v.id} key={v.id}>
                  Version {v.number} ·{" "}
                  {new Date(v.created_at).toLocaleString("en-US")}
                </option>
              ))}
            </select>
          </label>
          <button
            className="primary"
            disabled={!enabled || !selectedVersion || busy}
            onClick={() =>
              run(async () => {
                const result = await api<DecisionRun>("/runs", {
                  method: "POST",
                  body: JSON.stringify({
                    version_id: selectedVersion,
                    idempotency_key:
                      pendingKeys.current[selectedVersion] ||
                      (pendingKeys.current[selectedVersion] =
                        crypto.randomUUID()),
                  }),
                });
                delete pendingKeys.current[selectedVersion];
                setActive(result);
                onResults(result.recommendations);
                await load();
              })
            }
          >
            Evaluate selected version
          </button>
        </>
      )}
      {!runs.length ? (
        <p>No decision runs yet.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">Requested</th>
                <th scope="col">Status</th>
                <th scope="col">Version reference</th>
                <th scope="col">Action</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.id}>
                  <td>{new Date(r.created_at).toLocaleString("en-US")}</td>
                  <td>
                    {r.status}
                    {r.failure_code && ` · ${r.failure_code}`}
                  </td>
                  <td>
                    <code>{r.version_id.slice(0, 8)}</code>
                  </td>
                  <td>
                    <button
                      onClick={() =>
                        run(async () => {
                          const detail = await api<DecisionRun>(
                            "/runs/" + r.id,
                          );
                          setActive(detail);
                          onResults(detail.recommendations);
                        })
                      }
                    >
                      Review run
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <OperationalPerformance runs={runs} />
      {active && (
        <div className="form-panel">
          <p>
            Run <code>{active.id}</code> · immutable scenario version{" "}
            <code>{active.version_id}</code>
          </p>
          <p>{active.limits}</p>
          {active.status === "completed" && !active.recommendations.length && (
            <p>
              No eligible candidates were returned by the authentic engine.
              Nothing has been added to fill the ranking.
            </p>
          )}
          {active.engine_fingerprint && (
            <p className="helper">
              Engine manifest <code>{active.engine_fingerprint}</code>
            </p>
          )}
          {active.decision ? (
            <p>
              Recorded decision: {active.decision.action_id} ·{" "}
              {active.decision.justification}
            </p>
          ) : (
            active.status === "completed" &&
            active.recommendations.length > 0 && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = new FormData(e.currentTarget);
                  run(async () => {
                    await api(`/runs/${active.id}/decision`, {
                      method: "POST",
                      body: JSON.stringify({
                        action_id: form.get("action_id"),
                        justification: form.get("justification"),
                      }),
                    });
                    setActive(await api<DecisionRun>("/runs/" + active.id));
                  });
                }}
              >
                <label>
                  Your selected action
                  <select name="action_id" required>
                    <option value="">Select an action</option>
                    {active.recommendations.map((r) => (
                      <option value={r.id} key={r.id}>
                        {r.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Justification (optional)
                  <textarea name="justification" maxLength={2000} rows={3} />
                </label>
                <button disabled={busy}>Record decision</button>
                <p className="helper">
                  Recording a decision does not execute any action on your
                  project.
                </p>
              </form>
            )
          )}
        </div>
      )}
    </section>
  );
}

export function ProfilePanel({ onSaved }: { onSaved: () => Promise<void> }) {
  const [profile, setProfile] = useState<{
    display_name: string;
    preferences: { compact_view?: boolean; timezone?: string };
    terms_required: boolean;
  } | null>(null);
  const [policies, setPolicies] = useState<{
    terms: { version: string; text: string };
    privacy: { version: string; text: string };
    registration_open: boolean;
    local_evaluation?: boolean;
  } | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    api<typeof profile>("/me")
      .then(setProfile)
      .catch((e) => setError(e.message));
    api<typeof policies>("/policies")
      .then(setPolicies)
      .catch((e) => setError(e.message));
  }, []);
  const run = async (action: () => Promise<void>) => {
    setMessage("");
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    }
  };
  return (
    <section>
      <h1>Profile and account</h1>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="notice success">
          {message}
        </p>
      )}
      <details
        className="form-panel"
        open={profile?.terms_required || undefined}
      >
        <summary>
          {policies?.local_evaluation
            ? "Local technical testing notice"
            : "Platform terms and privacy"}
        </summary>
        {profile?.terms_required && (
          <p role="status">
            Review the current terms and privacy notice, then accept below to
            unlock your projects. Saving your profile does not accept the terms.
          </p>
        )}
        <h2>Terms</h2>
        <p className="policy-text">
          {policies?.terms.text ||
            "Approved terms have not been configured. Registration remains closed."}
        </p>
        <h2>Privacy</h2>
        <p className="policy-text">
          {policies?.privacy.text ||
            "Approved privacy and retention policies have not been configured."}
        </p>
        {profile?.terms_required && policies?.registration_open && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run(async () => {
                await api("/me/terms", {
                  method: "POST",
                  body: JSON.stringify({
                    accepted: true,
                    version: policies.terms.version,
                  }),
                });
                await onSaved();
                setMessage(
                  policies.local_evaluation
                    ? "Technical testing notice acknowledged."
                    : "Current terms accepted.",
                );
                setProfile({ ...profile, terms_required: false });
              });
            }}
          >
            <label className="checkbox">
              <input type="checkbox" required />
              {policies?.local_evaluation
                ? "I acknowledge the local technical testing and privacy notice. This is not research consent."
                : "I accept the current platform terms. This is separate from informed research consent."}
            </label>
            <button>
              {policies?.local_evaluation
                ? "Acknowledge testing notice"
                : "Accept platform terms"}
            </button>
          </form>
        )}
      </details>
      {profile && (
        <form
          className="form-panel"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            run(async () => {
              await api("/me", {
                method: "PATCH",
                body: JSON.stringify({
                  display_name: form.get("display_name"),
                  compact_view: form.get("compact_view") === "on",
                  timezone: form.get("timezone"),
                  language: "en",
                }),
              });
              setMessage(
                "Profile saved. Preferences are applied to this workspace and future sessions.",
              );
              await onSaved();
            });
          }}
        >
          <label>
            Display name
            <input
              name="display_name"
              maxLength={160}
              defaultValue={profile.display_name}
            />
          </label>
          <label>
            Time zone
            <input
              name="timezone"
              required
              defaultValue={profile.preferences?.timezone || "UTC"}
            />
            <small>
              Use an IANA time zone, for example America/Bogota or UTC.
            </small>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              name="compact_view"
              defaultChecked={profile.preferences?.compact_view}
            />
            Use compact spacing
          </label>
          <p>Interface language: English</p>
          <button className="primary">Save profile</button>
        </form>
      )}
      <div className="form-panel">
        <h2>Account security and deletion</h2>
        <button
          onClick={() =>
            run(async () => {
              await api("/me/revoke-sessions", { method: "POST" });
              await auth?.auth.signOut({ scope: "global" });
            })
          }
        >
          Revoke my sessions and sign out
        </button>
        <button
          className="danger"
          onClick={() => {
            if (
              window.confirm(
                "Request account deletion? An administrator will apply the approved retention policy before deleting data.",
              )
            )
              run(async () => {
                await api("/me/deletion-requests", { method: "POST" });
                setMessage(
                  "Deletion request recorded for retention review. This does not claim that the account has already been deleted.",
                );
              });
          }}
        >
          Request account deletion
        </button>
      </div>
      <form
        className="form-panel"
        onSubmit={(e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          run(async () => {
            const response = await api<{ id: string }>("/me/incidents", {
              method: "POST",
              body: JSON.stringify({ summary: form.get("summary") }),
            });
            setMessage("Support issue recorded. Reference: " + response.id);
          });
        }}
      >
        <h2>Report a support issue</h2>
        <label>
          Summary
          <textarea
            name="summary"
            required
            minLength={10}
            maxLength={2000}
            rows={3}
          />
          <small>
            Do not include passwords, confidential project details or sensitive
            personal information.
          </small>
        </label>
        <button>Record support issue</button>
      </form>
    </section>
  );
}

export function AdminPanel() {
  const [users, setUsers] = useState<
    { id: string; display_name: string; role: AccountRole }[]
  >([]);
  const [requests, setRequests] = useState<
    { id: string; user_id: string; status: string }[]
  >([]);
  const [incidents, setIncidents] = useState<
    { id: string; summary: string; status: string }[]
  >([]);
  const [logs, setLogs] = useState<
    { id: string; action: string; resource_id: string; at: string }[]
  >([]);
  const [error, setError] = useState("");
  const load = async () => {
    const [u, r, i, l] = await Promise.all([
      api<typeof users>("/admin/users"),
      api<typeof requests>("/admin/requests"),
      api<typeof incidents>("/admin/incidents"),
      api<typeof logs>("/admin/audit"),
    ]);
    setUsers(u);
    setRequests(r);
    setIncidents(i);
    setLogs(l);
  };
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);
  const run = async (action: () => Promise<unknown>) => {
    setError("");
    try {
      await action();
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    }
  };
  return (
    <section>
      <h1>Platform administration</h1>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      <button onClick={() => run(load)}>Refresh administrative records</button>
      <h2>Accounts and roles</h2>
      <p className="helper">
        No account email or private project content is exposed here. Role
        changes revoke existing sessions; study account roles are frozen after
        enrollment.
      </p>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Account</th>
              <th scope="col">Role</th>
              <th scope="col">Change role</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.display_name || u.id}</td>
                <td>{accountLabel(u.role)}</td>
                <td>
                  <select
                    aria-label={`Role for ${u.display_name || "Account"} (${u.id})`}
                    value={u.role}
                    onChange={(e) => {
                      const role = e.target.value;
                      if (
                        window.confirm(
                          "Change this account role and revoke existing sessions?",
                        )
                      )
                        run(() =>
                          api(`/admin/users/${u.id}/role`, {
                            method: "PATCH",
                            body: JSON.stringify({ role }),
                          }),
                        );
                    }}
                  >
                    {(
                      [
                        "platform_user",
                        "participant",
                        "researcher",
                        "administrator",
                      ] as AccountRole[]
                    ).map((role) => (
                      <option key={role} value={role}>
                        {accountLabel(role)}
                      </option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Account deletion requests</h2>
      {!requests.length ? (
        <p>No account deletion requests.</p>
      ) : (
        requests.map((r) => (
          <article className="form-panel" key={r.id}>
            <p>
              {r.user_id} · {r.status}
            </p>
            <button
              onClick={() =>
                run(() =>
                  api("/admin/requests/" + r.id, {
                    method: "PATCH",
                    body: JSON.stringify({
                      status: "awaiting_retention_review",
                    }),
                  }),
                )
              }
            >
              Mark awaiting retention review
            </button>
          </article>
        ))
      )}
      <h2>Support incidents</h2>
      {!incidents.length ? (
        <p>No incidents reported.</p>
      ) : (
        incidents.map((i) => (
          <article className="form-panel" key={i.id}>
            <p>{i.summary}</p>
            <p>Status: {i.status}</p>
            <button
              onClick={() =>
                run(() =>
                  api("/admin/incidents/" + i.id, {
                    method: "PATCH",
                    body: JSON.stringify({ status: "resolved" }),
                  }),
                )
              }
            >
              Mark resolved
            </button>
          </article>
        ))
      )}
      <h2>Audit trail</h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Time</th>
              <th scope="col">Action</th>
              <th scope="col">Reference</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((l) => (
              <tr key={l.id}>
                <td>{new Date(l.at).toLocaleString("en-US")}</td>
                <td>{l.action}</td>
                <td>{l.resource_id || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function HelpPanel() {
  return (
    <section className="about">
      <h1>Using ProjectXRS</h1>
      <h2>Professional workspace</h2>
      <ol>
        <li>
          Create or import your project and review the operational details.
        </li>
        <li>
          Define the decision context, risks and scientific constraints in a
          scenario.
        </li>
        <li>
          Select the scenario version to evaluate. The original engine must be
          verified before it can return results.
        </li>
        <li>
          Read the evidence and limitations, then record a human decision.
          ProjectXRS does not execute it.
        </li>
      </ol>
      <h2>Study workspace</h2>
      <p>
        Read the approved information and consent voluntarily. Follow the
        assigned task instructions. You may pause a task or withdraw; no study
        responses are collected before consent. This guide does not reveal
        preferred actions, hypotheses or correct answers.
      </p>
      <h2>Glossary</h2>
      <dl className="summary-table">
        <div>
          <dt>Score</dt>
          <dd>An engine-specific ranking value, not a probability.</dd>
        </div>
        <div>
          <dt>Grounded evidence</dt>
          <dd>
            A reviewed historical, contextual, constraint or knowledge-graph
            source supporting the engine output.
          </dd>
        </div>
        <div>
          <dt>Contrastive explanation</dt>
          <dd>A comparison between alternatives under the model.</dd>
        </div>
        <div>
          <dt>Counterfactual</dt>
          <dd>
            Model sensitivity to an input change; it is not a causal
            intervention claim.
          </dd>
        </div>
        <div>
          <dt>Scenario version</dt>
          <dd>An immutable input snapshot referenced by a decision run.</dd>
        </div>
        <div>
          <dt>SUS</dt>
          <dd>
            A ten-item approved usability instrument scored from 0 to 100, not a
            percentage.
          </dd>
        </div>
      </dl>
    </section>
  );
}
"use client";
import { FormEvent, useEffect, useState, useRef } from "react";
import {
  api,
  auth,
  download,
  Project,
  Scenario,
  Recommendation,
} from "./client";
import { accountLabel, AccountRole } from "./accounts";

export function ProjectFields({ initial }: { initial?: Project | null }) {
  return (
    <>
      <label>
        Project name
        <input
          name="name"
          required
          maxLength={160}
          defaultValue={initial?.name}
        />
      </label>
      <label>
        Description
        <textarea
          name="description"
          rows={3}
          maxLength={4000}
          defaultValue={initial?.description}
        />
      </label>
      <div className="form-columns">
        <label>
          Project type
          <input
            name="project_type"
            maxLength={80}
            defaultValue={initial?.project_type}
          />
        </label>
        <label>
          Phase
          <input name="phase" maxLength={80} defaultValue={initial?.phase} />
        </label>
        <label>
          Responsible person
          <input
            name="responsible"
            maxLength={160}
            defaultValue={initial?.responsible}
          />
        </label>
      </div>
      <label>
        Objectives
        <textarea
          name="objectives"
          maxLength={4000}
          rows={3}
          defaultValue={initial?.objectives}
        />
      </label>
      <div className="form-columns">
        <label>
          Start date
          <input
            name="start_date"
            type="date"
            defaultValue={initial?.start_date || ""}
          />
        </label>
        <label>
          End date
          <input
            name="end_date"
            type="date"
            defaultValue={initial?.end_date || ""}
          />
        </label>
      </div>
      <label>
        Operational constraints
        <textarea
          name="operational_constraints"
          rows={3}
          defaultValue={JSON.stringify(
            initial?.operational_constraints || {},
            null,
            2,
          )}
        />
        <small>
          JSON object with text values. These project fields are operational
          records; only explicitly mapped scenario inputs are sent to the
          scientific engine.
        </small>
      </label>
    </>
  );
}

export function ProjectFilters({
  onApply,
}: {
  onApply: (query: string) => void;
}) {
  return (
    <form
      className="project-filters"
      onSubmit={(e) => {
        e.preventDefault();
        const form = new FormData(e.currentTarget);
        const params = new URLSearchParams();
        for (const key of ["q", "status", "project_type", "phase"])
          if (form.get(key)) params.set(key, String(form.get(key)));
        onApply(params.toString());
      }}
    >
      <label>
        Search projects
        <input name="q" type="search" maxLength={160} />
      </label>
      <label>
        Status
        <select name="status">
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="archived">Archived</option>
        </select>
      </label>
      <label>
        Type
        <input name="project_type" maxLength={80} />
      </label>
      <label>
        Phase
        <input name="phase" maxLength={80} />
      </label>
      <button>Apply filters</button>
    </form>
  );
}

type Preview = {
  id: string;
  status: string;
  rows: Partial<Project>[];
  already_imported: boolean;
};
export function ImportPanel({
  enabled,
  onImported,
}: {
  enabled: boolean;
  onImported: () => Promise<void>;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const selectedFormat = useRef<string | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed");
    } finally {
      setBusy(false);
    }
  };
  return (
    <section className="import-panel">
      <div>
        <h3>Import projects</h3>
        {!enabled && (
          <p className="notice" role="status">
            Sign in to enable CSV, XLSX and JSON imports. Your files are
            imported into your own project workspace.{" "}
            <a href="/login">Open sign in</a>.
          </p>
        )}
        <p className="helper">
          Upload CSV, XLSX or JSON. Review every row before confirming.
          Identical files and project rows are not silently imported twice.
          Maximum 2 MiB and 100 rows.
        </p>
        <div
          className="actions"
          role="group"
          aria-label="Import a project file"
        >
          {["xlsx", "csv", "json"].map((format) => (
            <button
              type="button"
              className="primary"
              key={format}
              disabled={!enabled || busy}
              onClick={() => {
                selectedFormat.current = format;
                if (fileInput.current) {
                  fileInput.current.accept = "." + format;
                  fileInput.current.click();
                }
              }}
            >
              Import {format.toUpperCase()}
            </button>
          ))}
        </div>
        <details>
          <summary>Download templates and examples</summary>
          <div className="actions">
            {["csv", "xlsx", "json"].map((format) => (
              <button
                key={format}
                disabled={!enabled || busy}
                onClick={() =>
                  run(() =>
                    download(
                      "/imports/template?format=" + format,
                      "projectxrs-template." + format,
                    ),
                  )
                }
              >
                Download {format.toUpperCase()} template
              </button>
            ))}
          </div>
          <p>
            Technical examples (fictional inputs only):{" "}
            <a href="/examples/technical-projects.json" download>
              Download example JSON
            </a>
            {" · "}
            <a href="/examples/technical-projects.csv" download>
              Download example CSV
            </a>
            . Import, review the preview, then confirm.
          </p>
        </details>
        <input
          ref={fileInput}
          hidden
          aria-label="Import projects"
          type="file"
          accept=".csv,.xlsx,.json"
          disabled={!enabled || busy}
          onChange={(e) => {
            const file = e.target.files?.[0];
            setPreview(null);
            if (file)
              run(async () => {
                if (
                  selectedFormat.current &&
                  !file.name
                    .toLowerCase()
                    .endsWith("." + selectedFormat.current)
                )
                  throw new Error(
                    "Select a ." +
                      selectedFormat.current +
                      " file for this import button.",
                  );
                if (file.size > 2 * 1024 * 1024)
                  throw new Error("Maximum import size is 2 MiB");
                const form = new FormData();
                form.set("file", file);
                setPreview(
                  await api<Preview>("/imports/preview", {
                    method: "POST",
                    body: form,
                  }),
                );
              });
            e.target.value = "";
          }}
        />
        {error && (
          <p role="alert" className="notice error">
            {error}
          </p>
        )}
        {busy && <p role="status">Validating import…</p>}
        {message && (
          <p role="status" className="notice success">
            {message}
          </p>
        )}
        {preview && (
          <>
            <h3>Import preview · {preview.rows.length} rows</h3>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Row</th>
                    <th scope="col">Name</th>
                    <th scope="col">Type</th>
                    <th scope="col">Phase</th>
                  </tr>
                </thead>
                <tbody>
                  {preview.rows.map((row, i) => (
                    <tr key={i}>
                      <td>{i + 1}</td>
                      <td>{row.name}</td>
                      <td>{row.project_type || "—"}</td>
                      <td>{row.phase || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {preview.already_imported ? (
              <p className="notice">
                This file has already been confirmed. No duplicate projects were
                added.
              </p>
            ) : (
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    const result = await api<{
                      imported: number;
                      duplicates: number;
                    }>(`/imports/${preview.id}/confirm`, { method: "POST" });
                    setMessage(
                      `${result.imported} projects imported; ${result.duplicates || 0} duplicate rows skipped.`,
                    );
                    setPreview(null);
                    await onImported();
                  })
                }
              >
                Confirm import
              </button>
            )}
            <button disabled={busy} onClick={() => setPreview(null)}>
              Dismiss preview
            </button>
          </>
        )}
      </div>
    </section>
  );
}

export type Version = {
  id: string;
  number: number;
  payload: Omit<Scenario, "id">;
  hash: string;
  created_at: string;
};
export type DecisionRun = {
  id: string;
  version_id: string;
  status: string;
  recommendations: Recommendation[];
  identity: string | null;
  engine_fingerprint: string | null;
  failure_code: string | null;
  created_at: string;
  limits: string;
  decision?: { action_id: string; justification: string } | null;
};
export function DecisionHistory({
  projectId,
  scenarioId,
  enabled,
  onResults,
}: {
  projectId: string;
  scenarioId: string;
  enabled: boolean;
  onResults: (items: Recommendation[]) => void;
}) {
  const pendingKeys = useRef<Record<string, string>>({});
  const [versions, setVersions] = useState<Version[]>([]);
  const [selectedVersion, setSelectedVersion] = useState("");
  const [runs, setRuns] = useState<DecisionRun[]>([]);
  const [active, setActive] = useState<DecisionRun | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const load = async () =>
    setRuns(await api<DecisionRun[]>(`/projects/${projectId}/runs`));
  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    setActive(null);
    setVersions([]);
    setSelectedVersion("");
    load().catch((e) => setError(e.message));
    if (scenarioId)
      api<Version[]>(`/scenarios/${scenarioId}/versions`)
        .then((items) => {
          setVersions(items);
          setSelectedVersion(items[0]?.id || "");
        })
        .catch((e) => setError(e.message));
  }, [projectId, scenarioId]);
  return (
    <section className="history-panel">
      <div className="section-heading">
        <h2>Decisions and history</h2>
        <button
          disabled={busy}
          onClick={() =>
            run(() =>
              download(
                `/projects/${projectId}/export`,
                "projectxrs-project.json",
              ),
            )
          }
        >
          Export project and decisions
        </button>
      </div>
      <p className="helper">
        Every evaluation references an immutable scenario version. Failed
        scientific runs stay explicit; no substitute results are generated.
      </p>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      {versions.length > 0 && (
        <>
          <label>
            Scenario version
            <select
              value={selectedVersion}
              onChange={(e) => setSelectedVersion(e.target.value)}
            >
              {versions.map((v) => (
                <option value={v.id} key={v.id}>
                  Version {v.number} ·{" "}
                  {new Date(v.created_at).toLocaleString("en-US")}
                </option>
              ))}
            </select>
          </label>
          <button
            className="primary"
            disabled={!enabled || !selectedVersion || busy}
            onClick={() =>
              run(async () => {
                const result = await api<DecisionRun>("/runs", {
                  method: "POST",
                  body: JSON.stringify({
                    version_id: selectedVersion,
                    idempotency_key:
                      pendingKeys.current[selectedVersion] ||
                      (pendingKeys.current[selectedVersion] =
                        crypto.randomUUID()),
                  }),
                });
                delete pendingKeys.current[selectedVersion];
                setActive(result);
                onResults(result.recommendations);
                await load();
              })
            }
          >
            Evaluate selected version
          </button>
        </>
      )}
      {!runs.length ? (
        <p>No decision runs yet.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">Requested</th>
                <th scope="col">Status</th>
                <th scope="col">Version reference</th>
                <th scope="col">Action</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.id}>
                  <td>{new Date(r.created_at).toLocaleString("en-US")}</td>
                  <td>
                    {r.status}
                    {r.failure_code && ` · ${r.failure_code}`}
                  </td>
                  <td>
                    <code>{r.version_id.slice(0, 8)}</code>
                  </td>
                  <td>
                    <button
                      onClick={() =>
                        run(async () => {
                          const detail = await api<DecisionRun>(
                            "/runs/" + r.id,
                          );
                          setActive(detail);
                          onResults(detail.recommendations);
                        })
                      }
                    >
                      Review run
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {active && (
        <div className="form-panel">
          <p>{active.limits}</p>
          {active.status === "completed" && !active.recommendations.length && (
            <p>
              No eligible candidates were returned by the authentic engine.
              Nothing has been added to fill the ranking.
            </p>
          )}
          {active.engine_fingerprint && (
            <p className="helper">
              Engine manifest <code>{active.engine_fingerprint}</code>
            </p>
          )}
          {active.decision ? (
            <p>
              Recorded decision: {active.decision.action_id} ·{" "}
              {active.decision.justification}
            </p>
          ) : (
            active.status === "completed" &&
            active.recommendations.length > 0 && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = new FormData(e.currentTarget);
                  run(async () => {
                    await api(`/runs/${active.id}/decision`, {
                      method: "POST",
                      body: JSON.stringify({
                        action_id: form.get("action_id"),
                        justification: form.get("justification"),
                      }),
                    });
                    setActive(await api<DecisionRun>("/runs/" + active.id));
                  });
                }}
              >
                <label>
                  Your selected action
                  <select name="action_id" required>
                    <option value="">Select an action</option>
                    {active.recommendations.map((r) => (
                      <option value={r.id} key={r.id}>
                        {r.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Justification (optional)
                  <textarea name="justification" maxLength={2000} rows={3} />
                </label>
                <button disabled={busy}>Record decision</button>
                <p className="helper">
                  Recording a decision does not execute any action on your
                  project.
                </p>
              </form>
            )
          )}
        </div>
      )}
    </section>
  );
}

export function ProfilePanel({ onSaved }: { onSaved: () => Promise<void> }) {
  const [profile, setProfile] = useState<{
    display_name: string;
    preferences: { compact_view?: boolean; timezone?: string };
    terms_required: boolean;
  } | null>(null);
  const [policies, setPolicies] = useState<{
    terms: { version: string; text: string };
    privacy: { version: string; text: string };
    registration_open: boolean;
    local_evaluation?: boolean;
  } | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    api<typeof profile>("/me")
      .then(setProfile)
      .catch((e) => setError(e.message));
    api<typeof policies>("/policies")
      .then(setPolicies)
      .catch((e) => setError(e.message));
  }, []);
  const run = async (action: () => Promise<void>) => {
    setMessage("");
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    }
  };
  return (
    <section>
      <h1>Profile and account</h1>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="notice success">
          {message}
        </p>
      )}
      <details
        className="form-panel"
        open={profile?.terms_required || undefined}
      >
        <summary>
          {policies?.local_evaluation
            ? "Local technical testing notice"
            : "Platform terms and privacy"}
        </summary>
        {profile?.terms_required && (
          <p role="status">
            Review the current terms and privacy notice, then accept below to
            unlock your projects. Saving your profile does not accept the terms.
          </p>
        )}
        <h2>Terms</h2>
        <p className="policy-text">
          {policies?.terms.text ||
            "Approved terms have not been configured. Registration remains closed."}
        </p>
        <h2>Privacy</h2>
        <p className="policy-text">
          {policies?.privacy.text ||
            "Approved privacy and retention policies have not been configured."}
        </p>
        {profile?.terms_required && policies?.registration_open && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run(async () => {
                await api("/me/terms", {
                  method: "POST",
                  body: JSON.stringify({
                    accepted: true,
                    version: policies.terms.version,
                  }),
                });
                await onSaved();
                setMessage(
                  policies.local_evaluation
                    ? "Technical testing notice acknowledged."
                    : "Current terms accepted.",
                );
                setProfile({ ...profile, terms_required: false });
              });
            }}
          >
            <label className="checkbox">
              <input type="checkbox" required />
              {policies?.local_evaluation
                ? "I acknowledge the local technical testing and privacy notice. This is not research consent."
                : "I accept the current platform terms. This is separate from informed research consent."}
            </label>
            <button>
              {policies?.local_evaluation
                ? "Acknowledge testing notice"
                : "Accept platform terms"}
            </button>
          </form>
        )}
      </details>
      {profile && (
        <form
          className="form-panel"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            run(async () => {
              await api("/me", {
                method: "PATCH",
                body: JSON.stringify({
                  display_name: form.get("display_name"),
                  compact_view: form.get("compact_view") === "on",
                  timezone: form.get("timezone"),
                  language: "en",
                }),
              });
              setMessage(
                "Profile saved. Preferences are applied to this workspace and future sessions.",
              );
              await onSaved();
            });
          }}
        >
          <label>
            Display name
            <input
              name="display_name"
              maxLength={160}
              defaultValue={profile.display_name}
            />
          </label>
          <label>
            Time zone
            <input
              name="timezone"
              required
              defaultValue={profile.preferences?.timezone || "UTC"}
            />
            <small>
              Use an IANA time zone, for example America/Bogota or UTC.
            </small>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              name="compact_view"
              defaultChecked={profile.preferences?.compact_view}
            />
            Use compact spacing
          </label>
          <p>Interface language: English</p>
          <button className="primary">Save profile</button>
        </form>
      )}
      <div className="form-panel">
        <h2>Account security and deletion</h2>
        <button
          onClick={() =>
            run(async () => {
              await api("/me/revoke-sessions", { method: "POST" });
              await auth?.auth.signOut({ scope: "global" });
            })
          }
        >
          Revoke my sessions and sign out
        </button>
        <button
          className="danger"
          onClick={() => {
            if (
              window.confirm(
                "Request account deletion? An administrator will apply the approved retention policy before deleting data.",
              )
            )
              run(async () => {
                await api("/me/deletion-requests", { method: "POST" });
                setMessage(
                  "Deletion request recorded for retention review. This does not claim that the account has already been deleted.",
                );
              });
          }}
        >
          Request account deletion
        </button>
      </div>
      <form
        className="form-panel"
        onSubmit={(e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          run(async () => {
            const response = await api<{ id: string }>("/me/incidents", {
              method: "POST",
              body: JSON.stringify({ summary: form.get("summary") }),
            });
            setMessage("Support issue recorded. Reference: " + response.id);
          });
        }}
      >
        <h2>Report a support issue</h2>
        <label>
          Summary
          <textarea
            name="summary"
            required
            minLength={10}
            maxLength={2000}
            rows={3}
          />
          <small>
            Do not include passwords, confidential project details or sensitive
            personal information.
          </small>
        </label>
        <button>Record support issue</button>
      </form>
    </section>
  );
}

export function AdminPanel() {
  const [users, setUsers] = useState<
    { id: string; display_name: string; role: AccountRole }[]
  >([]);
  const [requests, setRequests] = useState<
    { id: string; user_id: string; status: string }[]
  >([]);
  const [incidents, setIncidents] = useState<
    { id: string; summary: string; status: string }[]
  >([]);
  const [logs, setLogs] = useState<
    { id: string; action: string; resource_id: string; at: string }[]
  >([]);
  const [error, setError] = useState("");
  const load = async () => {
    const [u, r, i, l] = await Promise.all([
      api<typeof users>("/admin/users"),
      api<typeof requests>("/admin/requests"),
      api<typeof incidents>("/admin/incidents"),
      api<typeof logs>("/admin/audit"),
    ]);
    setUsers(u);
    setRequests(r);
    setIncidents(i);
    setLogs(l);
  };
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);
  const run = async (action: () => Promise<unknown>) => {
    setError("");
    try {
      await action();
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    }
  };
  return (
    <section>
      <h1>Platform administration</h1>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      <button onClick={() => run(load)}>Refresh administrative records</button>
      <h2>Accounts and roles</h2>
      <p className="helper">
        No account email or private project content is exposed here. Role
        changes revoke existing sessions; study account roles are frozen after
        enrollment.
      </p>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Account</th>
              <th scope="col">Role</th>
              <th scope="col">Change role</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.display_name || u.id}</td>
                <td>{accountLabel(u.role)}</td>
                <td>
                  <select
                    aria-label={`Role for ${u.display_name || "Account"} (${u.id})`}
                    value={u.role}
                    onChange={(e) => {
                      const role = e.target.value;
                      if (
                        window.confirm(
                          "Change this account role and revoke existing sessions?",
                        )
                      )
                        run(() =>
                          api(`/admin/users/${u.id}/role`, {
                            method: "PATCH",
                            body: JSON.stringify({ role }),
                          }),
                        );
                    }}
                  >
                    {(
                      [
                        "platform_user",
                        "participant",
                        "researcher",
                        "administrator",
                      ] as AccountRole[]
                    ).map((role) => (
                      <option key={role} value={role}>
                        {accountLabel(role)}
                      </option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Account deletion requests</h2>
      {!requests.length ? (
        <p>No account deletion requests.</p>
      ) : (
        requests.map((r) => (
          <article className="form-panel" key={r.id}>
            <p>
              {r.user_id} · {r.status}
            </p>
            <button
              onClick={() =>
                run(() =>
                  api("/admin/requests/" + r.id, {
                    method: "PATCH",
                    body: JSON.stringify({
                      status: "awaiting_retention_review",
                    }),
                  }),
                )
              }
            >
              Mark awaiting retention review
            </button>
          </article>
        ))
      )}
      <h2>Support incidents</h2>
      {!incidents.length ? (
        <p>No incidents reported.</p>
      ) : (
        incidents.map((i) => (
          <article className="form-panel" key={i.id}>
            <p>{i.summary}</p>
            <p>Status: {i.status}</p>
            <button
              onClick={() =>
                run(() =>
                  api("/admin/incidents/" + i.id, {
                    method: "PATCH",
                    body: JSON.stringify({ status: "resolved" }),
                  }),
                )
              }
            >
              Mark resolved
            </button>
          </article>
        ))
      )}
      <h2>Audit trail</h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Time</th>
              <th scope="col">Action</th>
              <th scope="col">Reference</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((l) => (
              <tr key={l.id}>
                <td>{new Date(l.at).toLocaleString("en-US")}</td>
                <td>{l.action}</td>
                <td>{l.resource_id || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function HelpPanel() {
  return (
    <section className="about">
      <h1>Using ProjectXRS</h1>
      <h2>Professional workspace</h2>
      <ol>
        <li>
          Create or import your project and review the operational details.
        </li>
        <li>
          Define the decision context, risks and scientific constraints in a
          scenario.
        </li>
        <li>
          Select the scenario version to evaluate. The original engine must be
          verified before it can return results.
        </li>
        <li>
          Read the evidence and limitations, then record a human decision.
          ProjectXRS does not execute it.
        </li>
      </ol>
      <h2>Study workspace</h2>
      <p>
        Read the approved information and consent voluntarily. Follow the
        assigned task instructions. You may pause a task or withdraw; no study
        responses are collected before consent. This guide does not reveal
        preferred actions, hypotheses or correct answers.
      </p>
      <h2>Glossary</h2>
      <dl className="summary-table">
        <div>
          <dt>Score</dt>
          <dd>An engine-specific ranking value, not a probability.</dd>
        </div>
        <div>
          <dt>Grounded evidence</dt>
          <dd>
            A reviewed historical, contextual, constraint or knowledge-graph
            source supporting the engine output.
          </dd>
        </div>
        <div>
          <dt>Contrastive explanation</dt>
          <dd>A comparison between alternatives under the model.</dd>
        </div>
        <div>
          <dt>Counterfactual</dt>
          <dd>
            Model sensitivity to an input change; it is not a causal
            intervention claim.
          </dd>
        </div>
        <div>
          <dt>Scenario version</dt>
          <dd>An immutable input snapshot referenced by a decision run.</dd>
        </div>
        <div>
          <dt>SUS</dt>
          <dd>
            A ten-item approved usability instrument scored from 0 to 100, not a
            percentage.
          </dd>
        </div>
      </dl>
    </section>
  );
}
