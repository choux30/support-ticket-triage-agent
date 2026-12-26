from datetime import datetime, timedelta

from app.registry import HOLIDAYS, POLICIES


def clock(created: str, queue: str, urgency: str) -> dict:
    t = datetime.fromisoformat(created)
    p = next(
        x
        for x in reversed(POLICIES)
        if x["queue"] == queue and x["urgency"] == urgency and x["effective_from"] <= created[:10]
    )

    def add(minutes: float):
        a = t
        trace = [f"{a.isoformat()} · start, {minutes} business minutes"]
        while minutes > 0:
            start = a.replace(hour=9, minute=0, second=0, microsecond=0)
            end = start + timedelta(hours=8)
            holiday = HOLIDAYS.get(str(a.date()))
            if holiday or a.weekday() > 4 or a >= end:
                trace.append(
                    f"{a.date()} · "
                    + (holiday or ("weekend" if a.weekday() > 4 else "after hours"))
                )
                a = start + timedelta(days=1)
            elif a < start:
                trace.append(f"{a.date()} · wait for opening")
                a = start
            else:
                used = min(minutes, (end - a).total_seconds() / 60)
                minutes -= used
                a += timedelta(minutes=used)
                trace.append(f"{a.isoformat()} · counted {used:g} min")
        return dict(target=a.isoformat(), trace=trace)

    return dict(
        policy=p["id"], window=p["first"], first=add(p["first"]), resolution=add(p["resolution"])
    )
