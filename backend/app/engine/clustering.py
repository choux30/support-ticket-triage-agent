import re
from datetime import datetime

THRESHOLD = 0.76
WINDOW = 120
SURGE = 10


def similarity(a: dict, b: dict) -> float:
    if (
        a["intent"] != b["intent"]
        or abs(
            (
                datetime.fromisoformat(a["created_at"]) - datetime.fromisoformat(b["created_at"])
            ).total_seconds()
        )
        > WINDOW * 60
    ):
        return 0

    def tokens(t):
        return set(re.findall(r"[a-z0-9]+", (t["subject"] + " " + t["body"]).lower())) - {
            "please",
            "help",
            "the",
            "a",
            "is",
            "our",
            "my",
            "for",
            "and",
            "now",
            "today",
            "still",
            "again",
        }

    x, y = tokens(a), tokens(b)
    if len(x) < 4 or {w for w in x if any(c.isdigit() for c in w)} != {
        w for w in y if any(c.isdigit() for c in w)
    }:
        return 0
    return len(x & y) / len(x | y)


def find_parent(t: dict, candidates: list[dict]):
    best = max(
        ((similarity(t, p), p["id"]) for p in candidates if not p.get("parent")), default=(0, None)
    )
    return best if best[0] >= THRESHOLD else (0, None)
