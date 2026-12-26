import { Store, Rate } from "../api/types";
import { rate } from "../core";
import { trends, cards } from "./Queue";
import { ReactNode } from "react";
export function Table({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <div
      className="scroll"
      tabIndex={0}
      role="region"
      aria-label={head[0] + " table"}
    >
      <table>
        <thead>
          <tr>
            {head.map((s) => (
              <th key={s}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Metrics({ data }: { data: Store }) {
  const m = data.metrics,
    b = m.runs.baseline,
    p = m.runs.planner;
  const missing = "Not run";
  function cost(r: typeof b) {
    return r.cost === null || !r.metrics["Routing accuracy"].n
      ? "Not available · cost or correct routes missing"
      : "$" +
          (r.cost / r.metrics["Routing accuracy"].n).toFixed(5) +
          " (" +
          r.metrics["Routing accuracy"].n +
          " correct)";
  }
  return (
    <>
      <h1>Metrics</h1>
      <p>
        Latest evaluation · {b.count} synthetic cases. These labels test the
        written rules. Real queue performance is unknown.
      </p>
      <section className="panel box">
        <h2>Evaluation results</h2>
        <p>
          {Object.values(b.gates).every(Boolean)
            ? "All baseline gates passed"
            : "Baseline gate failed"}{" "}
          · Duplicate pairs, redaction fixtures and fairness pairs use separate
          counts. The target review range for this test set is 20–40%. Planner
          results require a separate model run.
        </p>
        <Table
          head={["Measure", "Baseline", "Planner"]}
          rows={[
            ...Object.entries(b.metrics).map(([k, v]) => [
              k,
              rate(v),
              p ? rate(p.metrics[k]) : missing,
            ]),
            ["Model cost per correct route", cost(b), p ? cost(p) : missing],
          ]}
        />
        <details>
          <summary>Intent precision and recall</summary>
          <Table
            head={["Intent", "Precision", "Recall"]}
            rows={Object.entries(b.classes).map(([k, v]) => [
              k,
              rate(v.precision),
              rate(v.recall),
            ])}
          />
        </details>
        <details>
          <summary>Urgency confusion matrix</summary>
          <Table
            head={["Expected / predicted", ...Object.keys(b.matrix)]}
            rows={Object.entries(b.matrix).map(([k, v]) => [
              k,
              ...Object.values(v),
            ])}
          />
        </details>
        <details>
          <summary>Confidence calibration</summary>
          <Table
            head={["Confidence", "Intent accuracy"]}
            rows={Object.entries(b.calibration).map(([k, v]) => [k, rate(v)])}
          />
        </details>
      </section>
      <section className="panel box">
        <h2>Queue activity</h2>
        <p>
          All {m.total} records · 90-day seed plus imports. Live accuracy
          requires independent labels.
        </p>
        <Table
          head={["Queue measure", "Result"]}
          rows={[
            ["Human review", rate(m.abstention)],
            ["Draft acceptance", rate(m.acceptance)],
            ["Injection flags", m.injections],
            ...["intent", "urgency", "queue", "draft_status"].map((k) => [
              "Corrections · " + k,
              rate(m.overrides[k] || { n: 0, d: m.total }),
            ]),
            ...Object.entries(m.redactions).map(([k, v]) => [
              "Redactions · " + k,
              v,
            ]),
          ]}
        />
        <details>
          <summary>Daily queue trends · 14 days at 15:00 UTC</summary>
          <Table
            head={["Date", ...cards.map((c) => c.name)]}
            rows={trends(data)}
          />
        </details>
      </section>
    </>
  );
}
