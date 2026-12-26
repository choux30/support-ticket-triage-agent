import hashlib
import json
import os
from contextlib import contextmanager

import psycopg
from psycopg.types.json import Jsonb as J

from app.registry import CONFIG, ROOT, VERSIONS
from app.services.evaluation import cases, evaluate


@contextmanager
def db(write=False):
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        if write:
            conn.execute("SELECT pg_advisory_xact_lock(4201)")
        yield conn


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def record(conn, event, actor="writer", **payload):
    entry = conn.execute("SELECT entry_hash FROM audit_log ORDER BY id DESC LIMIT 1").fetchone()
    prev = entry[0] if entry else "genesis"
    current = digest([prev, event, actor, payload])
    conn.execute(
        "INSERT INTO audit_log(event_type,actor,payload,previous_hash,entry_hash) VALUES (%s,%s,%s,%s,%s)",
        (event, actor, J(payload), prev, current),
    )


def verify(rows):
    prev = "genesis"
    for event, actor, payload, prior, current in rows:
        if prev != prior or current != digest([prior, event, actor, payload]):
            return False
        prev = current
    return True


def run(conn, path="baseline"):
    extra = [
        r[0]
        for r in conn.execute(
            "SELECT details FROM golden_cases WHERE id LIKE 'review-%' ORDER BY id"
        )
    ]
    result = evaluate(path, extra)
    conn.execute(
        "INSERT INTO eval_runs(path,versions,result) VALUES (%s,%s,%s)",
        (path, J(VERSIONS), J(result)),
    )
    record(conn, "evaluation", path=path, count=result["count"], gates=result["gates"])
    return result


def migrate(conn):
    conn.execute((ROOT / "migrations/001.sql").read_text())
    for name, sql in [
        ("policies", "INSERT INTO sla_policies VALUES (%s,%s) ON CONFLICT DO NOTHING"),
        ("passages", "INSERT INTO passages VALUES (%s,%s) ON CONFLICT DO NOTHING"),
    ]:
        for p in CONFIG[name]:
            conn.execute(sql, (p["id"], J(p)))
    for i, x in enumerate(cases()):
        conn.execute(
            "INSERT INTO golden_cases VALUES (%s,%s) ON CONFLICT DO NOTHING", (f"v1-{i + 1}", J(x))
        )


def evidence(conn, t):
    i = t["id"]
    conn.execute(
        "INSERT INTO classifications(ticket_id,intent,urgency,sentiment,details,taxonomy_version) VALUES(%s,%s,%s,%s,%s,%s)",
        (
            i,
            t["intent"],
            t["urgency"],
            t["sentiment"],
            J({k: t[k] for k in ["flags", "confidence", "signals"]}),
            VERSIONS["taxonomy"],
        ),
    )
    conn.execute(
        "INSERT INTO routing_decisions(ticket_id,queue,rule_ids,rule_set_version) VALUES(%s,%s,%s,%s)",
        (i, t["queue"], t["rules"], VERSIONS["rules"]),
    )
    conn.execute(
        "INSERT INTO sla_clocks(ticket_id,policy_id,trace) VALUES(%s,%s,%s)",
        (i, t["sla"]["policy"], J(t["sla"])),
    )
    conn.execute("INSERT INTO usage_events(ticket_id,details) VALUES(%s,%s)", (i, J(t["usage"])))
    if t["triggers"]:
        conn.execute(
            "INSERT INTO abstentions(ticket_id,triggers,gate_version) VALUES(%s,%s,%s)",
            (i, t["triggers"], VERSIONS["gate"]),
        )
    if draft := t["draft"]:
        conn.execute(
            "INSERT INTO drafts(ticket_id,passage_ids,citations,rendered_text,status) VALUES(%s,%s,%s,%s,%s)",
            (i, draft["ids"], draft["citations"], draft["text"], t["draft_status"]),
        )
    for event, keys in [
        ("classification", ["intent", "urgency", "sentiment", "triggers"]),
        ("routing", ["queue", "rules"]),
        ("draft", ["draft_status"]),
    ]:
        record(conn, event, ticket=i, **{k: t[k] for k in keys})
