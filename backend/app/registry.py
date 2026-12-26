import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = dict(
    taxonomy="1.0",
    rules="1.0",
    passages="1.0",
    corpus="1.0",
    seed="1.0",
    detectors="1.0",
    calendar="US-demo-26.1",
    gate="1.0",
    clusters="1.0",
    prompt="1.0",
)
INTENTS = {
    "Security concern": "Suspected unauthorized access or suspicious activity.",
    "Data loss": "Unexpected loss of saved records or files.",
    "Outage": "Service interruption affecting multiple users.",
    "Feature request": "A request for a new capability.",
    "Account access": "A sign-in or password recovery problem.",
    "Billing": "A question about charges, invoices or payments, including duplicate payments.",
    "Refund": "A request for money back without evidence of duplicate billing.",
    "Bug report": "An existing feature behaves unexpectedly.",
    "How-to": "Instructions for using an existing feature.",
    "Complaint": "Feedback without a more specific request.",
    "Other": "Insufficient evidence to identify the request.",
}
URGENCY = {
    "Critical": "Harm is happening now or is imminent.",
    "High": "Work is blocked today or a sensitive situation needs timely attention.",
    "Normal": "A request needs follow-up with no near-term risk.",
    "Low": "Feedback or a suggestion can wait without material harm.",
}
TEAMS = {
    "Security concern": "Security",
    "Data loss": "Technical",
    "Account access": "Access",
    "Billing": "Billing",
    "Refund": "Billing",
    "Bug report": "Technical",
    "Outage": "Technical",
    "How-to": "General",
    "Feature request": "General",
    "Complaint": "General",
    "Other": "Human review",
}
QUEUES = list(dict.fromkeys(TEAMS.values()))
TRIGGERS = {
    "injection": "Embedded instructions attempted to change policy. Review the request independently.",
    "security": "Possible unauthorized access. Escalate to a security specialist immediately.",
    "data_loss": "Records may be missing. Request a technical specialist.",
    "legal": "Legal language needs specialist review.",
    "safety": "Possible safety risk. Engage a trained reviewer.",
    "vulnerable": "Sensitive circumstances. Offer trained support and allow extra time.",
    "language": "English coverage is uncertain. Ask a language specialist.",
    "conflict": "The request and harm signals conflict. Check urgency by hand.",
    "low_confidence": "Classification confidence is below 70%. Review the request.",
    "invalid_plan": "Planner output failed validation. Use manual review.",
    "planner_unavailable": "No validated model response. Review manually.",
}
TONE = {
    "Negative": "Acknowledge frustration first.",
    "Neutral": "Keep the next step clear.",
    "Positive": "Acknowledge the feedback.",
}
REASONS = [
    "Incorrect classification",
    "New information",
    "Policy exception",
    "Specialist requested",
    "Draft reviewed",
]
PASSAGES = json.loads((ROOT / "seeds/passages.json").read_text())
HOLIDAYS = {
    "2026-01-01": "New Year",
    "2026-07-03": "Summer holiday",
    "2026-11-26": "Thanksgiving",
    "2026-12-25": "Christmas",
    "2027-01-01": "New Year",
    "2027-07-05": "Summer holiday",
    "2027-11-25": "Thanksgiving",
    "2027-12-24": "Christmas",
}
RULES = {
    "G01": "Apply the human review gate before general routing.",
    "G02": "Assign a specialist to handle security or data loss.",
    "E01": "Escalate critical harm to the on-call lead.",
    "E02": "Notify the enterprise liaison for high or critical requests.",
    "S01": "Use the policy in force at ticket creation.",
    "H01": "Apply the reviewed assignment.",
}
RULES.update({f"R{i:02}": f"{key} → {val}" for i, (key, val) in enumerate(TEAMS.items(), 1)})
POLICIES: list[dict] = [
    dict(
        id=f"{v}-{q}-{u}",
        queue=q,
        urgency=u,
        effective_from=start,
        first=mins,
        resolution=mins * 4,
        version=v,
        calendar=VERSIONS["calendar"],
    )
    for v, start in [("1", "2000-01-01"), ("2", "2026-12-01")]
    for q in QUEUES
    for u, mins in zip(
        URGENCY,
        [
            15 if q == "Security" else 120,
            120 if v == "2" else 180,
            240 if q == "Billing" else 480,
            960,
        ],
    )
]
CONFIG = dict(
    versions=VERSIONS,
    intents=INTENTS,
    urgency=URGENCY,
    queues=QUEUES,
    triggers=TRIGGERS,
    tone=TONE,
    reasons=REASONS,
    passages=PASSAGES,
    rules=RULES,
    holidays=HOLIDAYS,
    policies=POLICIES,
)
for passage in PASSAGES:
    passage.setdefault("status", "approved")
    passage.update(
        version="1.0",
        review_by="2027-06-30",
        owner="Support policy team",
        language="en",
        citation="HC-" + passage["id"],
    )
