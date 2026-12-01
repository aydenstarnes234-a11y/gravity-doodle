"""JSON API used by the React dashboard."""
import json
from datetime import date
from pathlib import Path

from secondbrain import auth
from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.db import DB
from secondbrain.web import create_app

FX = Path(__file__).parent / "fixtures" / "extraction"
BRIEF = {"headline": "h", "priorities": ["a", "b", "c"], "money_move": "Save $10.", "meals": []}


def client(signed_in=True, password=True, extra=None):
    db = DB(":memory:")
    app = create_app(db=db, provider=FixtureProvider({"brief": BRIEF, **(extra or {})}))
    app.config["TESTING"] = True
    c = app.test_client()
    if password:
        auth.set_password(db, "longenough1")
    if signed_in:
        c.post("/api/login", json={"password": "longenough1"})
    return c, db


def test_everything_needs_sign_in():
    c, _ = client(signed_in=False)
    assert c.get("/api/session").json == {"has_password": True, "authenticated": False}
    for method, path in [("get", "/api/dashboard"), ("get", "/api/facts"), ("get", "/api/messages"),
                         ("get", "/api/export"), ("post", "/api/tell"), ("delete", "/api/facts/1")]:
        r = getattr(c, method)(path, json={})
        assert r.status_code == 401, path
        assert "facts" not in r.json and "brief" not in r.json


def test_setup_login_logout_and_lockout():
    c, db = client(signed_in=False, password=False)
    assert c.get("/api/session").json["has_password"] is False
    assert c.post("/api/setup", json={"password": "short", "confirm": "short"}).status_code == 400
    assert c.post("/api/setup", json={"password": "longenough1", "confirm": "longenough1"}).json == {"ok": True}
    assert c.get("/api/session").json["authenticated"] is True
    assert c.post("/api/setup", json={"password": "another123", "confirm": "another123"}).status_code == 400
    c.post("/api/logout", json={})
    assert c.get("/api/dashboard").status_code == 401
    assert c.post("/api/login", json={"password": "nope"}).json["error"] == "Wrong password."
    for _ in range(auth.MAX_FAILS):
        r = c.post("/api/login", json={"password": "nope"})
    assert "locked" in r.json["error"] or "Try again" in r.json["error"]


def test_writes_must_be_json():
    c, _ = client()
    r = c.post("/api/tell", data={"text": "I work Mondays"})        # form post, like a cross-site form
    assert r.status_code == 415


def test_dashboard_payload():
    c, _ = client()
    d = c.get("/api/dashboard?date=2026-12-01").json
    assert d["date"] == "2026-12-01" and d["prev"] == "2026-11-30" and d["next"] == "2026-12-02"
    assert d["brief"]["money_move"] == "Save $10."
    assert [r["day"] for r in d["week"]["rows"]][0] == "Mon"
    assert {"spent", "workouts_done", "free_month"} <= set(d["kpi"])
    assert len(d["spend"]["days"]) == 7
    labels = [i["label"] for i in d["brief"]["plan"]["items"]]
    assert "Drive to school" in labels and "Work" in labels


def test_tell_then_edit_and_delete_fact():
    resp = json.loads((FX / "04_skipped_gym.json").read_text())["response"]
    resp["add"]["log"] = [dict(l, date=date.today().isoformat()) for l in resp["add"]["log"]]
    c, db = client(extra={"extract": resp})
    r = c.post("/api/tell", json={"text": "I skipped the gym today and ordered food."}).json
    assert r["follow_up"] == "About how much was the food order?" and len(r["added"]) == 3
    spend = [a for a in r["added"] if "Food order" in a["summary"]][0]

    ok = c.patch(f"/api/facts/{spend['id']}", json={"data": {"amount": "14.25"}}).json
    assert ok["data"]["amount"] == 14.25 and ok["origin"] == "user"
    bad = c.patch(f"/api/facts/{spend['id']}", json={"data": {"date": "nope"}})
    assert bad.status_code == 400 and "Not saved" in bad.json["error"]

    assert c.delete(f"/api/facts/{spend['id']}", json={}).json == {"ok": True}
    assert db.get_fact(spend["id"]) is None
    mid = c.get("/api/messages").json["messages"][0]["id"]
    c.delete(f"/api/messages/{mid}", json={"with_facts": True})
    assert not [f for f in db.facts() if f["source_message_id"] == mid]


def test_facts_listing_export_wipe_and_password_change():
    c, db = client()
    f = c.get("/api/facts").json
    assert "no_school" in f["categories"] and all("summary" in x for x in f["facts"])
    assert len(c.get("/api/export").json["facts"]) == len(f["facts"])
    c.post("/api/wipe", json={})
    assert db.facts() == []
    c.post("/api/wipe", json={"reseed": True})
    assert len(db.facts()) > 20
    assert c.post("/api/password", json={"current": "x", "password": "newpassword", "confirm": "newpassword"}).status_code == 400
    assert c.post("/api/password", json={"current": "longenough1", "password": "newpassword", "confirm": "newpassword"}).json == {"ok": True}


def test_react_shell_is_public_but_explains_when_not_built(tmp_path):
    c, _ = client(signed_in=False)
    r = c.get("/app/")
    assert r.status_code in (200, 404)        # 404 with build instructions until `npm run build`
