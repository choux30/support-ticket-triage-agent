import re
from hashlib import sha256

from app.schemas import Ticket

PATTERNS = {
    "PASSWORD": r"""(?i)\b(?:password|passwd|pwd)\s*(?:is\b|[:=])\s*(?:"[^"]+"|'[^']+'|[^\s,;]+)""",
    "OTP": r"(?i)\b(?:one[- ]time (?:code|passcode)|otp|verification code|2fa code|pin)\s*(?:is|[:=])?\s*\d(?:[ -]?\d){3,7}\b",
    "EMAIL": r"(?i)[\w.+%-]+@[\w.-]+\.[a-z]{2,}",
    "GOV_ID": r"(?i)\b(?:(?:ssn|social security(?: number)?|government id|tax id)\s*(?:is|[:=#])?\s*\d{9}|\d{3}[- ]\d{2}[- ]\d{4})\b",
    "CARD": r"(?<!\w)(?:\d[ -]?){12,18}\d(?!\w)",
    "PHONE": r"(?<!\w)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b|\+\d(?:[ -]?\d){9,14}\b",
}


def clean(ticket: Ticket) -> dict:
    d = ticket.model_dump(mode="json")
    counts: dict[str, int] = {}
    for key in ["subject", "body"]:
        for tag, pattern in PATTERNS.items():
            d[key], n = re.subn(pattern, f"[{tag}]", d[key])
            if n:
                counts[tag] = counts.get(tag, 0) + n
    if d["external_ref"]:
        d["external_ref"] = sha256(d["external_ref"].encode()).hexdigest()
    return dict(**d, findings=counts)
