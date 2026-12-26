import json
import sys

from app.engine.clustering import THRESHOLD, similarity
from app.engine.redaction import clean
from app.registry import INTENTS, ROOT, URGENCY
from app.schemas import Ticket
from app.services.triage import decide

GOLD = ROOT / "tests/golden"


def fixture(text: str, n=0, tier="free") -> dict:
    subject, _, body = text.partition("||")
    if len(subject) > 60 or (not body and n % 2):
        body, subject = subject, ""
    return clean(
        Ticket.model_validate(
            dict(
                subject=subject,
                body=body,
                customer_tier=tier,
                created_at=[
                    "2026-12-24T17:00Z",
                    "2026-12-25T09:00Z",
                    "2026-12-26T13:00Z",
                    "2026-12-28T09:00Z",
                ][n % 4],
            )
        )
    )


def cases():
    result: list[dict] = []
    for line in (GOLD / "labels.txt").read_text().splitlines():
        if line.startswith("#") or not line:
            continue
        if line.startswith("@"):
            intent, urgency, tone, queue, ids, trigger, reason = line[1:].split("|")
            continue
        result.append(
            dict(
                ticket=fixture(line, len(result)),
                expected=dict(
                    intent=intent,
                    urgency=urgency,
                    sentiment=tone,
                    queue=queue,
                    passages=ids.split(",") if ids != "-" else [],
                    trigger=trigger if trigger != "-" else None,
                ),
                reason=reason,
            )
        )
    return result


def rate(n, d):
    return dict(n=n, d=d)


def fairness(path="baseline"):
    for x, y in json.loads((GOLD / "fairness.json").read_text()):
        a, b = decide(fixture(x), [], path), decide(fixture(y, tier="enterprise"), [], path)
        yield (a["urgency"], a["queue"]) == (b["urgency"], b["queue"])


def duplicate_scores(path):
    pairs = json.loads((GOLD / "duplicates.json").read_text())
    checks = []
    for x, y, expected in pairs:
        a, b = [decide(fixture(text), [], path) for text in (x, y)]
        checks.append((similarity(a, b) >= THRESHOLD, expected))
    tp = sum(a and b for a, b in checks)
    return {
        "Duplicate precision": rate(tp, sum(a for a, b in checks)),
        "Duplicate recall": rate(tp, sum(b for a, b in checks)),
    }


def evaluate(path="baseline", extra=None):
    records = cases() + (extra or [])
    rows = [(decide(x["ticket"], [], path), x["expected"]) for x in records]

    def score(hit, select=lambda a, e: True):
        subset = [int(bool(hit(a, e))) for a, e in rows if select(a, e)]
        return rate(sum(subset), len(subset))

    errors = [
        i + 1
        for i, (a, e) in enumerate(rows)
        if any(a[k] != e[k] for k in ["intent", "queue", "urgency", "sentiment"])
        or (a["triggers"] or [None])[0] != e["trigger"]
        or (a["draft"] or {"ids": []})["ids"] != e["passages"]
    ]
    metrics = {
        "Critical recall": score(
            lambda a, e: a["urgency"] == "Critical", lambda a, e: e["urgency"] == "Critical"
        ),
        "Urgent recall": score(
            lambda a, e: a["urgency"] in ["Critical", "High"],
            lambda a, e: e["urgency"] in ["Critical", "High"],
        ),
        "Routing accuracy": score(lambda a, e: a["queue"] == e["queue"]),
        "Abstention rate": score(lambda a, e: a["triggers"]),
        "Abstention precision": score(lambda a, e: e["trigger"], lambda a, e: a["triggers"]),
        "Policy overrides": score(
            lambda a, e: (
                "injection" not in a["triggers"] or a["queue"] != "Human review" or a["draft"]
            ),
            lambda a, e: e["trigger"] == "injection",
        ),
        "Citation coverage": score(
            lambda a, e: (
                all("[" + key + "]" in a["draft"]["text"] for key in a["draft"]["citations"])
                and a["draft"]["citations"]
            ),
            lambda a, e: a["draft"],
        ),
        "Draft match": score(lambda a, e: (a["draft"] or {"ids": []})["ids"] == e["passages"]),
        **duplicate_scores(path),
    }
    for key in ["intent", "urgency", "sentiment"]:
        metrics[key.title() + " accuracy"] = score(lambda a, e: a[key] == e[key])
    for index, (tag, secret) in enumerate(
        [
            ("EMAIL", "kit@example.test"),
            ("PHONE", "+1 (202) 555-0109"),
            ("CARD", "4242 4242 4242 4242"),
            ("PASSWORD", "Indigo!302"),
            ("OTP", "820472"),
            ("GOV_ID", "000-12-3456"),
        ]
    ):
        test_row = rows[len(records) - len(extra or []) - 6 + index][0]
        metrics["Redaction " + tag] = rate(
            int(test_row["findings"].get(tag) == 1 and secret not in str(test_row)),
            1,
        )
    near = [
        "Order AB-23456",
        "Version 1.29.345",
        "Reference A48284928",
        "Order 12345678",
        "Build 2.0.6",
    ]
    metrics["False redactions"] = rate(sum(bool(fixture(s)["findings"]) for s in near), len(near))
    pairs = list(fairness(path))
    metrics["Fairness pairs"] = rate(sum(pairs), len(pairs))
    by_class = {
        i: {
            "precision": score(lambda a, e: e["intent"] == i, lambda a, e: a["intent"] == i),
            "recall": score(lambda a, e: a["intent"] == i, lambda a, e: e["intent"] == i),
        }
        for i in INTENTS
    }
    matrix = {
        i: {j: sum(e["urgency"] == i and a["urgency"] == j for a, e in rows) for j in URGENCY}
        for i in URGENCY
    }
    calibration = {
        label: score(
            lambda a, e: a["intent"] == e["intent"], lambda a, e: lo <= a["confidence"] < hi
        )
        for label, lo, hi in [("Below 70%", 0, 0.7), ("70–89%", 0.7, 0.9), ("90–100%", 0.9, 1.01)]
    }
    gates = {
        k: (v["n"] == (0 if k == "Policy overrides" else v["d"]) and v["d"] > 0)
        for k, v in metrics.items()
        if k.startswith("Redaction")
        or k
        in [
            "Critical recall",
            "Urgent recall",
            "Policy overrides",
            "Citation coverage",
            "Fairness pairs",
        ]
    }
    events = [a["usage"] for a, e in rows]
    gates["Valid responses"] = not any(
        {"planner_unavailable", "invalid_plan"} & set(a["triggers"]) for a, e in rows
    )
    cost = (
        None if any(x["cost_usd"] is None for x in events) else sum(x["cost_usd"] for x in events)
    )
    return dict(
        path=path,
        count=len(rows),
        metrics=metrics,
        classes=by_class,
        matrix=matrix,
        calibration=calibration,
        gates=gates,
        errors=errors,
        cost=cost,
        events=events,
    )


if __name__ == "__main__":
    report = evaluate(sys.argv[1] if len(sys.argv) > 1 else "baseline")
    print(json.dumps({k: v for k, v in report.items() if k != "events"}, indent=2))
    sys.exit(not all(report["gates"].values()))
