import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import { Store } from "./api/types";
import { load, offline, request } from "./api/client";
import {
  Inbox,
  Layers,
  ChartNoAxesColumn,
  LibraryBig,
  Upload,
  FlaskConical,
  ChevronDown,
  Clock3,
  CircleHelp,
} from "lucide-react";
import { Modal, Action } from "./components/common";
import Queue from "./views/Queue";
import { Detail } from "./views/TicketDetail";
import { Clusters } from "./views/Clusters";
import { Metrics } from "./views/Metrics";
import { Registries } from "./views/Registries";
import { Import } from "./views/Import";
const nav = ["Queue", "Clusters", "Metrics", "Registries", "Import"];
function App() {
  const [data, store] = useState<Store>(),
    [page, go] = useState(0),
    [id, open] = useState(0),
    [profile, show] = useState(false),
    [key, input] = useState(""),
    [error, warn] = useState(""),
    [notice, say] = useState("");
  useEffect(() => {
    load()
      .then(store)
      .catch((e) => warn(String(e)));
  }, []);
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (
        e.key === "/" &&
        !document.querySelector("dialog") &&
        document.activeElement?.tagName !== "INPUT" &&
        page === 0
      ) {
        e.preventDefault();
        document
          .querySelector<HTMLInputElement>('input[type="search"]')
          ?.focus();
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, [page]);
  if (!data) return <main>{error || "Loading the synthetic queue…"}</main>;
  const t = data.tickets.find((t) => t.id === id);
  const act: Action = async (path, body, msg) => {
    await request(path, body);
    store(await load());
    say(msg);
    setTimeout(() => say(""), 3200);
  };
  return (
    <>
      <header>
        <div className="shell bar">
          <div className="brand">
            <svg aria-hidden width="34" height="34" viewBox="0 0 36 36">
              <rect width="36" height="36" rx="10" fill="#087e78" />
              <path fill="white" d="M8 9h13l8 9-8 9H8l8-9z" />
              <path fill="#087e78" d="M6 12h9l5 6-5 6H6l6-6z" />
              <path fill="#92ede1" d="M6 15h6l2.5 3-2.5 3H6l2.5-3Z" />
            </svg>
            Dispatch
          </div>
          <nav>
            {nav.map((s, i) => {
              const Icon = [
                Inbox,
                Layers,
                ChartNoAxesColumn,
                LibraryBig,
                Upload,
              ][i];
              return (
                <button
                  key={s}
                  aria-current={page === i ? "page" : undefined}
                  onClick={() => {
                    go(i);
                    window.scrollTo(0, 0);
                  }}
                >
                  <Icon size={18} />
                  {s}
                </button>
              );
            })}
          </nav>
          <div className="tools">
            <span className="demo">
              <FlaskConical size={15} />
              Synthetic demo
            </span>
            <button
              className="avatar"
              aria-label="KR · Demo guide and access"
              onClick={() => show(true)}
            >
              <span>KR</span>
              <ChevronDown size={15} />
            </button>
          </div>
        </div>
      </header>
      <main className="shell">
        {
          [
            <Queue data={data} open={open} />,
            <Clusters data={data} open={open} act={act} />,
            <Metrics data={data} />,
            <Registries c={data.config} />,
            <Import data={data} act={act} />,
          ][page]
        }
        <footer>
          <span>
            <Clock3 size={15} />
            Replay · Dec 23, 2026 · 15:00 UTC
          </span>
          <button className="text" onClick={() => show(true)}>
            <CircleHelp size={15} />
            Demo guide
          </button>
          <span>Taxonomy, rules, passages, corpus &amp; seed v1.0</span>
        </footer>
      </main>
      {t && (
        <Detail
          key={id}
          data={data}
          open={open}
          t={t}
          act={act}
          exit={() => open(0)}
        />
      )}
      {profile && (
        <Modal
          heading="Demo guide and access"
          small
          exit={() => {
            show(false);
            warn("");
            input("");
          }}
        >
          <article>
            <h2>Explore Dispatch</h2>
            <p>
              These 1,200 fictional tickets replay 90 days ending Dec 23, 2026
              at 15:00 UTC. The current queue covers the final day and any
              imported tickets. Times are frozen to keep the demo reproducible.
            </p>
            <p>
              Review the recommendations below. All customer-facing decisions
              stay with a person.
            </p>
            {[
              "Account takeover",
              "Angry refund request",
              "Outage surge",
              "Private details removed",
              "Embedded instruction",
              "Sensitive billing request",
            ].map((s, i) => {
              const n = [4201, 4202, 4203, 4243, 4244, 4245][i];
              return (
                <div key={s}>
                  <button
                    className="text"
                    onClick={() => {
                      show(false);
                      open(n);
                    }}
                  >
                    #{n} · {s}
                  </button>
                </div>
              );
            })}
            <h3>
              {offline
                ? "Read-only snapshot"
                : data.writer
                  ? "Writer access"
                  : "Reader access"}
            </h3>
            {offline ? (
              <p>
                Use the local project to import tickets, review drafts or change
                assignments.
              </p>
            ) : data.writer ? (
              <button
                className="btn"
                onClick={async () => {
                  store(
                    await load(
                      (await request<{ reader: string }>("/session")).reader,
                    ),
                  );
                  show(false);
                }}
              >
                Return to reader
              </button>
            ) : (
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    let d = await load(key);
                    if (!d.writer) throw Error("Writer key required");
                    store(d);
                    input("");
                    warn("");
                    show(false);
                  } catch {
                    warn("Check the writer key.");
                  }
                }}
              >
                <label>
                  Writer key
                  <input
                    type="password"
                    value={key}
                    onChange={(e) => input(e.target.value)}
                  />
                </label>
                <button className="btn primary">Unlock writer tools</button>
                <p role="alert">{error}</p>
              </form>
            )}
          </article>
        </Modal>
      )}
      {notice && (
        <div role="status" className="toast">
          {notice}
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
