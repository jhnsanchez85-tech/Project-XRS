"use client";
import { useEffect, useState } from "react";
import { api } from "./client";

type ObservedMetrics = {
  groups: {
    condition: string;
    participants: number;
    mean_ratings: Record<string, number>;
    task_completion_rate: number;
  }[];
  minimum_group_size: number;
  usability: {
    participants: number;
    mean_sus_score: number;
    scope: string;
  } | null;
};
export function ResearchMetrics() {
  const [studies, setStudies] = useState<{ id: string; name: string }[]>([]);
  const [selected, setSelected] = useState("");
  const [data, setData] = useState<ObservedMetrics | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api<typeof studies>("/research/studies")
      .then(setStudies)
      .catch((e) => setError(e.message));
  }, []);
  return (
    <section className="analytics-panel">
      <h2>Observed evaluation metrics</h2>
      <p>
        Consent-gated observations only. Groups smaller than five participants
        are suppressed. These are descriptive statistics, not evidence of a
        treatment effect.
      </p>
      <label>
        Study for metrics
        <select
          value={selected}
          onChange={(e) => {
            setSelected(e.target.value);
            setData(null);
          }}
        >
          <option value="">Select a study</option>
          {studies.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </label>
      <button
        disabled={!selected || busy}
        onClick={async () => {
          setBusy(true);
          setError("");
          try {
            setData(
              await api<ObservedMetrics>(
                "/research/export/aggregate?study_id=" +
                  encodeURIComponent(selected),
              ),
            );
          } catch (e) {
            setError(e instanceof Error ? e.message : "Metrics unavailable");
          } finally {
            setBusy(false);
          }
        }}
      >
        Load observed metrics
      </button>
      {error && <p role="alert">{error}</p>}
      {!data && (
        <p>
          No metrics loaded. Recruitment remains closed until scientific and
          institutional launch gates pass.
        </p>
      )}
      {data && (
        <>
          {!data.groups.length ? (
            <p>
              No condition has enough eligible completed observations to
              display.
            </p>
          ) : (
            data.groups.map((g) => (
              <section key={g.condition}>
                <h3>
                  Condition {g.condition} · n={g.participants}
                </h3>
                <p>
                  Task completion: {(100 * g.task_completion_rate).toFixed(1)}%
                </p>
                <table>
                  <caption>Observed mean ratings, 1–7 scale</caption>
                  <thead>
                    <tr>
                      <th>Measure</th>
                      <th>Mean</th>
                      <th>Rating</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(g.mean_ratings).map(([key, value]) => (
                      <tr key={key}>
                        <th scope="row">{key.replaceAll("_", " ")}</th>
                        <td>{value.toFixed(2)}</td>
                        <td>
                          <meter
                            min={1}
                            max={7}
                            value={value}
                            aria-label={`${g.condition} ${key}: ${value} of 7`}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
            ))
          )}
          <h3>Overall usability (SUS)</h3>
          {data.usability ? (
            <p>
              {data.usability.mean_sus_score.toFixed(2)} / 100 · n=
              {data.usability.participants}. {data.usability.scope}. SUS is a
              scale score, not a percentage.
            </p>
          ) : (
            <p>
              Insufficient eligible final SUS responses. No score is imputed.
            </p>
          )}
        </>
      )}
    </section>
  );
}

export type ResearchSummary = {
  target: number;
  enrolled: number;
  withdrawn: number;
  completed: number;
  sequences: Record<string, number>;
  engine_ready: boolean;
};

export function ResearchDashboard({ data }: { data: ResearchSummary }) {
  const labels = ["Enrolled", "Completed", "Withdrawn"];
  return (
    <section className="research-dashboard">
      <dl className="research-totals">
        {[data.enrolled, data.completed, data.withdrawn].map((value, index) => (
          <div key={index}>
            <dt>{labels[index]}</dt>
            <dd>
              {value}
              {index === 0 && <small> / {data.target}</small>}
            </dd>
          </div>
        ))}
      </dl>
      <h2>Sequence allocation</h2>
      <p>
        Target: five participants per sequence. Withdrawals remain in allocation
        counts.
      </p>
      <div className="sequence-chart">
        {Object.entries(data.sequences).map(([sequence, count]) => (
          <div key={sequence}>
            <label htmlFor={`sequence-${sequence}`}>{sequence}</label>
            <meter
              id={`sequence-${sequence}`}
              min={0}
              max={5}
              value={count}
              aria-label={`${sequence}: ${count} / 5`}
            />
            <span>{count} / 5</span>
          </div>
        ))}
      </div>
      <p className="helper">
        Counts reflect operational records; they are not research outcomes.
      </p>
    </section>
  );
}
