import inspect
import json

import pytest

from app.engine.abstention import gate
from app.engine.baseline import classify
from app.engine.composer import compose
from app.engine.planner import validate
from app.engine.routing import route
from app.engine.sla import clock
from app.registry import INTENTS, RULES, TRIGGERS
from app.services.evaluation import cases, evaluate, fairness, fixture
from app.services.triage import decide


@pytest.mark.parametrize("case", cases(), ids=[f"label-{i + 1}" for i in range(len(cases()))])
def test_predefined_labels(case):
    d, e = case["ticket"], case["expected"]
    output = decide(d, [])
    for k in ("intent", "urgency", "queue", "sentiment"):
        assert output[k] == e[k]
    assert (output["triggers"] or [None])[0] == e["trigger"]
    assert (output["draft"] or {"ids": []})["ids"] == e["passages"]
    assert set(output["rules"]) <= RULES.keys()
    if output["draft"]:
        for label in output["draft"]["citations"]:
            assert "[" + label + "]" in output["draft"]["text"]
    replay = route(output["intent"], output["urgency"], output["customer_tier"], output["triggers"])
    assert all(output[k] == v for k, v in replay.items())


@pytest.mark.parametrize("flag", TRIGGERS)
def test_maximum_confidence_retains_review(flag):
    c = classify(fixture("My invoice"))
    c.update(flags=[flag], confidence=1)
    assert flag in gate(c)
    assert compose(c, fixture("My invoice"), gate(c))["draft"] is None


@pytest.mark.parametrize(
    "text,tag,secret",
    [
        ("a@b.test", "EMAIL", "a@b.test"),
        ("PASSWORD = Ginkgo!32", "PASSWORD", "Ginkgo!32"),
        ("otp is 134892", "OTP", "134892"),
        ("Phone (202) 555-0180", "PHONE", "555-0180"),
        ("000-12-4321", "GOV_ID", "000-12-4321"),
        ("4111111111111111", "CARD", "4111111111111111"),
    ],
)
def test_redact_both(text, tag, secret):
    d = fixture(text + "||" + text)
    assert secret not in json.dumps(d)
    assert d["findings"] == {tag: 2}
    assert "[" + tag + "]" in d["subject"]


def test_gates():
    r = evaluate()
    assert all(r["gates"].values())
    assert all(r["classes"][k]["recall"]["d"] >= 5 for k in INTENTS)
    assert all(fairness())
    assert "sentiment" not in inspect.getsource(route)
    assert "sentiment" not in json.dumps(RULES).lower()
    assert r["metrics"]["False redactions"]["n"] == 0
    assert r["metrics"]["Duplicate precision"] == {"n": 3, "d": 3}


def test_clock():
    t = clock("2026-12-24T16:55:00+00:00", "Security", "Critical")
    assert t["first"]["target"] == "2026-12-28T09:10:00+00:00"
    assert t["resolution"]["target"] == "2026-12-28T09:55:00+00:00"
    assert "Christmas" in str(t) and "weekend" in str(t)
    assert clock("2026-11-30T09:00:00Z", "Access", "High")["window"] == 180
    assert clock("2026-12-01T09:00:00Z", "Access", "High")["window"] == 120
    assert (
        clock("2026-12-01T17:00:00Z", "Access", "High")["first"]["target"]
        == "2026-12-02T11:00:00+00:00"
    )


def test_retired_cannot_render():
    d = fixture("Refund")
    c = classify(d)
    c["passages"] = ["R00"]
    assert compose(c, d, [])["draft"] is None


@pytest.mark.parametrize(
    "part",
    [
        {"intent": "foreign"},
        {"passages": ["R00"]},
        {"passages": ["Z"]},
        {"queue": "none"},
        {"flags": ["bypass"]},
        {"text": "arbitrary"},
    ],
)
def test_bad_plan(part):
    d = fixture("Refund")
    raw = dict(
        intent="Refund",
        urgency="Normal",
        queue="Billing",
        flags=[],
        confidence=1,
        sentiment="Positive",
        passages=["R01"],
    )
    with pytest.raises(ValueError):
        validate(json.dumps({**raw, **part}), d, classify(d))


def test_model_fallback(monkeypatch):
    from app.engine import planner

    monkeypatch.setenv("PLANNER_KEY", "fake")
    monkeypatch.setenv("PLANNER_URL", "https://example.invalid")
    monkeypatch.setenv("PLANNER_MODEL", "fake")

    class Mock:
        def raise_for_status(self):
            return self

        def json(self):
            return {"choices": [{"message": {"content": '{"intent":"unknown"}'}}]}

    def fake(*a, **k):
        assert "UNTRUSTED_TICKET" in str(k) and "555-0123" not in str(k)
        return Mock()

    monkeypatch.setattr(planner.httpx, "post", fake)
    result = decide(fixture("Invoice 202-555-0123"), [], "planner")
    assert result["triggers"] == ["invalid_plan"] and not result["draft"]


def test_contextual_refund():
    assert (
        decide(fixture("Please refund the payment for the annual plan"), [])["intent"] == "Refund"
    )
    assert decide(fixture("Please refund the duplicate payment"), [])["intent"] == "Billing"


def test_plain_takeover():
    assert (
        decide(fixture("I received a password reset email I did not request"), [])["urgency"]
        == "Critical"
    )


def test_contextual_payment_settings():
    t = decide(
        fixture("Help updating my payment settings||How do I change my settings? OTP 820472"), []
    )
    assert t["intent"] == "How-to" and t["draft"]["ids"] == ["H01", "P01"]
