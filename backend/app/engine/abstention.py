from app.registry import TRIGGERS


def gate(c: dict) -> list[str]:
    flags = list(c["flags"])
    if c["intent"] == "Security concern":
        flags.append("security")
    if c["intent"] == "Data loss":
        flags.append("data_loss")
    if c["intent"] == "How-to" and c["urgency"] == "Critical":
        flags.append("conflict")
    if c["confidence"] < 0.7:
        flags.append("low_confidence")
    return [k for k in TRIGGERS if k in flags]
