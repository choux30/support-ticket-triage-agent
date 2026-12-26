import { Store } from "../api/types";
import { Action, Urgency, Team } from "../components/common";
import { title, format } from "../core";
import { Layers, TrendingUp } from "lucide-react";
export function Clusters({
  data,
  open,
  act,
}: {
  data: Store;
  open: (n: number) => void;
  act: Action;
}) {
  const ids = [...new Set(data.tickets.map((t) => t.parent).filter(Boolean))];
  return (
    <>
      <h1>Clusters</h1>
      <p>
        Suggested groups across 90 days. Confirmation links reports and keeps
        every ticket.
      </p>
      {ids.map((id) => {
        const t = data.tickets.find((t) => t.id === id)!,
          members = data.tickets.filter((x) => x.parent === id),
          done = data.confirmed[t.id]?.length === members.length + 1;
        return (
          <section key={id} className="panel box">
            <div className="line">
              <Layers size={18} />
              <b>{members.length + 1} reports</b>
              <Team t={t} />
              <Urgency t={t} />
            </div>
            <h2>
              <button className="text" onClick={() => open(t.id)}>
                {title(t)}
              </button>
            </h2>
            {members.length >= 9 && (
              <p className="line amber">
                <TrendingUp size={18} />
                Surge · at least 10 reports in 2 hours
              </p>
            )}
            <p>
              Parent #{id} · First response by {format(t.sla.first.target)}
            </p>
            <p>
              Same intent and identifiers, at least 76% shared word overlap
              within 120 minutes of the parent.
            </p>
            <details>
              <summary>
                Compare reports · {done ? "Confirmed" : "Pending review"}
              </summary>
              {members.map((x) => (
                <div key={x.id}>
                  <button className="text" onClick={() => open(x.id)}>
                    #{x.id} · {title(x)} · {Math.round(100 * x.similarity)}%
                    match
                  </button>
                </div>
              ))}
            </details>
            {data.writer && (
              <button
                className="btn primary"
                onClick={() =>
                  act(
                    "/clusters/" + t.id + "/confirm-merge?confirm=" + !done,
                    {},
                    done ? "Confirmation removed" : "Links confirmed",
                  ).catch((e) => alert(e))
                }
              >
                {done ? "Undo confirmation" : "Confirm links"}
              </button>
            )}
          </section>
        );
      })}
    </>
  );
}
