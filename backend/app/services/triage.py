import time

from app.engine.abstention import gate
from app.engine.baseline import classify
from app.engine.clustering import find_parent
from app.engine.composer import compose
from app.engine.planner import predict
from app.engine.routing import route
from app.engine.sla import clock
from app.registry import URGENCY


def decide(
    d: dict,
    candidates: list[dict],
    path="baseline",
    changes: dict | None = None,
    original: dict | None = None,
) -> dict:
    start = time.perf_counter()
    usage = dict(path=path, cost_usd=0.0)
    base = classify(d)
    c = base if path == "baseline" else predict(d, base, usage)
    edits = changes or {}
    c = {**c, **{k: v for k, v in edits.items() if k in ("intent", "urgency")}}
    if changes:
        c["signals"] = c["signals"] + ["Human correction on file"]
    triggers = list(dict.fromkeys(gate(base) + gate(c)))
    if triggers and list(URGENCY).index(c["urgency"]) > list(URGENCY).index(base["urgency"]):
        c["urgency"] = base["urgency"]
    routing = route(c["intent"], c["urgency"], d["customer_tier"], triggers, edits.get("queue"))
    sla = clock(d["created_at"], routing["queue"], c["urgency"])
    sim, parent = (
        find_parent({**d, **c}, candidates)
        if original is None
        else (original["similarity"], original["parent"])
    )
    reply = compose(c, d, triggers, bool(parent))
    if reply["draft"] and "draft_status" in edits:
        reply["draft_status"] = edits["draft_status"]
    usage["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
    return dict(
        **d,
        **c,
        **routing,
        **reply,
        sla=sla,
        parent=parent,
        similarity=round(sim, 3),
        usage=usage,
        state="Human review"
        if triggers
        else "Draft ready"
        if reply["draft"] and reply["draft_status"] != "rejected"
        else "No draft",
    )
