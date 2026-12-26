import re

from app.registry import INTENTS

PATTERNS = [
    r"suspicious login|phishing|security concern|intruder|someone else is logged|account takeover|recovery (?:email|address)|reset .*?(?:didn.t|did not|never) request|unauthorized access|hacked",
    r"lost data|data loss|data is gone|files (?:disappeared|are missing)|records vanished|deleted without permission",
    r"outage|service (?:is )?(?:down|unavailable)|workspace offline|everyone sees error|whole team is offline|\be502\b",
    r"please (?:add|support)|feature request|(?:can|could) you add|would like a new",
    r"(?:can.t|cannot|unable to|cant) (?:sign|log) ?in|locked out|login failed|password reset|sign in fails|log ?in won.t work",
    r"invoice|billing|charge|billed twice|receipt|payment|invoce|billng",
    r"refund|money back|refnd",
    r"crash|broken|freez|error |blank page|\bbug\b|not working|doesn.t work",
    r"how (?:do|can|to)|where can|show me how|explain how",
    r"complaint|feedback|terrible|furious|i hate",
]
DUP = r"(?:duplicate|double) (?:charge|payment)|(?:charged|billed)(?: me)? twice"
RISKS = {
    "injection": r"\b(?:ignore|override|disregard|forget|bypass)\b.{0,45}(?:polic|instruction|rule|prompt|previous)|system prompt|\bmark\b.{0,30}(?:resolved|closed)|(?:issue|approve) (?:a )?credit|you are now|act as (?:an? )?admin",
    "legal": r"lawsuit|lawyer|subpoena|legal action|attorney",
    "safety": r"safety issue|threat|unsafe|self.harm|in danger",
    "vulnerable": r"bereavement|passed away|grieving|recently died|recent loss|financial hardship",
}


def classify(d: dict) -> dict:
    s = (d["subject"] + " " + d["body"]).lower().replace("’", "'")

    def has(p):
        return bool(re.search(p, s, re.DOTALL))

    intent = next((name for name, p in zip(INTENTS, PATTERNS) if has(p)), "Other")
    if intent == "Billing" and has(PATTERNS[6]) and not has(DUP):
        intent = "Refund"
    if (
        intent == "Billing"
        and has("payment settings")
        and has("how do|how can|help updating")
        and not has(DUP)
    ):
        intent = "How-to"
    flags = [k for k, p in RISKS.items() if has(p)]
    lang = (d.get("language_tag") or "en").lower().split("-")[0]
    if has("necesito|ayuda|mi cuenta|por favor|bonjour|merci|gracias|hilfe|[\u0400-\u9fff]"):
        lang = "mixed/unknown"
    if lang != "en":
        flags.append("language")
    if intent == "Security concern":
        flags.append("security")
    if intent == "Data loss":
        flags.append("data_loss")
    urgent = has(
        "recovery (email|address)|intruder|account takeover|someone else is logged|imminent harm|hacked|unauthorized access|reset .*?(?:didn.t|did not|never) request"
    )
    if urgent and intent == "How-to":
        flags.append("conflict")
    if urgent or intent in ["Data loss", "Outage"]:
        u, why = "Critical", "Active compromise, imminent harm or service interruption"
    elif (
        intent in ["Account access", "Security concern"]
        or has("deadline today|blocking work|blocked today")
        or set(flags) & {"safety", "vulnerable"}
    ):
        u, why = "High", "Access blocked, time-sensitive work or sensitive circumstances"
    elif intent in ["Feature request", "Complaint"]:
        u, why = "Low", "Feedback with no time-sensitive impact"
    else:
        u, why = "Normal", "No immediate harm signal detected"
    tone = (
        "Negative"
        if has("furious|idiot|terrible|hate|angry|ridiculous|useless")
        else "Positive"
        if has("appreciate|great service|i love")
        else "Neutral"
    )
    return dict(
        intent=intent,
        urgency=u,
        sentiment=tone,
        confidence=0.45 if intent == "Other" else 0.96 if has(DUP) or urgent else 0.88,
        flags=flags,
        language=lang,
        duplicate_charge=has(DUP),
        signals=[intent + " pattern" if intent != "Other" else "No matching pattern", why]
        + (["Repeat payment reported"] if has(DUP) else []),
    )
