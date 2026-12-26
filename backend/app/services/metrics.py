from collections import Counter

from app.registry import CONFIG
from seeds.demo_dataset import NOW

from .evaluation import rate


def metrics(conn, tickets):
    runs = {
        p: r
        for p, r in conn.execute(
            "SELECT DISTINCT ON(path) path,result FROM eval_runs ORDER BY path,id DESC"
        )
    }
    reviewed = [t for t in tickets if t["draft_status"] in ["accepted", "edited", "rejected"]]
    return dict(
        runs=runs,
        total=len(tickets),
        redactions=dict(sum((Counter(t["findings"]) for t in tickets), Counter())),
        injections=sum("injection" in t["triggers"] for t in tickets),
        abstention=rate(sum(bool(t["triggers"]) for t in tickets), len(tickets)),
        acceptance=rate(sum(t["draft_status"] == "accepted" for t in reviewed), len(reviewed)),
        overrides={
            f: rate(n, len(tickets))
            for f, n in conn.execute(
                "SELECT field,count(distinct ticket_id) FROM overrides GROUP BY field"
            )
        },
    )


def snapshot(conn):
    ts = [r[0] for r in conn.execute("SELECT snapshot FROM tickets ORDER BY id")]
    confirmed = {str(k): m for k, m in conn.execute("SELECT parent,members FROM confirmations")}
    history = [
        dict(date=str(d), **h)
        for d, h in conn.execute(
            "SELECT created_at,summary FROM import_history ORDER BY id DESC LIMIT 20"
        )
    ]
    return dict(
        synthetic=True,
        now=NOW.isoformat(),
        config=CONFIG,
        tickets=ts,
        metrics=metrics(conn, ts),
        confirmed=confirmed,
        history=history,
    )
