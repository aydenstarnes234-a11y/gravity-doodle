from secondbrain import auth
from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.db import DB
from secondbrain.web import create_app

BRIEF = {"headline": "h", "priorities": ["a", "b", "c"], "money_move": "m", "meals": []}


def app_and_db():
    db = DB(":memory:")
    app = create_app(db=db, provider=FixtureProvider({"brief": BRIEF}))
    app.config["TESTING"] = True
    return app, db


def test_first_visit_requires_creating_password():
    app, db = app_and_db()
    c = app.test_client()
    for path in ["/classic", "/profile", "/history", "/export.json", "/login"]:
        r = c.get(path)
        assert r.status_code == 302 and "/setup" in r.headers["Location"], path
    assert c.post("/tell", data={"text": "x"}).status_code == 302 and db.messages() == []

    r = c.post("/setup", data={"password": "short", "confirm": "short"})
    assert b"at least 8" in r.data and not auth.has_password(db)
    r = c.post("/setup", data={"password": "longenough1", "confirm": "different1"})
    assert b"don&#39;t match" in r.data and not auth.has_password(db)

    r = c.post("/setup", data={"password": "longenough1", "confirm": "longenough1"})
    assert r.status_code == 302 and auth.has_password(db)
    assert "longenough1" not in db.get_setting("password_hash")   # stored hashed
    assert c.get("/classic").status_code == 200                          # signed in right after setup
    assert c.get("/setup").status_code == 302                     # can't re-run setup


def test_login_required_and_wrong_password_rejected():
    app, db = app_and_db()
    auth.set_password(db, "longenough1")
    c = app.test_client()
    r = c.get("/profile")
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert b"Downtown" not in r.data
    r = c.post("/login", data={"password": "nope"})
    assert b"Wrong password" in r.data
    assert c.get("/classic").status_code == 302

    r = c.post("/login?next=/history", data={"password": "longenough1"})
    assert r.headers["Location"].endswith("/history")
    assert c.get("/classic").status_code == 200

    c.post("/logout")
    assert c.get("/classic").status_code == 302


def test_open_redirect_blocked():
    app, db = app_and_db()
    auth.set_password(db, "longenough1")
    r = app.test_client().post("/login?next=//evil.example.com", data={"password": "longenough1"})
    assert r.headers["Location"] == "/"


def test_lockout_after_repeated_failures():
    app, db = app_and_db()
    auth.set_password(db, "longenough1")
    c = app.test_client()
    for _ in range(auth.MAX_FAILS):
        r = c.post("/login", data={"password": "bad"})
    assert b"locked" in r.data
    r = c.post("/login", data={"password": "longenough1"})   # even the right password waits
    assert b"Try again in" in r.data and c.get("/classic").status_code == 302


def test_change_password_signs_out_other_sessions():
    app, db = app_and_db()
    auth.set_password(db, "longenough1")
    a, b = app.test_client(), app.test_client()
    a.post("/login", data={"password": "longenough1"})
    b.post("/login", data={"password": "longenough1"})

    r = a.post("/password", data={"current": "wrong", "password": "newpassword", "confirm": "newpassword"}, follow_redirects=True)
    assert b"current password is wrong" in r.data
    a.post("/password", data={"current": "longenough1", "password": "newpassword", "confirm": "newpassword"})
    assert a.get("/classic").status_code == 200       # the browser that changed it stays signed in
    assert b.get("/classic").status_code == 302       # every other session is signed out
    b.post("/login", data={"password": "newpassword"})
    assert b.get("/classic").status_code == 200


def test_reset_password_keeps_data_and_wipe_keeps_password():
    app, db = app_and_db()
    auth.set_password(db, "longenough1")
    n = len(db.facts())
    auth.reset_password(db)
    assert not auth.has_password(db) and len(db.facts()) == n
    auth.set_password(db, "longenough1")
    db.wipe()
    assert auth.has_password(db)


def test_secret_key_persists_across_restarts():
    db = DB(":memory:")
    a = create_app(db=db, provider=FixtureProvider({}))
    b = create_app(db=db, provider=FixtureProvider({}))
    assert a.secret_key == b.secret_key and len(a.secret_key) == 64


def test_hosted_password_from_environment(monkeypatch):
    """Free hosting wipes the database on restart: the env password must still protect it."""
    monkeypatch.setenv("SECOND_BRAIN_PASSWORD", "hosted-pass-123")
    db = DB(":memory:")
    app = create_app(db=db, provider=FixtureProvider({"brief": BRIEF}))
    c = app.test_client()
    assert c.get("/api/session").json == {"has_password": True, "authenticated": False}
    assert c.post("/api/setup", json={"password": "attacker123", "confirm": "attacker123"}).status_code == 400
    assert c.post("/api/login", json={"password": "attacker123"}).status_code == 401
    assert c.post("/api/login", json={"password": "hosted-pass-123"}).status_code == 200
    r = c.post("/api/password", json={"current": "hosted-pass-123", "password": "newpassword", "confirm": "newpassword"})
    assert r.status_code == 400 and "hosting settings" in r.json["error"]

    db.wipe()
    db.delete_setting("password_hash")                       # simulate a fresh, wiped database
    c2 = create_app(db=db, provider=FixtureProvider({"brief": BRIEF})).test_client()
    assert c2.get("/api/session").json["has_password"] is True
    assert c2.post("/api/setup", json={"password": "attacker123", "confirm": "attacker123"}).status_code == 400


def test_secret_key_and_secure_cookie_from_environment(monkeypatch):
    monkeypatch.setenv("SECOND_BRAIN_SECRET_KEY", "k" * 64)
    monkeypatch.setenv("SECOND_BRAIN_SECURE_COOKIES", "1")
    app = create_app(db=DB(":memory:"), provider=FixtureProvider({}))
    assert app.secret_key == "k" * 64 and app.config["SESSION_COOKIE_SECURE"] is True


def test_short_hosted_password_is_allowed_and_still_locks_out(monkeypatch):
    monkeypatch.setenv("SECOND_BRAIN_PASSWORD", "ayden")
    c = create_app(db=DB(":memory:"), provider=FixtureProvider({"brief": BRIEF})).test_client()
    for _ in range(auth.MAX_FAILS):
        r = c.post("/api/login", json={"password": "guess"})
    assert "locked" in r.json["error"]
    assert c.post("/api/login", json={"password": "ayden"}).status_code == 401   # locked even for the right one
