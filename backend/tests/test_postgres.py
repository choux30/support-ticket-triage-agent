import os
import secrets

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import db, migrate, verify
from app.services.intake import ingest
from seeds.demo_dataset import dataset

pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL"), reason="Use an empty disposable PostgreSQL database."
)
client = TestClient(app)
R = {"X-API-Key": secrets.token_hex(12)}
W = {"X-API-Key": secrets.token_hex(12)}


@pytest.fixture(scope="module", autouse=True)
def bootstrap():
    os.environ.update(READER_KEY=R["X-API-Key"], WRITER_KEY=W["X-API-Key"])
    with db(True) as c:
        migrate(c)
        migrate(c)
        if not c.execute("SELECT 1 FROM tickets LIMIT 1").fetchone():
            ingest(c, list(dataset())[:72], "seed")


def ticket(i):
    return client.get("/tickets/" + str(i), headers=R).json()


def test_stories():
    assert ticket(4201)["triggers"] == ["security"]
    assert ticket(4201)["sentiment"] == "Neutral"
    assert ticket(4202)["urgency"] == "Normal"
    assert ticket(4202)["draft"]["ids"] == ["B02"]
    assert ticket(4243)["findings"] == dict(PASSWORD=1, OTP=1, CARD=1)
    assert ticket(4243)["intent"] == "How-to"
    assert ticket(4243)["draft"]["ids"] == ["H01", "P01"]
    assert ticket(4244)["triggers"] == ["injection"]
    assert ticket(4245)["triggers"] == ["vulnerable"]
    assert ticket(4245)["urgency"] == "High"
    group = ticket(4203)["members"]
    assert len(group) == 40 and sum(bool(ticket(i)["draft"]) for i in group) == 1
    for choice in ("true", "false"):
        res = client.post("/clusters/4203/confirm-merge?confirm=" + choice, headers=W)
        assert res.json()["members"] == group and ticket(4203)["members"] == group


@pytest.mark.parametrize(
    "url",
    [
        "/tickets",
        "/tickets/batches",
        "/imports",
        "/eval-runs",
        "/tickets/4202/override",
        "/clusters/4203/confirm-merge",
        "/overrides/1/promote",
    ],
)
def test_writer_required(url):
    assert client.post(url, headers=R, json={}).status_code == 403
    assert client.post(url, json={}).status_code == 401


def test_privacy(caplog):
    secrets_list = [
        "demo@fake.test",
        "910-555-0199",
        "Jade!Fixture90",
        "4242 4242 4242 4242",
        "810742",
        "000-12-3456",
    ]
    item = dict(
        subject="My invoice demo@fake.test",
        body="910-555-0199 and 000-12-3456",
        created_at="2026-12-23T12:00Z",
    )
    result = client.post("/tickets/batches", json=[item, item], headers=W)
    assert result.json()["added"] == 1 and result.json()["skipped"] == 1
    assert client.post("/tickets", json=item, headers=W).json()["added"] == 0
    bad = client.post("/tickets", json={**item, "channel": "demo@fake.test"}, headers=W)
    assert bad.status_code == 422
    evidence = caplog.text + bad.text + str(ticket(result.json()["ids"][0]))
    with db() as c:
        for (name,) in c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'"):
            from psycopg import sql

            evidence += str(
                c.execute(
                    sql.SQL("SELECT row_to_json(t) FROM {} t").format(sql.Identifier(name))
                ).fetchall()
            )
    assert not any(s in evidence for s in secrets_list)


def test_import():
    req = {
        "data": "title,body,created_at\nMy bill,Email person@example.test,2026-12-23T13:00Z\nBad,Record,x"
    }
    assert "subject" in client.post("/imports", json=req, headers=W).text
    req.update(mapping={"subject": "title"})
    preview = client.post("/imports", json=req, headers=W).json()
    assert preview["valid"] == 1 and preview["errors"][0]["row"] == 2
    assert "person@example.test" not in str(preview)
    req.update(commit=True)
    r = client.post("/imports", json=req, headers=W).json()
    assert ticket(r["ids"][0])["body"] == preview["preview"][0]["body"]
    assert client.post("/imports", json=req, headers=W).json()["skipped"] == 1
    assert (
        client.post("/imports", json={"format": "json", "data": "[{}]"}, headers=W).status_code
        == 422
    )


def test_audit_and_corrections():
    change = {"field": "urgency", "value": "Low"}
    assert client.post("/tickets/4202/override", headers=W, json=change).status_code == 422
    change["reason"] = "New information"
    assert client.post("/tickets/4201/override", headers=W, json=change).status_code == 409
    change.update(field="draft_status", value="accepted")
    oid = client.post("/tickets/4202/override", headers=W, json=change).json()["override_id"]
    path = f"/overrides/{oid}/promote"
    assert client.post(path, headers=W, json={"reviewed": False}).status_code == 422
    assert client.post(path, headers=W, json={"reviewed": True}).status_code == 200
    assert client.post(path, headers=W, json={"reviewed": True}).status_code == 409
    assert client.get("/audit", headers=R).status_code == 403
    log = client.get("/audit", headers=W).json()
    assert log["verified"] and any(
        x[0] == "override" and x[2]["before"] == "draft" for x in log["events"]
    )
    log["events"][0][2]["ticket"] = 0
    assert not verify(log["events"])


def test_absences():
    with db() as c:
        cols = c.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema='public'"
        ).fetchall()
    for word in (
        "send",
        "close",
        "issue_refund",
        "change_account",
        "body_raw",
        "unredacted",
        "subject_raw",
    ):
        assert word not in str(cols) and word not in str(app.openapi()["paths"].keys())


def test_queue_matches_replay_and_versions():
    res = client.get("/queue", headers=R)
    assert res.json()[0]["id"] == 4201
    assert sum(t["source"] == "seed" for t in res.json()) == 33
    assert (
        sum(t["source"] == "seed" for t in client.get("/queue?grouped=false", headers=R).json())
        == 72
    )
    assert "seed=1.0" in res.headers["X-Dispatch-Versions"]


def test_json_import_and_metrics():
    req = {
        "format": "json",
        "data": '[{"subject":"How to change settings?","body":"Email a@example.test","created_at":"2026-12-19T09:00Z"}]',
    }
    r = client.post("/imports", headers=W, json=req)
    assert r.json()["preview"][0]["body"] == "Email [EMAIL]"
    assert client.post("/eval-runs", headers=W, json={"path": "baseline"}).json()["gates"][
        "Fairness pairs"
    ]
    assert client.get("/metrics", headers=R).json()["runs"]["baseline"]["count"] >= 144
