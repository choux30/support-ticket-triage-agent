from app.registry import PASSAGES


def eligible(c: dict, d: dict) -> list[str]:
    return [
        p["id"]
        for p in PASSAGES
        if p["status"] == "approved"
        and p["intent"] == c["intent"]
        and (p["intent"] != "Billing" or (p["id"] == "B02") == c["duplicate_charge"])
    ] + (["P01"] if d["findings"] else [])


def compose(c: dict, d: dict, triggers: list[str], child=False) -> dict:
    ids = c.get("passages", eligible(c, d))
    used = [
        p
        for p in PASSAGES
        if p["id"] in ids and p["status"] == "approved" and p["intent"] in [c["intent"], "*"]
    ]
    reason = (
        "A specialist must review this request."
        if triggers
        else "Use the parent incident for a single review."
        if child
        else "No approved passage covers this request."
        if not any(p["intent"] == c["intent"] for p in used)
        else ""
    )
    if reason:
        return dict(draft=None, no_draft=reason, draft_status=None)
    body = (
        "Hello,\n\n"
        + "\n\n".join(p["body"] + " [" + p["citation"] + "]" for p in used)
        + "\n\nBest,\nWorkspace Support"
    )
    return dict(
        draft=dict(text=body, ids=[p["id"] for p in used], citations=[p["citation"] for p in used]),
        no_draft="",
        draft_status="draft",
    )
