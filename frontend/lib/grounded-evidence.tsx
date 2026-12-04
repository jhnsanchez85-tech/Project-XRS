import { Recommendation } from "./client";

type ObjectValue = Record<string, unknown>;
function object(raw: string): ObjectValue | null {
  try {
    const value: unknown = JSON.parse(raw);
    return value && typeof value === "object" && !Array.isArray(value)
      ? (value as ObjectValue)
      : null;
  } catch {
    return null;
  }
}
function scalar(value: unknown): string {
  return typeof value === "string" ? value : (JSON.stringify(value) ?? "—");
}
function Fields({ data }: { data: ObjectValue }) {
  return (
    <dl className="evidence-fields">
      {Object.entries(data).map(([key, value]) => (
        <div key={key}>
          <dt>{key.replaceAll("_", " ")}</dt>
          <dd>{scalar(value)}</dd>
        </div>
      ))}
    </dl>
  );
}
function Raw({ text }: { text: string }) {
  return (
    <details className="raw-evidence">
      <summary>Original evidence (unchanged)</summary>
      <pre>{text}</pre>
    </details>
  );
}
export function GroundedEvidence({
  evidence,
}: {
  evidence: NonNullable<Recommendation["evidence"]>[number];
}) {
  const data = object(evidence.text);
  const triple =
    evidence.kind === "knowledge_graph" &&
    data &&
    ["subject", "predicate", "object"].every(
      (key) => typeof data[key] === "string",
    );
  return (
    <section
      className="grounded-evidence"
      aria-label={evidence.kind.replaceAll("_", " ") + " evidence"}
    >
      <h5>{evidence.kind.replaceAll("_", " ")}</h5>
      {triple && data ? (
        <figure>
          <figcaption>Grounded RDF triple</figcaption>
          <ol className="rdf-triple">
            {["subject", "predicate", "object"].map((key) => (
              <li key={key}>
                <strong>{key}</strong>
                <code>{String(data[key])}</code>
              </li>
            ))}
          </ol>
          <p className="helper">
            Read as subject → predicate → object. This is a knowledge-graph
            statement, not causal evidence.
          </p>
        </figure>
      ) : data ? (
        <Fields data={data} />
      ) : (
        <p>{evidence.text}</p>
      )}
      {evidence.source_uri && (
        <p>
          Source URI: <code>{evidence.source_uri}</code>
        </p>
      )}
      <Raw text={evidence.text} />
    </section>
  );
}
export function ContrastiveExplanation({ raw }: { raw: string }) {
  const data = object(raw);
  const deltas = data?.contribution_deltas_preferred_minus_alternative;
  const values =
    deltas && typeof deltas === "object" && !Array.isArray(deltas)
      ? Object.entries(deltas).filter(
          (entry): entry is [string, number] =>
            typeof entry[1] === "number" && Number.isFinite(entry[1]),
        )
      : [];
  const scale = Math.max(...values.map(([, value]) => Math.abs(value)), 1e-12);
  return (
    <section
      className="contrast-view"
      aria-label="Contrastive score comparison"
    >
      {data ? (
        <>
          <Fields
            data={Object.fromEntries(
              Object.entries(data).filter(
                ([key]) =>
                  key !== "contribution_deltas_preferred_minus_alternative",
              ),
            )}
          />
          {!!values.length && (
            <figure>
              <figcaption>
                Contribution differences: preferred minus alternative
              </figcaption>
              <p className="helper">
                Negative values favor the alternative; positive values favor the
                preferred action. Values below are unrounded.
              </p>
              <table>
                <thead>
                  <tr>
                    <th scope="col">Feature</th>
                    <th scope="col">Difference</th>
                    <th scope="col">Signed comparison</th>
                  </tr>
                </thead>
                <tbody>
                  {values.map(([key, value]) => (
                    <tr key={key}>
                      <th scope="row">{key}</th>
                      <td>{String(value)}</td>
                      <td>
                        <div className="signed-comparison" aria-hidden="true">
                          <span
                            style={{
                              left:
                                value < 0
                                  ? `${50 - (Math.abs(value) / scale) * 50}%`
                                  : "50%",
                              width: `${(Math.abs(value) / scale) * 50}%`,
                            }}
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </figure>
          )}
        </>
      ) : (
        <p>{raw}</p>
      )}
      <Raw text={raw} />
    </section>
  );
}
export function CounterfactualExplanation({ raw }: { raw: string }) {
  const data = object(raw);
  const rows = Array.isArray(data?.single_feature_counterfactuals)
    ? data.single_feature_counterfactuals.filter(
        (row): row is ObjectValue =>
          !!row && typeof row === "object" && !Array.isArray(row),
      )
    : [];
  return (
    <section
      className="counterfactual-view"
      aria-label="Model-score counterfactual thresholds"
    >
      <p className="notice">
        Model sensitivity only. These thresholds do not establish that a real
        intervention will cause an outcome.
      </p>
      {data ? (
        <>
          <Fields
            data={Object.fromEntries(
              Object.entries(data).filter(
                ([key]) => key !== "single_feature_counterfactuals",
              ),
            )}
          />
          {!!rows.length && (
            <div className="table-scroll">
              <table>
                <caption>
                  Original single-feature thresholds (unrounded)
                </caption>
                <thead>
                  <tr>
                    {[
                      "Feature",
                      "Weight",
                      "Current alternative value",
                      "Required increase",
                      "Value to overtake",
                      "Within normalized range",
                    ].map((label) => (
                      <th scope="col" key={label}>
                        {label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row, index) => (
                    <tr key={index}>
                      {[
                        "feature",
                        "weight",
                        "current_alternative_value",
                        "required_increase",
                        "required_value_to_overtake",
                        "within_normalized_range_0_1",
                      ].map((key) => (
                        <td key={key}>{scalar(row[key])}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      ) : (
        <p>{raw}</p>
      )}
      <Raw text={raw} />
    </section>
  );
}
