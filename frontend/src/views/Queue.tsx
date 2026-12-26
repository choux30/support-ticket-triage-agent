import { useState } from "react";
import { Store, Ticket } from "../api/types";
import { duration, remaining, rank, sortBy, title, format } from "../core";
import { Channel, Urgency, Status, Team, Select } from "../components/common";
import {
  Inbox,
  Timer,
  UserRoundCheck,
  FileCheck2,
  Search,
  SlidersHorizontal,
  ArrowDownWideNarrow,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Layers,
  CalendarDays,
  X,
  ShieldCheck,
} from "lucide-react";

function Spark({ values, name }: { values: number[]; name: string }) {
  const lo = Math.min(...values),
    hi = Math.max(...values),
    id = name.split(" ")[0];
  const coords = values.map((v, i) => [
    i * 7,
    35 - ((v - lo) * 29) / Math.max(hi - lo, 1),
  ]);
  const d = coords
    .map(([x, y], i) =>
      i ? " S" + (x - 3.5) + "," + y + " " + x + "," + y : "M" + x + "," + y,
    )
    .join("");
  return (
    <svg className="spark" viewBox="0 0 92 42" aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".21" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={d + " L91,42 H0 Z"} fill={"url(#" + id + ")"} />
      <path
        d={d}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
      />
    </svg>
  );
}
export const cards = [
  { name: "Queue items", icon: Inbox, match: (t: Ticket, now: string) => true },
  {
    name: "Due within 1h",
    icon: Timer,
    match: (t: Ticket, now: string) => remaining(t, now) <= 60,
  },
  {
    name: "Human review",
    icon: UserRoundCheck,
    match: (t: Ticket) => t.state === "Human review",
  },
  {
    name: "Draft ready",
    icon: FileCheck2,
    match: (t: Ticket) => t.state === "Draft ready",
  },
];
export function trends(data: Store) {
  const rows = data.tickets.filter((t) => !t.parent && t.source === "seed");
  return Array.from({ length: 14 }, (_, i) => {
    const now = new Date(
      Date.parse(data.now) - (13 - i) * 86400000,
    ).toISOString();
    const list = rows.filter(
      (t) => t.created_at.slice(0, 10) === now.slice(0, 10),
    );
    return [
      now.slice(5, 10),
      ...cards.map((c) => list.filter((t) => c.match(t, now)).length),
    ];
  });
}
export default function Queue({
  data,
  open,
}: {
  data: Store;
  open: (n: number) => void;
}) {
  const [q, setQ] = useState(() => new URLSearchParams(location.hash.slice(1)));
  const [filters, toggle] = useState(false);
  const [page, go] = useState(0);
  const get = (key: string, fallback = "") => q.get(key) || fallback;
  function change(props: Record<string, string>) {
    let n = new URLSearchParams(q);
    Object.entries(props).forEach(([k, v]) => (v ? n.set(k, v) : n.delete(k)));
    setQ(n);
    go(0);
    try {
      history.replaceState(null, "", "#" + n.toString());
    } catch {}
  }
  const sort = get("sort", "SLA risk"),
    search = get("search"),
    group = !get("expand"),
    period = get("period", "Current queue");
  const card = cards[Number(get("card"))] ? Number(get("card")) : 0,
    now = data.now;
  const rows = data.tickets.filter(
    (t) =>
      period === "90-day history" ||
      t.created_at.slice(0, 10) === now.slice(0, 10) ||
      t.source !== "seed",
  );
  const groups: Record<number, number> = {};
  rows.forEach((t) => {
    if (t.parent) groups[t.parent] = (groups[t.parent] || 1) + 1;
  });
  const pool = rows.filter((t) => !group || !t.parent || search);
  const cfg = data.config;
  const opts = {
    queue: cfg.queues,
    urgency: rank,
    intent: Object.keys(cfg.intents),
    state: ["Draft ready", "Human review", "No draft"],
  };
  const keys = Object.keys(opts) as (keyof typeof opts)[];
  const filtered = pool.filter(
    (t) =>
      keys.every((k) => !get(k) || get(k) === t[k]) &&
      (!search ||
        [t.subject, t.body, t.intent, t.queue, "#" + t.id, ...t.triggers]
          .join(" ")
          .toLowerCase()
          .includes(search.toLowerCase())),
  );
  const list = filtered
    .filter((t) => (cards[card] || cards[0]).match(t, now))
    .sort((a, b) => sortBy(a, b, sort));
  const count = keys.filter((k) => get(k)).length + Number(!group);
  const reset = () =>
    change({
      queue: "",
      urgency: "",
      intent: "",
      state: "",
      expand: "",
      search: "",
      card: "",
    });
  const series = trends(data);
  return (
    <>
      <div className="heading">
        <div>
          <h1>Ticket queue</h1>
          <p>
            {sort === "SLA risk"
              ? "Sorted by first response deadline, then urgency."
              : sort === "Urgency"
                ? "Highest urgency first, then earliest deadline."
                : "Most recently received first."}
          </p>
        </div>
        <div className="picker">
          <CalendarDays size={17} />
          <select
            aria-label="Queue period"
            value={period}
            onChange={(e) => change({ period: e.target.value, card: "" })}
          >
            <option>Current queue</option>
            <option>90-day history</option>
          </select>
          <ChevronDown size={15} />
        </div>
      </div>
      <section aria-label="Quick filters" className="cards">
        {cards.map(({ name, icon: Icon, match }, i) => (
          <button
            className={"stat c" + i}
            aria-pressed={i === card}
            key={name}
            onClick={() => change({ card: i === card ? "" : String(i) })}
          >
            <span className="statLabel">
              <span>
                <Icon size={17} />
              </span>
              {name}
            </span>
            <b>
              {filtered.filter((t) => match(t, now)).length.toLocaleString()}
            </b>
            <Spark values={series.map((r) => Number(r[i + 1]))} name={name} />
          </button>
        ))}
      </section>
      <section className="panel queue" aria-label="Tickets">
        <div className="toolbar">
          <div className="search">
            <Search size={18} />
            <input
              type="search"
              aria-label="Search tickets"
              placeholder="Search tickets..."
              value={search}
              onChange={(e) => change({ search: e.target.value })}
            />
            {!search && <kbd>/</kbd>}
          </div>
          <button
            aria-expanded={filters}
            className="btn"
            onClick={() => toggle(!filters)}
          >
            <SlidersHorizontal size={16} />
            Filters{count ? " (" + count + ")" : ""}
          </button>
          <div className="sort picker">
            <ArrowDownWideNarrow size={17} />
            <select
              aria-label="Sort tickets"
              value={sort}
              onChange={(e) => change({ sort: e.target.value })}
            >
              <option>SLA risk</option>
              <option>Urgency</option>
              <option>Newest</option>
            </select>
            <ChevronDown size={15} />
          </div>
        </div>
        {filters && (
          <div className="filters">
            {keys.map((k) => (
              <Select
                key={k}
                label={k.charAt(0).toUpperCase() + k.slice(1)}
                options={opts[k]}
                value={get(k)}
                set={(v) => change({ [k]: v })}
                all
              />
            ))}
            <label className="inline">
              <input
                type="checkbox"
                checked={group}
                onChange={() => change({ expand: group ? "1" : "" })}
              />
              Group duplicates
            </label>
            <button className="text" onClick={reset}>
              Reset
            </button>
          </div>
        )}
        {!!(count || card || search) && (
          <div className="applied">
            {list.length} matching {list.length === 1 ? "item" : "items"}{" "}
            {keys
              .filter((k) => get(k))
              .map((k) => (
                <button key={k} onClick={() => change({ [k]: "" })}>
                  {get(k)} <X size={13} />
                </button>
              ))}
            <button className="text" onClick={reset}>
              Clear all
            </button>
          </div>
        )}
        <div className="grid labels">
          <span>Ticket</span>
          <span>Urgency</span>
          <span>Queue</span>
          <span>First response</span>
          <span>Outcome</span>
          <span />
        </div>
        {list.slice(page * 12, page * 12 + 12).map((t) => {
          const mins = remaining(t, now);
          return (
            <button
              key={t.id}
              className="grid ticket"
              onClick={() => open(t.id)}
            >
              <span className="subject">
                <Channel t={t} />
                <span className="summary">
                  <span className="rowtitle">
                    <strong>{title(t)}</strong>
                    {groups[t.id] && (
                      <span className="count">
                        <Layers size={13} />
                        {groups[t.id]}
                      </span>
                    )}
                    {!!Object.keys(t.findings).length && (
                      <ShieldCheck aria-label="Redacted" size={15} />
                    )}
                  </span>
                  <span className="meta">
                    #{t.id}
                    <i />
                    {t.intent}
                    {!t.triggers.includes("vulnerable") && (
                      <>
                        <i />
                        {t.sentiment === "Negative"
                          ? "Frustrated"
                          : t.sentiment}
                      </>
                    )}
                  </span>
                </span>
              </span>
              <Urgency t={t} />
              <Team t={t} />
              <span
                className={
                  "deadline " + (mins < 20 ? "red" : mins <= 60 ? "amber" : "")
                }
                title={format(t.sla.first.target) + " · " + t.sla.policy}
              >
                <span>{duration(mins)}</span>
                <span className="meter">
                  <span
                    style={{
                      width:
                        Math.min(
                          100,
                          Math.max(4, 100 - (100 * mins) / t.sla.window),
                        ) + "%",
                    }}
                  />
                </span>
              </span>
              <Status t={t} />
              <ChevronRight size={17} className="arrow" />
            </button>
          );
        })}
        {!list.length && (
          <div className="empty">
            No matching tickets.{" "}
            <button className="text" onClick={reset}>
              Clear filters
            </button>
          </div>
        )}
        <div className="pager">
          {list.length ? 1 + page * 12 : 0}–
          {Math.min(list.length, page * 12 + 12)} of {list.length} items <div />
          <button
            className="btn"
            aria-label="Previous page"
            disabled={page === 0}
            onClick={() => go(page - 1)}
          >
            <ChevronLeft size={16} />
          </button>
          <button
            aria-label="Next page"
            className="btn"
            disabled={(page + 1) * 12 >= list.length}
            onClick={() => go(page + 1)}
          >
            <ChevronRight size={16} />
          </button>
        </div>
      </section>
      <p className="fine">
        {group && !search
          ? "Duplicates grouped under their first report. "
          : ""}
        Searching includes individual reports. Card trends show 14 days of
        grouped seed data. See Metrics for daily counts.
      </p>
    </>
  );
}
