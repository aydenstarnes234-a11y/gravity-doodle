"""Extraction pipeline against fixed model outputs (no network)."""
import json
from datetime import date
from pathlib import Path

import pytest

from secondbrain.ai import AIError
from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.db import DB
from secondbrain.extract import EXTRACT_SCHEMA, process_message

FIXTURES = sorted((Path(__file__).parent / "fixtures" / "extraction").glob("*.json"))


@pytest.fixture
def db():
    return DB(":memory:")


@pytest.mark.parametrize("path", FIXTURES, ids=[p.stem for p in FIXTURES])
def test_extraction_fixture(db, path):
    fx = json.loads(path.read_text())
    for category, data in fx["stored"]:
        db.add_fact(category, data, origin="seed")
    provider = FixtureProvider({"extract": fx["response"]})

    out = process_message(db, provider, fx["message"], today=date.fromisoformat(fx["today"]))
    exp = fx["expect"]

    # the raw message is always kept
    assert db.messages()[0]["text"] == fx["message"]
    # the payload contains the message and today's date
    sent = provider.calls[0]["user"]
    assert fx["message"] in sent and fx["today"] in sent

    counts = {}
    for f in db.facts():
        counts[f["category"]] = counts.get(f["category"], 0) + 1
    assert counts == exp["facts"]
    stored = [(f["category"], f["data"]) for f in db.facts()]
    for category, data in exp.get("contains", []):
        assert (category, data) in stored, f"missing {category} {data}"
    for category, data in exp.get("absent", []):
        assert (category, data) not in stored
    if "follow_up" in exp:
        assert out["follow_up"] == exp["follow_up"]
    if "follow_up_contains" in exp:
        assert exp["follow_up_contains"] in (out["follow_up"] or "").lower()
    for key in ("removed", "rejected", "unchanged"):
        if key in exp:
            assert len(out[key]) == exp[key], (key, out[key])
    # every AI-added fact is traceable to the message that produced it
    for f in db.facts():
        if f["origin"] == "ai":
            assert f["source_message_id"] == out["message_id"]


def test_payload_includes_stored_facts_but_not_message_history(db):
    db.add_fact("food", {"item": "eggs", "sentiment": "like"}, origin="seed")
    p = FixtureProvider({"extract": {"reply": "ok", "remove_ids": [], "add": {}}})
    process_message(db, p, "first private message", today=date(2026, 12, 1))
    process_message(db, p, "second message", today=date(2026, 12, 1))
    second = p.calls[1]["user"]
    assert "#1 food" in second and "eggs" in second
    assert "first private message" not in second


def test_old_logs_are_not_sent(db):
    db.add_fact("log", {"type": "spend", "date": "2026-10-01", "description": "old thing", "amount": 5.0, "category": None})
    db.add_fact("log", {"type": "spend", "date": "2026-11-29", "description": "recent thing", "amount": 5.0, "category": None})
    p = FixtureProvider({"extract": {"reply": "ok", "remove_ids": [], "add": {}}})
    process_message(db, p, "hi", today=date(2026, 12, 1))
    assert "recent thing" in p.calls[0]["user"] and "old thing" not in p.calls[0]["user"]


def test_ai_failure_still_stores_message(db):
    def boom(task, user):
        raise AIError("network down")
    out = process_message(db, FixtureProvider(boom), "I work Mondays 9-5", today=date(2026, 12, 1))
    assert "network down" in out["reply"]
    assert db.messages()[0]["text"] == "I work Mondays 9-5"
    assert db.facts() == []


def test_schema_is_strict_everywhere():
    def walk(s):
        if s.get("type") == "object":
            assert s["additionalProperties"] is False
            assert set(s["required"]) <= set(s["properties"])
            for v in s["properties"].values():
                walk(v)
        if s.get("type") == "array":
            walk(s["items"])
    walk(EXTRACT_SCHEMA)
