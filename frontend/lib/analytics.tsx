"use client";
import { useEffect, useState } from "react";
import { api, Scenario, Recommendation } from "./client";

export function RecommendationCharts({
  results,
}: {
  results: Recommendation[];
}) {
  const scored = results.filter((r) => Number.isFinite(r.score));
  if (!scored.length)
    return (
      <section className="analytics-panel">
        <h3>Recommendation metrics</h3>
        <p>
          No verified engine output is available. Ranking scores, evidence
          coverage and score decomposition will appear only for authentic
          results. No benchmark or study outcome is inferred from project
          inputs.
        </p>
      </section>
    );
  const max = Math.max(...scored.map((r) => Math.abs(r.score!)), 1);
  return (
    <section className="analytics-panel">
      <h3>Verified ranking scores</h3>
      <p>
        Engine ranking values are not probabilities. Negative values retain
        their sign; bar lengths show absolute magnitude.
      </p>
      <table>
        <caption>Ordered recommendation scores</caption>
        <thead>
          <tr>
            <th>Rank / recommendation</th>
            <th>Score</th>
            <th>Magnitude</th>
            <th>Public evidence items</th>
          </tr>
        </thead>
        <tbody>
          {scored.map((r, i) => (
            <tr key={r.id}>
              <th scope="row">
                {i + 1}. {r.title}
              </th>
              <td>{r.score}</td>
              <td>
                <meter
                  aria-label={`${r.title} absolute score magnitude`}
                  min={0}
                  max={max}
                  value={Math.abs(r.score!)}
                />
              </td>
              <td>{r.evidence?.length ?? "Unavailable"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {scored.map((r) => (
        <details key={r.id}>
          <summary>{r.title}: score decomposition</summary>
          {r.decomposition && Object.keys(r.decomposition).length ? (
            <dl>
              {Object.entries(r.decomposition).map(([key, value]) => (
                <div key={key}>
                  <dt>{key}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <p>Decomposition unavailable from the engine.</p>
          )}
        </details>
      ))}
    </section>
  );
}

export function ProjectAnalytics({
  projectId,
  scenarios,
  results,
  active,
  onLoaded,
}: {
  projectId: string;
  scenarios: Scenario[];
  results: Recommendation[];
  active: boolean;
  onLoaded: () => Promise<void>;
}) {
  const [runs, setRuns] = useState<
    { status: string; timings: { total_seconds: number | null } }[]
  >([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let alive = true;
    setRuns([]);
    setError("");
    api<typeof runs>(`/projects/${projectId}/runs`)
      .then((v) => {
        if (alive) setRuns(v);
      })
      .catch((e) => {
        if (alive) setError(e.message);
      });
    return () => {
      alive = false;
    };
  }, [projectId, results]);
  const risks = scenarios.flatMap((s) =>
    s.risks.map((r, i) => ({ ...r, scenario: s.name, key: s.id + "-" + i })),
  );
  const durations = runs
    .filter((r) => r.status === "completed" && r.timings.total_seconds !== null)
    .map((r) => r.timings.total_seconds!);
  const ordered = [...durations].sort((a, b) => a - b);
  const p95 = ordered.length
    ? ordered[Math.ceil(0.95 * ordered.length) - 1]
    : null;
  return (
    <section className="analytics-panel" aria-label="Project analytics">
      <h3>Project analytics</h3>
      <p>
        Computed from your saved operational records. These charts do not
        measure recommender accuracy or research outcomes.
      </p>
      <dl className="research-totals">
        <div>
          <dt>Scenarios</dt>
          <dd>{scenarios.length}</dd>
        </div>
        <div>
          <dt>Declared risks</dt>
          <dd>{risks.length}</dd>
        </div>
        <div>
          <dt>Completed / failed runs</dt>
          <dd>
            {runs.filter((r) => r.status === "completed").length} /{" "}
            {runs.filter((r) => r.status === "failed").length}
          </dd>
        </div>
        <div>
          <dt>Completed-run p95</dt>
          <dd>{p95 === null ? "Unavailable" : p95.toFixed(3) + " s"}</dd>
        </div>
      </dl>
      <p className="helper">
        Runtime uses completed saved runs only (nearest-rank percentile, n=
        {durations.length}); it is not a scientific benchmark or hosting SLA.
      </p>
      <h4>Risk probability and impact</h4>
      {risks.length ? (
        <>
          <svg
            className="risk-plot"
            viewBox="0 0 520 300"
            role="img"
            aria-label="Risk plot: probability on horizontal axis and impact on vertical axis; exact values follow in a table"
          >
            <rect
              x="55"
              y="15"
              width="440"
              height="230"
              fill="var(--surface, #f5f7f7)"
              stroke="currentColor"
            />
            {[0, 0.25, 0.5, 0.75, 1].map((v) => (
              <g key={v}>
                <line
                  x1={55 + 440 * v}
                  y1="15"
                  x2={55 + 440 * v}
                  y2="245"
                  stroke="currentColor"
                  opacity=".15"
                />
                <line
                  x1="55"
                  y1={245 - 230 * v}
                  x2="495"
                  y2={245 - 230 * v}
                  stroke="currentColor"
                  opacity=".15"
                />
                <text x={55 + 440 * v} y="263" textAnchor="middle">
                  {v}
                </text>
                <text x="43" y={249 - 230 * v} textAnchor="end">
                  {v}
                </text>
              </g>
            ))}
            <text x="270" y="292" textAnchor="middle">
              Probability (input)
            </text>
            <text
              x="15"
              y="130"
              transform="rotate(-90 15 130)"
              textAnchor="middle"
            >
              Impact (input)
            </text>
            {risks.map((r, i) => (
              <g key={r.key}>
                <circle
                  cx={55 + 440 * r.probability}
                  cy={245 - 230 * r.impact}
                  r="8"
                  fill="#116b64"
                  stroke="white"
                >
                  <title>
                    {r.name}: probability {r.probability}, impact {r.impact}
                  </title>
                </circle>
                <text x={65 + 440 * r.probability} y={240 - 230 * r.impact}>
                  {i + 1}
                </text>
              </g>
            ))}
          </svg>
          <table>
            <caption>Risk inputs; 0–1 scale</caption>
            <thead>
              <tr>
                <th>Risk / scenario</th>
                <th>Probability</th>
                <th>Impact</th>
              </tr>
            </thead>
            <tbody>
              {risks.map((r, i) => (
                <tr key={r.key}>
                  <th scope="row">
                    {i + 1}. {r.name} / {r.scenario}
                  </th>
                  <td>{r.probability}</td>
                  <td>{r.impact}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <p>
          No risks saved. Add a scenario or load the explicitly fictional
          technical example.
        </p>
      )}
      <button
        disabled={busy || !active}
        onClick={async () => {
          setBusy(true);
          setError("");
          try {
            await api(`/projects/${projectId}/scenarios`, {
              method: "POST",
              body: JSON.stringify({
                name: "Technical example (fictional)",
                context: {
                  project_type: "software_development",
                  phase: "Planning",
                  task_description: "Fictional supplier integration planning for a technical test.",
                  risk_type: "schedule",
                  risk_impact: "High",
                  risk_urgency: "High",
                  schedule_variance_days: "14",
                  cost_variance_pct: "0.1",
                  critical_path: "1",
                  resource_capacity: "0.6",
                  budget_flexibility: "Low",
                  vendor_dependency: "High",
                  regulatory_constraint: "0",
                  required_competence: "project_management",
                  decision_maker_role: "Project Manager",
                  historical_context: "Fictional technical test; no empirical project history supplied.",
                },
                risks: [
                  { name: "Supplier delay", probability: 0.6, impact: 0.8 },
                ],
                constraints: {
                  hard_constraints: "none",
                  soft_constraints: "minimize_decision_delay|minimize_incremental_cost",
                },
              }),
            });
            await onLoaded();
          } catch (e) {
            setError(
              e instanceof Error
                ? e.message
                : "Unable to save technical example",
            );
          } finally {
            setBusy(false);
          }
        }}
      >
        Load fictional test scenario
      </button>
      <p className="helper">
        Creates project input only. It does not generate recommendations or
        enroll a participant.
      </p>
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
