from datetime import datetime, timedelta

from app.engine.redaction import clean
from app.models import J, digest, evidence, record

from .triage import decide


def ingest(conn, items, source="api"):
    ids = []
    skipped = 0
    for item in items:
        d = clean(item)
        key = digest(item.model_dump(mode="json") if not d["external_ref"] else d["external_ref"])
        if conn.execute("SELECT 1 FROM tickets WHERE idempotency_key=%s", (key,)).fetchone():
            skipped += 1
            continue
        date = datetime.fromisoformat(d["created_at"])
        candidates = [
            r[0]
            for r in conn.execute(
                "SELECT snapshot FROM tickets WHERE created_at_source BETWEEN %s AND %s AND parent IS NULL ORDER BY id",
                (date - timedelta(hours=2), date + timedelta(hours=2)),
            )
        ]
        t = decide(d, candidates)
        i = conn.execute("SELECT nextval(pg_get_serial_sequence('tickets','id'))").fetchone()[0]
        t.update(id=i, source=source)
        conn.execute(
            "INSERT INTO tickets(id,idempotency_key,source,subject_redacted,body_redacted,created_at_source,parent,snapshot) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
            (i, key, source, t["subject"], t["body"], date, t["parent"], J(t)),
        )
        conn.execute("INSERT INTO redaction_reports VALUES(%s,%s,%s)", (i, "1.0", J(d["findings"])))
        record(conn, "intake", ticket=i, source=source)
        record(conn, "redaction", ticket=i, counts=d["findings"])
        evidence(conn, t)
        ids.append(i)
    return dict(added=len(ids), skipped=skipped, ids=ids)
