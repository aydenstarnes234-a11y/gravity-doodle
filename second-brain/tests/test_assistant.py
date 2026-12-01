"""The in-dashboard assistant: tools change the real data, with the same validation as manual edits."""
import json
from datetime import date

from secondbrain import assistant, auth
from secondbrain.ai.base import NoProvider
from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.db import DB
from secondbrain.profile import Profile
from secondbrain.routine import plan_day
from secondbrain.seed import seed
from secondbrain.web import create_app

TUE = date(2026, 12, 1)
SUN = date(2026, 12, 6)


def seeded():
    db = DB(":memory:")
    seed(db)
    return db


def fact_id(db, category, pred):
    return next(f["id"] for f in db.facts(category) if pred(f["data"]))


def test_move_sunday_shift_changes_the_plan():
    db = seeded()
    sun_id = fact_id(db, "schedule", lambda d: d["days"] == ["sun"])
    db.save_brief(TUE, "x", {"headline": "old"})
    prov = FixtureProvider({"assistant": [
        {"tool_calls": [{"name": "list_facts", "input": {"category": "schedule"}}]},
        {"tool_calls": [{"name": "update_fact", "input": {"id": sun_id, "changes": {"start": "4pm"}}}]},
        {"text": "Moved your Sunday shift to 4pm."},
    ]})
    out = assistant.chat(db, prov, "move my sunday shift to 4pm", today=TUE)

    assert out["reply"] == "Moved your Sunday shift to 4pm."
    [change] = out["changes"]
    assert (change["action"], change["category"], change["id"]) == ("updated", "schedule", sun_id)
    assert "sun 16:00-22:45" in change["summary"].lower()
    assert db.get_fact(sun_id)["data"]["start"] == "16:00" and db.get_fact(sun_id)["origin"] == "user"
    work = [i for i in plan_day(Profile.from_facts(db.facts()), SUN)["items"] if i["kind"] == "work"][0]
    assert work["start"] == "16:00"
    assert db.get_brief(TUE) is None                      # brief will be rebuilt from the new facts
    hist = db.chat_history()
    assert [h["role"] for h in hist] == ["user", "assistant"] and hist[1]["changes"] == out["changes"]
    listed = json.loads(prov.tool_results[0]["result"])
    assert all(f["category"] == "schedule" for f in listed)


def test_invalid_change_is_rejected_and_reported_back():
    db = seeded()
    sun_id = fact_id(db, "schedule", lambda d: d["days"] == ["sun"])
    prov = FixtureProvider({"assistant": [
        {"tool_calls": [{"name": "update_fact", "input": {"id": sun_id, "changes": {"end": "09:00"}}}]},
        {"text": "That end time is before the start."},
    ]})
    out = assistant.chat(db, prov, "my sunday shift ends at 9am", today=TUE)
    assert prov.tool_results[0]["ok"] is False and "before start" in prov.tool_results[0]["result"]
    assert db.get_fact(sun_id)["data"]["end"] == "22:45" and out["changes"] == []


def test_add_log_savings_goal_and_singleton_replace():
    db = seeded()
    prov = FixtureProvider({"assistant": [
        {"tool_calls": [
            {"name": "add_fact", "input": {"category": "savings_goal", "data": {"amount": 100, "period": "week"}}},
            {"name": "add_fact", "input": {"category": "log", "data": {"type": "spend", "description": "Lunch", "amount": "14", "category": "food"}}},
            {"name": "add_fact", "input": {"category": "sleep", "data": {"wake": "6:30am", "bed": "11:30pm"}}},
        ]},
        {"text": "Done."},
    ]})
    out = assistant.chat(db, prov, "save $100 a week, I spent $14 on lunch, wake 6:30 bed 11:30", today=TUE)
    assert db.facts("savings_goal")[0]["data"] == {"amount": 100.0, "period": "week"}
    assert db.facts("log")[0]["data"]["date"] == "2026-12-01" and db.facts("log")[0]["data"]["amount"] == 14.0
    assert [f["data"] for f in db.facts("sleep")] == [{"wake": "06:30", "bed": "23:30"}]   # replaced, not duplicated
    assert {c["action"] for c in out["changes"]} == {"added", "removed"}


def test_delete_and_reset_need_confirmation():
    db = seeded()
    note_ids = [f["id"] for f in db.facts("note")]
    prov = FixtureProvider({"assistant": [
        {"tool_calls": [{"name": "delete_facts", "input": {"ids": note_ids[:1]}},
                        {"name": "reset_everything", "input": {"reseed": True, "user_confirmed": False}}]},
        {"text": "Deleted the note. Do you really want to reset everything?"},
    ]})
    assistant.chat(db, prov, "delete my first note and reset everything", today=TUE)
    assert db.get_fact(note_ids[0]) is None
    assert prov.tool_results[1]["ok"] is False and "confirm" in prov.tool_results[1]["result"]
    assert len(db.facts("note")) == len(note_ids) - 1      # not reset

    prov2 = FixtureProvider({"assistant": [
        {"tool_calls": [{"name": "reset_everything", "input": {"reseed": True, "user_confirmed": True}}]},
        {"text": "Reset to your seed profile."},
    ]})
    assistant.chat(db, prov2, "yes, reset it", today=TUE)
    assert len(db.facts("note")) == len(note_ids)          # seed reloaded


def test_day_plan_tool_and_history_passed_as_context():
    db = seeded()
    prov = FixtureProvider({"assistant": [{"tool_calls": [{"name": "get_day_plan", "input": {"date": "2026-12-06"}}]},
                                          {"text": "Sunday: work 3pm."}]})
    assistant.chat(db, prov, "what's sunday look like", today=TUE)
    plan = json.loads(prov.tool_results[0]["result"])
    assert plan["weekday"] == "Sunday" and any(i["label"] == "Drive to work" for i in plan["timeline"])
    assistant.chat(db, prov, "and saturday?", today=TUE)
    sent = prov.calls[1]["messages"]
    assert [m["role"] for m in sent] == ["user", "assistant", "user"] and sent[-1]["content"] == "and saturday?"
    assert "Today is 2026-12-01 (Tuesday)" in prov.calls[1]["system"]


def test_no_ai_configured_gives_a_clear_reply():
    db = seeded()
    out = assistant.chat(db, NoProvider("ANTHROPIC_API_KEY is not set."), "hi", today=TUE)
    assert "ANTHROPIC_API_KEY" in out["reply"] and out["changes"] == []


def test_chat_api_requires_sign_in_and_works():
    db = DB(":memory:")
    prov = FixtureProvider({"assistant": [{"text": "Hi!"}], "brief": {"headline": "h", "priorities": [], "money_move": "m", "meals": []}})
    app = create_app(db=db, provider=prov)
    c = app.test_client()
    auth.set_password(db, "longenough1")
    assert c.post("/api/chat", json={"text": "hi"}).status_code == 401
    c.post("/api/login", json={"password": "longenough1"})
    assert c.post("/api/chat", json={"text": "hi"}).json == {"reply": "Hi!", "changes": []}
    assert [h["text"] for h in c.get("/api/chat").json["history"]] == ["hi", "Hi!"]
    c.delete("/api/chat", json={})
    assert c.get("/api/chat").json["history"] == []
