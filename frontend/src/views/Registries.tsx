import { Config } from "../api/types";
import { Table } from "./Metrics";
export function Registries({ c }: { c: Config }) {
  return (
    <>
      <h1>Registries</h1>
      <p>
        Read-only rules and approved wording for this replay. All times are UTC.
      </p>
      <section className="panel box">
        {Object.entries({
          "Intent definitions": c.intents,
          "Urgency definitions": c.urgency,
          "Handling tone": c.tone,
          "Routing rules": c.rules,
          "Review triggers": c.triggers,
          "Holiday calendar": c.holidays,
          Versions: c.versions,
        }).map(([k, v], i) => (
          <details key={k} open={i === 0}>
            <summary>{k}</summary>
            <Table head={["Name", "Definition"]} rows={Object.entries(v)} />
          </details>
        ))}
        <details>
          <summary>SLA policies</summary>
          <p>
            Monday to Friday, 09:00–17:00 UTC excluding listed holidays.
            Effective dates include the start day.
          </p>
          <Table
            head={[
              "Version",
              "Effective",
              "Queue",
              "Urgency",
              "First (min)",
              "Resolution (min)",
            ]}
            rows={c.policies.map((p) => [
              p.version,
              p.effective_from,
              p.queue,
              p.urgency,
              p.first,
              p.resolution,
            ])}
          />
        </details>
        <details>
          <summary>Passage library</summary>
          {c.passages.map((p) => (
            <div key={p.id}>
              <h3>
                {p.citation} · {p.title}
              </h3>
              <p>{p.body}</p>
              <p>
                {p.status} · Review by {p.review_by}
              </p>
            </div>
          ))}
        </details>
      </section>
    </>
  );
}
