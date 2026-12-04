import { Recommendation } from "./client";
import { useState } from "react";

export function describe(values: number[]) {
  const sorted = values.filter(Number.isFinite).sort((a, b) => a - b),
    n = sorted.length;
  if (!n) return null;
  const mean = sorted.reduce((sum, value) => sum + value, 0) / n;
  return {
    n,
    mean,
    median:
      n % 2 ? sorted[(n - 1) / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2,
    sd:
      n > 1
        ? Math.sqrt(
            sorted.reduce((sum, value) => sum + (value - mean) ** 2, 0) /
              (n - 1),
          )
        : null,
    p95: sorted[Math.ceil(0.95 * n) - 1],
  };
}
type TimedRun = {
  id: string;
  version_id: string;
  status: string;
  recommendations: Recommendation[];
  created_at?: string;
  timings?: { ranking_seconds: number | null; total_seconds: number | null };
};
export function OperationalPerformance({
  runs: savedRuns,
}: {
  runs: TimedRun[];
}) {
  const [since, setSince] = useState("");
  const cutoff = since ? new Date(since).getTime() : null;
  const runs =
    cutoff !== null && Number.isFinite(cutoff)
      ? savedRuns.filter(
          (run) =>
            run.created_at && new Date(run.created_at).getTime() >= cutoff,
        )
      : savedRuns;
  const completed = runs.filter((run) => run.status === "completed");
  const measured = completed.flatMap((run) =>
    typeof run.timings?.ranking_seconds === "number"
      ? [run.timings.ranking_seconds]
      : [],
  );
  const stats = describe(measured);
  const grouped: Record<string, TimedRun[]> = {};
  for (const run of completed) (grouped[run.version_id] ||= []).push(run);
  const groups = Object.entries(grouped);
  return (
    <section
      className="analytics-panel"
      aria-label="Operational performance dashboard"
    >
      <h3>Operational performance</h3>
      <label>
        Include runs created on or after
        <input
          type="datetime-local"
          value={since}
          onChange={(event) => setSince(event.target.value)}
        />
      </label>
      <p className="helper">
        The date filter uses your browser's local time and changes this view
        only. {savedRuns.length - runs.length} earlier records are excluded;
        their data is retained.
      </p>
      <p>
        Saved project runs: {runs.length}; completed: {completed.length};
        failed: {runs.filter((run) => run.status === "failed").length}.
      </p>
      <p className="helper">
        Operational timings are not human usability observations. Engine-call
        time includes subprocess startup, scoring and explanations. Pre-commit
        total excludes the final database commit and network. Cold-start and
        separate engine stages are not recorded.
      </p>
      {stats ? (
        <dl className="evidence-fields">
          {Object.entries(stats).map(([key, value]) => (
            <div key={key}>
              <dt>
                {
                  (
                    {
                      n: "Measured completed runs",
                      mean: "Mean seconds",
                      median: "Median seconds",
                      sd: "Sample standard deviation seconds",
                      p95: "95th percentile seconds (nearest rank)",
                    } as Record<string, string>
                  )[key]
                }
              </dt>
              <dd>{value === null ? "Unavailable (n < 2)" : String(value)}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p>No saved execution timings available.</p>
      )}
      <div className="table-scroll">
        <table>
          <caption>Repeat consistency by immutable scenario version</caption>
          <thead>
            <tr>
              <th scope="col">Version</th>
              <th scope="col">Completed runs</th>
              <th scope="col">Ordered action IDs and exact scores</th>
            </tr>
          </thead>
          <tbody>
            {groups.map(([version, items]) => {
              const signatures = new Set(
                (items || []).map((run) =>
                  JSON.stringify(
                    run.recommendations.map((r) => [r.id, r.score]),
                  ),
                ),
              );
              return (
                <tr key={version}>
                  <th scope="row">
                    <code>{version}</code>
                  </th>
                  <td>{items?.length}</td>
                  <td>
                    {(items?.length || 0) < 2
                      ? "Insufficient repeats"
                      : signatures.size === 1
                        ? "Consistent across saved repeats"
                        : "Mismatch — inspect raw runs"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="table-scroll">
        <table>
          <caption>Saved timing values (seconds, unrounded)</caption>
          <thead>
            <tr>
              <th scope="col">Run ID</th>
              <th scope="col">Status</th>
              <th scope="col">Engine call</th>
              <th scope="col">Pre-commit total</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <th scope="row">
                  <code>{run.id}</code>
                </th>
                <td>{run.status}</td>
                <td>{run.timings?.ranking_seconds ?? "Unavailable"}</td>
                <td>{run.timings?.total_seconds ?? "Unavailable"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
