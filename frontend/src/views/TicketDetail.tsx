import { useState } from "react";
import { Store, Ticket } from "../api/types";
import {
  Modal,
  Urgency,
  Team,
  Status,
  Select,
  Action,
} from "../components/common";
import { title, duration, remaining, format, rank } from "../core";
import { FileCheck2, ShieldCheck, UserRoundCheck } from "lucide-react";

export function Detail({
  data,
  t,
  open,
  exit,
  act,
}: {
  data: Store;
  t: Ticket;
  open: (n: number) => void;
  exit: () => void;
  act: Action;
}) {
  const c = data.config;
  const members = data.tickets.filter(
    (x) => x.parent === (t.parent || t.id) || x.id === (t.parent || t.id),
  );
  const [field, setField] = useState("intent"),
    [reason, setReason] = useState(""),
    [value, setValue] = useState(""),
    [notice, say] = useState("");
  const opts: Record<string, string[]> = {
    intent: Object.keys(c.intents),
    urgency: rank,
    queue: c.queues,
  };
  if (t.draft) opts.draft_status = ["accepted", "edited", "rejected"];
  const draft = t.draft;
  return (
    <Modal heading={"Ticket #" + t.id} exit={exit}>
      <article>
        <div className="line">
          <Urgency t={t} />
          <Team t={t} />
          <Status t={t} />
        </div>
        <h2>{title(t)}</h2>
        <p className="muted">
          {t.channel} · {t.customer_tier} · {format(t.created_at)}
        </p>
        <div className="message">{t.body || "No additional message."}</div>
        <div className="privacy">
          <ShieldCheck size={17} />
          Redaction report ·{" "}
          {Object.entries(t.findings)
            .map(([k, n]) => k + " × " + n)
            .join(" · ") || "No matches"}
        </div>
        {!t.triggers.includes("vulnerable") && (
          <p>
            Customer tone · {t.sentiment}. {c.tone[t.sentiment]}
          </p>
        )}
        {t.triggers.length > 0 && (
          <div className="review">
            <h3>
              <UserRoundCheck size={18} />
              Human review required
            </h3>
            {t.triggers.map((k) => (
              <p key={k}>
                <b>{k.replace("_", " ")}</b> · {c.triggers[k]}
              </p>
            ))}
          </div>
        )}
        {draft ? (
          <section className="draft">
            <h3>
              <FileCheck2 size={19} />
              Draft reply {t.draft_status !== "draft" && " · " + t.draft_status}
            </h3>
            <p className="pre">{draft.text}</p>
            {draft.ids.map((id) => {
              const p = c.passages.find((p) => p.id === id)!;
              return (
                <details key={id}>
                  <summary>
                    [{p.citation}] {p.title}
                  </summary>
                  <p>{p.body}</p>
                  <p>Review by {p.review_by}</p>
                </details>
              );
            })}
          </section>
        ) : (
          <p>
            <b>No draft</b> · {t.no_draft}
          </p>
        )}
        <section className="trace">
          <h3>Routing trace</h3>
          {t.rules.map((id) => (
            <p key={id}>
              <code>{id}</code> {c.rules[id]}
            </p>
          ))}
          <p className="muted">
            Rules v{c.versions.rules} · {t.customer_tier} tier ·{" "}
            {t.corrected ? "Human correction applied" : "Baseline"}
          </p>
        </section>
        <details open>
          <summary>
            Classification · {Math.round(t.confidence * 100)}% confidence
          </summary>
          <p>
            <b>{t.intent}</b> · {c.intents[t.intent]}
          </p>
          <p>
            <b>{t.urgency}</b> · {c.urgency[t.urgency]}
          </p>
          <p>Signals · {t.signals.join(" · ")}</p>
          <p>
            Language · {t.language}
            {t.triggers.includes("language") ? " (low confidence)" : ""}
          </p>
        </details>
        <details>
          <summary>
            First response · {duration(remaining(t, data.now))} · SLA trace
          </summary>
          <p>
            {t.sla.policy} · {t.sla.window} min target · 09:00–17:00 UTC
            weekdays · {c.versions.calendar}
          </p>
          {(["first", "resolution"] as const).map((key) => (
            <div key={key}>
              <b>
                {key === "first" ? "First response" : "Resolution"} ·{" "}
                {format(t.sla[key].target)}
              </b>
              {t.sla[key].trace.map((s) => (
                <p key={s}>{s}</p>
              ))}
            </div>
          ))}
        </details>
        {members.length > 1 && (
          <details>
            <summary>Linked reports · {members.length}</summary>
            {members.map((m) => (
              <button key={m.id} className="text" onClick={() => open(m.id)}>
                #{m.id} ·{" "}
                {m.parent
                  ? Math.round(m.similarity * 100) + "% match"
                  : "Parent"}
              </button>
            ))}
          </details>
        )}
        <details>
          <summary>Review a decision</summary>
          {!data.writer ? (
            <p>
              Read-only demo. Use the local console with a writer key to record
              a correction.
            </p>
          ) : (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await act(
                    "/tickets/" + t.id + "/override",
                    { field, value, reason },
                    "Correction recorded",
                  );
                  say("Correction recorded in the audit log.");
                  setReason("");
                } catch (e) {
                  say(String(e));
                }
              }}
            >
              <Select
                label="Field"
                options={Object.keys(opts)}
                value={field}
                set={(v) => {
                  setField(v);
                  setValue("");
                }}
              />
              <Select
                label="New value"
                options={["", ...opts[field]]}
                value={value}
                set={setValue}
              />
              <Select
                label="Reason code"
                options={["", ...c.reasons]}
                value={reason}
                set={setReason}
              />
              <button className="btn primary" disabled={!value || !reason}>
                Record correction
              </button>
              <p role="status">{notice}</p>
            </form>
          )}
        </details>
      </article>
    </Modal>
  );
}
