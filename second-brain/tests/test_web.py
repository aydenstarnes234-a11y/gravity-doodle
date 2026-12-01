"""Smoke tests for the web UI using fixture AI responses."""
import json
from datetime import date
from pathlib import Path

from secondbrain import auth
from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.db import DB
from secondbrain.web import create_app

FX = Path(__file__).parent / "fixtures" / "extraction"


def make(responses):
    db = DB(":memory:")
    app = create_app(db=db, provider=FixtureProvider(responses), auto_seed=True)
    app.config["TESTING"] = True
    auth.set_password(db, "correct horse")
    c = app.test_client()
    c.post("/login", data={"password": "correct horse"})
    return c, db


def brief_fixture():
    return {"headline": "h", "priorities": ["a", "b", "c"], "money_move": "Save $10.", "meals": []}


def test_pages_render_with_seed():
    c, db = make({"brief": brief_fixture()})
    for path in ["/classic", "/profile", "/history", "/classic?date=2026-12-05"]:
        r = c.get(path)
        assert r.status_code == 200, path
    assert b"Save $10." in c.get("/classic").data
    assert b"YMCA" in c.get("/profile").data
    page = c.get("/classic").data
    assert b"This week" in page and b"Spending this week" in page and b"Workouts this week" in page


def test_tell_edit_delete_flow():
    skipped = json.loads((FX / "04_skipped_gym.json").read_text())["response"]
    skipped["add"]["log"] = [dict(l, date=date.today().isoformat()) for l in skipped["add"]["log"]]
    c, db = make({"brief": brief_fixture(), "extract": skipped})
    r = c.post("/tell", data={"text": "I skipped the gym today and ordered food."}, follow_redirects=True)
    assert b"About how much was the food order?" in r.data
    spend = [f for f in db.facts("log") if f["data"]["description"] == "Food order"][0]

    # correct the amount by editing the fact
    fields = {f"f_{k}": ("" if v is None else v) for k, v in spend["data"].items()}
    fields["f_amount"] = "14.25"
    c.post(f"/facts/{spend['id']}/edit", data=fields)
    edited = db.get_fact(spend["id"])
    assert edited["data"]["amount"] == 14.25 and edited["origin"] == "user"

    # invalid edit is rejected and the fact is unchanged
    fields["f_date"] = "not-a-date"
    r = c.post(f"/facts/{spend['id']}/edit", data=fields, follow_redirects=True)
    assert b"Not saved" in r.data
    assert db.get_fact(spend["id"])["data"]["date"] == date.today().isoformat()

    c.post(f"/facts/{spend['id']}/delete")
    assert db.get_fact(spend["id"]) is None

    # delete message with its facts
    mid = db.messages()[0]["id"]
    c.post(f"/messages/{mid}/delete", data={"with_facts": "1"})
    assert not [f for f in db.facts() if f["source_message_id"] == mid]


def test_export_and_wipe():
    c, db = make({"brief": brief_fixture()})
    data = json.loads(c.get("/export.json").data)
    assert len(data["facts"]) > 10
    c.post("/wipe")
    assert db.facts() == []
    c.post("/wipe", data={"reseed": "1"})
    assert len(db.facts()) > 10


def test_root_opens_react_dashboard_when_built(tmp_path, monkeypatch):
    c, _ = make({"brief": brief_fixture()})
    r = c.get("/")
    assert r.status_code == 302
    assert r.headers["Location"] in ("/app/", "/classic")   # /app/ once `npm run build` has run
    signed_out = create_app(db=DB(":memory:"), provider=FixtureProvider({})).test_client()
    assert signed_out.get("/").status_code == 302           # public redirect; the target asks for the password
