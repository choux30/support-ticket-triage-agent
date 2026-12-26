from app.registry import QUEUES, TEAMS


def route(
    intent: str, urgency: str, tier: str, triggers: list[str], manual: str | None = None
) -> dict:
    codes = []
    queue = TEAMS[intent]
    if triggers:
        codes.append("G01")
        queue = "Human review"
        if triggers[0] in ("security", "data_loss"):
            codes.append("G02")
            queue = "Security" if triggers[0] == "security" else "Technical"
    else:
        codes.append(f"R{list(TEAMS).index(intent) + 1:02}")
        if manual in QUEUES:
            queue = str(manual)
            codes.append("H01")
    if urgency == "Critical":
        codes.append("E01")
    if tier == "enterprise" and urgency in ["Critical", "High"]:
        codes.append("E02")
    return dict(queue=queue, rules=codes + ["S01"], triggers=triggers)
