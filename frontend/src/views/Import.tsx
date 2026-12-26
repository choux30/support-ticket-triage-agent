import { useState } from "react";
import { Store, Preview, Dict } from "../api/types";
import { request } from "../api/client";
import { Action, Select } from "../components/common";
import { Table } from "./Metrics";
const fields = [
  "subject",
  "body",
  "created_at",
  "channel",
  "customer_tier",
  "language_tag",
  "external_ref",
];
const sample =
  "subject,body,created_at,channel\nHow do I add a teammate?,My email is demo@example.test,2026-12-23T14:53:00Z,email";
export function Import({ data, act }: { data: Store; act: Action }) {
  const [raw, edit] = useState(sample),
    [format, set] = useState("csv"),
    [mapping, map] = useState<Dict>({}),
    [preview, show] = useState<Preview>(),
    [msg, say] = useState("");
  let headers: string[] = [];
  try {
    headers =
      format === "csv"
        ? raw
            .split("\n")[0]
            .split(",")
            .map((s) => s.trim().replace(/^"|"$/g, ""))
        : Object.keys(JSON.parse(raw)[0]);
  } catch {}
  const payload = { format, mapping, data: raw };
  function reset() {
    show(undefined);
    say("");
  }
  return (
    <>
      <h1>Import tickets</h1>
      <p>
        Use synthetic examples only. The server discards original text after
        redaction. Preview the replacements before committing.
      </p>
      <section className="panel box">
        <h2>CSV or JSON</h2>
        {!data.writer ? (
          <>
            <p>
              This reader copy shows a sample preview. To upload or paste data,
              start the local server and unlock writer tools from the profile
              menu.
            </p>
            <pre>{sample}</pre>
            <h3>Redacted preview</h3>
            <p>How do I add a teammate?</p>
            <p>My email is [EMAIL] · EMAIL × 1</p>
          </>
        ) : (
          <>
            <Select
              label="Format"
              options={["csv", "json"]}
              value={format}
              set={(v) => {
                reset();
                set(v);
              }}
            />
            <label>
              Choose file
              <input
                type="file"
                accept=".csv,.json"
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (f) {
                    reset();
                    set(
                      f.name.toLowerCase().endsWith(".json") ? "json" : "csv",
                    );
                    edit(await f.text());
                    map({});
                  }
                }}
              />
            </label>
            <label>
              Paste tickets
              <textarea
                value={raw}
                rows={6}
                onChange={(e) => {
                  reset();
                  edit(e.target.value);
                }}
              />
            </label>
            <h3>Map columns</h3>
            <div className="filters">
              {fields.map((k) => (
                <Select
                  key={k}
                  label={k}
                  value={mapping[k] || k}
                  options={[...new Set([k, ...headers])]}
                  set={(v) => {
                    reset();
                    map({ ...mapping, [k]: v });
                  }}
                />
              ))}
            </div>
            <button
              className="btn"
              onClick={async () => {
                reset();
                try {
                  show(await request<Preview>("/imports", payload));
                } catch (e) {
                  say(String(e));
                }
              }}
            >
              Preview redactions
            </button>
            {preview && (
              <>
                <p>
                  {preview.valid} of {preview.rows} valid
                </p>
                {preview.errors.map((e) => (
                  <p key={e.row}>
                    Row {e.row} · {e.reason}
                  </p>
                ))}
                <Table
                  head={["Subject", "Body", "Redactions"]}
                  rows={preview.preview.map((t) => [
                    t.subject,
                    t.body,
                    JSON.stringify(t.findings),
                  ])}
                />
                <button
                  className="btn primary"
                  disabled={!preview.valid}
                  onClick={async () => {
                    try {
                      await act(
                        "/imports",
                        { ...payload, commit: true },
                        "Import recorded",
                      );
                      edit("");
                      reset();
                    } catch (e) {
                      say(String(e));
                    }
                  }}
                >
                  Import valid rows
                </button>
              </>
            )}
            <p role="alert">{msg}</p>
          </>
        )}
      </section>
      <section className="panel box">
        <h2>Import history</h2>
        {data.history.length ? (
          <Table
            head={["Time", "Added", "Skipped duplicates", "Rejected"]}
            rows={data.history.map((r) => [
              r.date,
              r.added,
              r.skipped,
              r.errors.length,
            ])}
          />
        ) : (
          <p>No imports recorded.</p>
        )}
      </section>
    </>
  );
}
