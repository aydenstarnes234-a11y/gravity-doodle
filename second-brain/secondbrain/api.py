"""JSON API for the React dashboard. Same data, same password: every /api route except
session/login/setup needs a signed-in session (enforced by auth.gate)."""
from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, current_app, jsonify, request, session

from . import assistant, auth
from .brief import build_brief
from .dashboard import daily_spending, kpis, week_schedule
from .db import DB
from .extract import process_message
from .models import CATEGORIES, ValidationError, normalize_fact, summarize_fact
from .profile import Profile
from .seed import seed

bp = Blueprint("api", __name__, url_prefix="/api")


def _db() -> DB:
    return current_app.config["DB"]


def _provider():
    return current_app.config["PROVIDER"]


def _day() -> date:
    try:
        return date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        return date.today()


def _json() -> dict:
    # Mutations must be JSON: a plain cross-site form post can't send this content type.
    if not request.is_json:
        return {}
    return request.get_json(silent=True) or {}


@bp.before_request
def require_json_for_writes():
    if request.method in ("POST", "PATCH", "PUT", "DELETE") and not request.is_json:
        return jsonify(error="Send JSON (Content-Type: application/json)."), 415
    return None


def dashboard_payload(db: DB, provider, d: date, force: bool = False) -> dict:
    brief = build_brief(db, provider, d, force=force)
    p = Profile.from_facts(db.facts())
    return {
        "date": d.isoformat(), "today": date.today().isoformat(),
        "prev": (d - timedelta(days=1)).isoformat(), "next": (d + timedelta(days=1)).isoformat(),
        "provider": provider.name,
        "brief": brief,
        "kpi": kpis(brief["money"], brief["plan"]["week"]),
        "week": week_schedule(p, d),
        "spend": daily_spending(p, d, brief["money"]["weekly_allowance"]),
        "last": db.last_message(),
    }


# ---- session ---------------------------------------------------------------
@bp.get("/session")
def session_state():
    return jsonify(has_password=auth.has_password(_db()), authenticated=auth._logged_in())


@bp.post("/setup")
def setup():
    body = _json()
    error = auth.create_password(body.get("password", ""), body.get("confirm", ""))
    return (jsonify(error=error), 400) if error else jsonify(ok=True)


@bp.post("/login")
def login():
    if not auth.has_password(_db()):
        return jsonify(error="Create a password first."), 400
    error = auth.attempt_login(_json().get("password", ""))
    return (jsonify(error=error), 401) if error else jsonify(ok=True)


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.post("/password")
def change_password():
    body = _json()
    error = auth.change_password_checked(body.get("current", ""), body.get("password", ""), body.get("confirm", ""))
    return (jsonify(error=f"Password not changed: {error}"), 400) if error else jsonify(ok=True)


# ---- dashboard -------------------------------------------------------------
@bp.get("/dashboard")
def dashboard():
    return jsonify(dashboard_payload(_db(), _provider(), _day()))


@bp.post("/brief/regenerate")
def regenerate():
    return jsonify(dashboard_payload(_db(), _provider(), _day(), force=True))


@bp.post("/tell")
def tell():
    text = (_json().get("text") or "").strip()
    if not text:
        return jsonify(error="Say something first."), 400
    result = process_message(_db(), _provider(), text)
    return jsonify(result)


# ---- assistant chat --------------------------------------------------------
@bp.get("/chat")
def chat_history():
    return jsonify(history=_db().chat_history(200))


@bp.post("/chat")
def chat():
    text = (_json().get("text") or "").strip()
    if not text:
        return jsonify(error="Say something first."), 400
    return jsonify(assistant.chat(_db(), _provider(), text))


@bp.delete("/chat")
def clear_chat():
    _db().clear_chat()
    return jsonify(ok=True)


# ---- facts -----------------------------------------------------------------
@bp.get("/facts")
def facts():
    out = []
    for f in _db().facts():
        out.append({**f, "summary": summarize_fact(f["category"], f["data"])})
    return jsonify(categories=CATEGORIES, facts=out)


@bp.patch("/facts/<int:fid>")
def edit_fact(fid):
    db = _db()
    f = db.get_fact(fid)
    if not f:
        return jsonify(error="That fact no longer exists."), 404
    changes = _json().get("data") or {}
    data = {**f["data"], **{k: v for k, v in changes.items() if k in f["data"]}}
    try:
        db.update_fact(fid, normalize_fact(f["category"], data), origin="user")
    except ValidationError as e:
        return jsonify(error=f"Not saved: {e}"), 400
    g = db.get_fact(fid)
    return jsonify({**g, "summary": summarize_fact(g["category"], g["data"])})


@bp.delete("/facts/<int:fid>")
def delete_fact(fid):
    _db().delete_fact(fid)
    return jsonify(ok=True)


# ---- history ---------------------------------------------------------------
@bp.get("/messages")
def messages():
    return jsonify(messages=_db().messages())


@bp.delete("/messages/<int:mid>")
def delete_message(mid):
    _db().delete_message(mid, with_facts=bool(_json().get("with_facts")))
    return jsonify(ok=True)


# ---- whole profile ---------------------------------------------------------
@bp.get("/export")
def export():
    return jsonify(_db().export())


@bp.post("/wipe")
def wipe():
    db = _db()
    db.wipe()
    if _json().get("reseed"):
        seed(db)
    return jsonify(ok=True)
