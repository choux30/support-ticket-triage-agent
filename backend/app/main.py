import os
from pathlib import Path

from fastapi import Body, Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from seeds.demo_dataset import NOW

from .deps import reader, writer
from .models import db, record, run, verify
from .registry import CONFIG, URGENCY, VERSIONS
from .schemas import Change, ImportRequest, Review, Run, Ticket
from .services.imports import process
from .services.intake import ingest
from .services.metrics import metrics, snapshot
from .services.overrides import override, promote

app = FastAPI(title="Dispatch • synthetic support triage", version="1.0")
read = [Depends(reader)]
write = [Depends(writer)]


@app.middleware("http")
async def version(request, call_next):
    response = await call_next(request)
    response.headers["X-Dispatch-Versions"] = ",".join(f"{k}={v}" for k, v in VERSIONS.items())
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def validation(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Select a valid field, value and reason code."
            if request.url.path.endswith("/override")
            else "Invalid input. Check required fields, allowed values and timestamps with a timezone."
        },
    )


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(os.environ.get("CONSOLE_PATH", "../frontend/dist/index.html")))


@app.get("/session")
def session():
    if not os.getenv("READER_KEY") or os.getenv("READER_KEY") == os.getenv("WRITER_KEY"):
        raise HTTPException(503, "Set two distinct keys.")
    return dict(reader=os.environ["READER_KEY"], synthetic=True)


@app.get("/snapshot")
def dashboard(role=Depends(reader)) -> dict:
    with db() as c:
        return dict(**snapshot(c), writer=role == "WRITER")


@app.post("/tickets", dependencies=write)
def create(ticket: Ticket) -> dict:
    with db(True) as c:
        return ingest(c, [ticket])


@app.post("/tickets/batches", dependencies=write)
def batch(tickets: list[Ticket] = Body(min_length=1, max_length=2000)) -> dict:
    with db(True) as c:
        return ingest(c, tickets)


@app.post("/imports", dependencies=write)
def imports(req: ImportRequest) -> dict:
    with db(req.commit) as c:
        return process(c, req)


@app.get("/queue", dependencies=read)
def queue(
    queue: str | None = None,
    urgency: str | None = None,
    intent: str | None = None,
    state: str | None = None,
    offset: int = 0,
    limit: int = 100,
    history: bool = False,
    grouped: bool = True,
) -> list[dict]:
    filters = dict(queue=queue, urgency=urgency, intent=intent, state=state)
    with db() as c:
        ts = [r[0] for r in c.execute("SELECT snapshot FROM tickets")]
    matched = [
        t
        for t in ts
        if (history or t["source"] != "seed" or t["created_at"][:10] == NOW.date().isoformat())
        and (not grouped or not t["parent"])
        and all(v is None or t[k] == v for k, v in filters.items())
    ]
    return sorted(
        matched,
        key=lambda t: (t["sla"]["first"]["target"], list(URGENCY).index(t["urgency"]), t["id"]),
    )[max(0, offset) : max(0, offset) + max(0, min(2000, limit))]


@app.get("/tickets/{i}", dependencies=read)
def ticket(i: int) -> dict:
    with db() as c:
        row = c.execute("SELECT snapshot FROM tickets WHERE id=%s", (i,)).fetchone()
        if not row:
            raise HTTPException(404, "Unknown ticket.")
        t = row[0]
        group = c.execute(
            "SELECT members FROM clusters WHERE parent_id=%s", (t["parent"] or i,)
        ).fetchone()
        return dict(**t, members=group[0] if group else [], versions=VERSIONS)


@app.post("/tickets/{i}/override", dependencies=write)
def correct(i: int, change: Change) -> dict:
    with db(True) as c:
        return override(c, i, change)


@app.post("/overrides/{oid}/promote", dependencies=write)
def review(oid: int, req: Review) -> dict:
    with db(True) as c:
        return promote(c, oid)


@app.get("/clusters", dependencies=read)
def groups() -> list[dict]:
    with db() as c:
        return [
            dict(parent=i, count=n, members=members, surge=n >= 10, confirmed=members == done)
            for i, n, members, done in c.execute(
                "SELECT parent_id,member_count,c.members,f.members FROM clusters c LEFT JOIN confirmations f ON parent_id=f.parent"
            )
        ]


@app.post("/clusters/{i}/confirm-merge", dependencies=write)
def link(i: int, confirm: bool = True) -> dict:
    with db(True) as c:
        row = c.execute("SELECT members FROM clusters WHERE parent_id=%s", (i,)).fetchone()
        if not row:
            raise HTTPException(404, "No such cluster.")
        if confirm:
            c.execute(
                "INSERT INTO confirmations VALUES(%s,%s) ON CONFLICT(parent) DO UPDATE SET members=EXCLUDED.members",
                (i, row[0]),
            )
        else:
            c.execute("DELETE FROM confirmations WHERE parent=%s", (i,))
        record(c, "cluster_confirmation", parent=i, members=row[0], confirmed=confirm)
        return dict(members=row[0], confirmed=confirm)


@app.get("/metrics", dependencies=read)
def results() -> dict:
    with db() as c:
        return metrics(c, [r[0] for r in c.execute("SELECT snapshot FROM tickets")])


@app.get("/registries", dependencies=read)
def registry() -> dict:
    return CONFIG


@app.get("/registries/versions", dependencies=read)
def versions() -> dict:
    return VERSIONS


@app.post("/eval-runs", dependencies=write)
def evaluate(req: Run) -> dict:
    if req.path == "planner" and not all(
        os.getenv(k) for k in ("PLANNER_URL", "PLANNER_KEY", "PLANNER_MODEL")
    ):
        raise HTTPException(409, "Configure a planner first.")
    with db(True) as c:
        return run(c, req.path)


@app.get("/audit", dependencies=write)
def audit() -> dict:
    with db() as c:
        rows = c.execute(
            "SELECT event_type,actor,payload,previous_hash,entry_hash FROM audit_log ORDER BY id"
        ).fetchall()
        return dict(verified=verify(rows), events=rows)
