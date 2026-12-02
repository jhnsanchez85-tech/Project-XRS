"use client";
import { useEffect, useState } from "react";
import { api, download } from "./client";
type Study = {
  id: string;
  name: string;
  status: string;
  protocol_version: string;
  instrument_version: string;
  approval_reference: string;
};
export function StudyManager({ administrator }: { administrator: boolean }) {
  const [studies, setStudies] = useState<Study[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const load = async () => setStudies(await api<Study[]>("/research/studies"));
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);
  const run = async (action: () => Promise<void>) => {
    setError("");
    setMessage("");
    try {
      await action();
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Study action failed");
    }
  };
  return (
    <section className="study-manager">
      <div className="section-heading">
        <h2>Versioned studies</h2>
        <button onClick={() => setFormOpen(!formOpen)}>
          Create study draft
        </button>
      </div>
      <p className="helper">
        Study tasks can only be published from a hash-verified scientific
        artifact. Publishing records an approval reference; enrollment also
        requires the operator to configure the active study and open
        recruitment.
      </p>
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="notice success">
          {message}
        </p>
      )}
      {formOpen && (
        <form
          className="form-panel"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            run(async () => {
              let instrument;
              try {
                instrument = JSON.parse(String(form.get("instrument")));
              } catch {
                throw new Error(
                  "Instrument: enter valid JSON containing the approved wording, version, source and reviewer.",
                );
              }
              await api("/research/studies", {
                method: "POST",
                body: JSON.stringify({
                  name: form.get("name"),
                  protocol_version: form.get("protocol_version"),
                  consent_version: form.get("consent_version"),
                  consent_text: form.get("consent_text"),
                  instrument,
                }),
              });
              setFormOpen(false);
              setMessage("Draft stored. No participants have been enrolled.");
            });
          }}
        >
          <label>
            Study name
            <input name="name" required maxLength={160} />
          </label>
          <div className="form-columns">
            <label>
              Approved protocol version
              <input name="protocol_version" required maxLength={100} />
            </label>
            <label>
              Consent version
              <input name="consent_version" required maxLength={100} />
            </label>
          </div>
          <label>
            Approved English informed consent
            <textarea
              name="consent_text"
              required
              minLength={50}
              maxLength={32000}
              rows={8}
            />
          </label>
          <label>
            Approved instrument JSON
            <textarea name="instrument" required rows={10} />
            <small>
              Required keys: version, approved_by, source, sus.en (exactly ten
              approved items in canonical order). Do not invent or translate
              questionnaire wording.
            </small>
          </label>
          <button className="primary">Save study draft</button>
        </form>
      )}
      {!studies.length ? (
        <p>No study drafts or published protocols.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">Study</th>
                <th scope="col">Protocol</th>
                <th scope="col">Instrument</th>
                <th scope="col">Status</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {studies.map((study) => (
                <tr key={study.id}>
                  <td>
                    {study.name}
                    <small className="reference">{study.id}</small>
                  </td>
                  <td>{study.protocol_version}</td>
                  <td>{study.instrument_version}</td>
                  <td>{study.status}</td>
                  <td>
                    {administrator && study.status === "draft" && (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          const form = new FormData(e.currentTarget);
                          if (
                            window.confirm(
                              "Publish this immutable protocol using verified frozen task packages?",
                            )
                          )
                            run(async () => {
                              await api(
                                `/research/studies/${study.id}/publish`,
                                {
                                  method: "POST",
                                  body: JSON.stringify({
                                    approval_reference:
                                      form.get("approval_reference"),
                                  }),
                                },
                              );
                              setMessage(
                                "Verified study published. Recruitment remains controlled by deployment configuration.",
                              );
                            });
                        }}
                      >
                        <label>
                          Institutional approval reference
                          <input
                            name="approval_reference"
                            required
                            minLength={10}
                            maxLength={1000}
                          />
                        </label>
                        <button>Verify artifacts and publish</button>
                      </form>
                    )}
                    {administrator && study.status === "published" && (
                      <button
                        onClick={() => {
                          if (
                            window.confirm(
                              "Close this study? Task collection will stop; withdrawal remains available.",
                            )
                          )
                            run(async () => {
                              await api(`/research/studies/${study.id}/close`, {
                                method: "POST",
                              });
                            });
                        }}
                      >
                        Close study
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="actions">
        <button
          onClick={() =>
            run(() =>
              download(
                "/research/variable-dictionary",
                "projectxrs-variable-dictionary.json",
              ),
            )
          }
        >
          Download variable dictionary
        </button>
        <button
          onClick={() =>
            run(() =>
              download(
                "/research/export?format=csv",
                "projectxrs-research.csv",
              ),
            )
          }
        >
          Export pseudonymized CSV
        </button>
      </div>
    </section>
  );
}
