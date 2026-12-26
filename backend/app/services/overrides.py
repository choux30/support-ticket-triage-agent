from fastapi import HTTPException

from app.models import J, evidence, record
from app.schemas import Ticket

from .triage import decide


def override(conn, i, change):
    row = conn.execute("SELECT snapshot,edits FROM tickets WHERE id=%s", (i,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown ticket.")
    t, edits = row
    field, value = change.field, change.value
    if field == "draft_status" and not t["draft"]:
        raise HTTPException(409, "No draft to review.")
    if field == "intent":
        if t["parent"] or conn.execute("SELECT 1 FROM tickets WHERE parent=%s", (i,)).fetchone():
            raise HTTPException(409, "Review linked incidents together before changing intent.")
        edits.pop("draft_status", None)
        edits.pop("queue", None)
    edits[field] = value
    d = {k: t[k] for k in [*Ticket.model_fields, "findings"]}
    new = decide(d, [], changes=edits, original=t)
    if new[field] != value or t[field] == value:
        raise HTTPException(
            409, "Change must be different and respect mandatory review and urgency rules."
        )
    new.update(id=i, source=t["source"], corrected=True)
    sample = dict(
        ticket=d,
        expected=dict(
            intent=new["intent"],
            urgency=new["urgency"],
            queue=new["queue"],
            sentiment=new["sentiment"],
            trigger=(new["triggers"] or [None])[0],
            passages=new["draft"]["ids"]
            if new["draft"] and new["draft_status"] != "rejected"
            else [],
        ),
        reason=change.reason,
    )
    oid = conn.execute(
        "INSERT INTO overrides(ticket_id,field,before_value,after_value,reason_code,sample) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
        (i, field, t[field], value, change.reason, J(sample)),
    ).fetchone()[0]
    conn.execute("UPDATE tickets SET snapshot=%s,edits=%s WHERE id=%s", (J(new), J(edits), i))
    record(
        conn,
        "override",
        ticket=i,
        override=oid,
        field=field,
        before=t[field],
        after=value,
        reason=change.reason,
    )
    evidence(conn, new)
    return dict(ticket=new, override_id=oid)


def promote(conn, oid):
    row = conn.execute(
        "UPDATE overrides SET promoted_to_corpus=true WHERE id=%s AND NOT promoted_to_corpus RETURNING sample",
        (oid,),
    ).fetchone()
    if not row:
        raise HTTPException(409, "Unknown or already promoted override.")
    conn.execute("INSERT INTO golden_cases VALUES(%s,%s)", (f"review-{oid}", J(row[0])))
    record(conn, "promotion", override=oid)
    return {"promoted": True}
