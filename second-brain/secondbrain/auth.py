"""Password gate for the whole app.

- First visit: you create a password (stored only as a salted scrypt hash in the local DB).
- After that every page requires logging in. Sessions are signed with a random key
  generated on first run and kept in the DB, so they survive restarts.
- Repeated wrong passwords lock login for a short time.
- Forgot it? `python -m secondbrain reset-password` clears it (your data stays).
"""
from __future__ import annotations

import os
import secrets
import time
from datetime import timedelta

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import DB

MIN_LENGTH = 8
MAX_FAILS = 5
LOCKOUT_SECONDS = 60
# The React app's page shell is public so it can show its own sign-in screen; all data stays behind /api.
PUBLIC_ENDPOINTS = {"auth.login", "auth.setup", "static", "api.session_state", "api.login", "api.setup", "react_app", "root"}

bp = Blueprint("auth", __name__)


def secret_key(db: DB) -> str:
    # Hosted: a fixed key from the environment keeps you signed in across restarts.
    if os.environ.get("SECOND_BRAIN_SECRET_KEY"):
        return os.environ["SECOND_BRAIN_SECRET_KEY"]
    key = db.get_setting("secret_key")
    if not key:
        key = secrets.token_hex(32)
        db.set_setting("secret_key", key)
    return key


def has_password(db: DB) -> bool:
    return bool(db.get_setting("password_hash"))


def set_password(db: DB, password: str):
    db.set_setting("password_hash", generate_password_hash(password))
    # rotating the session epoch logs out every other open session
    db.set_setting("session_epoch", secrets.token_hex(8))


def reset_password(db: DB):
    db.delete_setting("password_hash")
    db.set_setting("session_epoch", secrets.token_hex(8))


def _validate_new(password: str, confirm: str) -> str | None:
    if len(password) < MIN_LENGTH:
        return f"Use at least {MIN_LENGTH} characters."
    if password != confirm:
        return "The two passwords don't match."
    return None


def _db() -> DB:
    return current_app.config["DB"]


def _logged_in() -> bool:
    return session.get("auth") is True and session.get("epoch") == _db().get_setting("session_epoch")


def attempt_login(password: str) -> str | None:
    """Check a password (with lockout). Starts a session and returns None on success, else an error message."""
    db = _db()
    fails = current_app.config["LOGIN_FAILS"]
    wait = int(fails["until"] - time.time())
    if wait > 0:
        return f"Too many wrong attempts. Try again in {wait} seconds."
    if check_password_hash(db.get_setting("password_hash"), password or ""):
        fails.update(count=0, until=0.0)
        _start_session()
        return None
    fails["count"] += 1
    if fails["count"] >= MAX_FAILS:
        fails.update(count=0, until=time.time() + LOCKOUT_SECONDS)
        return f"Too many wrong attempts. Login is locked for {LOCKOUT_SECONDS} seconds."
    return "Wrong password."


def create_password(password: str, confirm: str) -> str | None:
    """First-run setup. Returns an error message, or None after setting it and signing in."""
    db = _db()
    if has_password(db):
        return "A password is already set."
    error = _validate_new(password or "", confirm or "")
    if not error:
        set_password(db, password)
        _start_session()
    return error


def change_password_checked(current: str, password: str, confirm: str) -> str | None:
    db = _db()
    if current_app.config.get("PASSWORD_FROM_ENV"):
        return "this password is set on the server (SECOND_BRAIN_PASSWORD) - change it in your hosting settings."
    if not check_password_hash(db.get_setting("password_hash"), current or ""):
        return "current password is wrong."
    error = _validate_new(password or "", confirm or "")
    if not error:
        set_password(db, password)
        _start_session()
    return error


def _start_session():
    session.clear()
    session.permanent = True
    session["auth"] = True
    session["epoch"] = _db().get_setting("session_epoch")


def init_app(app):
    db: DB = app.config["DB"]
    # Hosted: the password comes from the environment and is re-applied on every start, so a
    # wiped database can never leave the app open for a stranger to "create" a password.
    env_password = os.environ.get("SECOND_BRAIN_PASSWORD")
    if env_password:
        if len(env_password) < MIN_LENGTH:
            # The owner's choice; the lockout after repeated wrong attempts still applies.
            app.logger.warning("SECOND_BRAIN_PASSWORD is shorter than %d characters and easy to guess.", MIN_LENGTH)
        stored = db.get_setting("password_hash")
        if not stored or not check_password_hash(stored, env_password):
            set_password(db, env_password)
        app.config["PASSWORD_FROM_ENV"] = True
    app.secret_key = secret_key(db)
    app.config.update(
        SESSION_COOKIE_SECURE=os.environ.get("SECOND_BRAIN_SECURE_COOKIES") == "1",  # HTTPS-only when hosted
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",   # other sites can't submit forms with your session
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    )
    app.config.setdefault("LOGIN_FAILS", {"count": 0, "until": 0.0})
    app.register_blueprint(bp)

    @app.before_request
    def gate():
        if request.endpoint in PUBLIC_ENDPOINTS:
            return None
        if request.path.startswith("/api/"):
            if not _logged_in():
                return jsonify(error="unauthorized", has_password=has_password(db)), 401
            return None
        if not has_password(db):
            return redirect(url_for("auth.setup"))
        if not _logged_in():
            return redirect(url_for("auth.login", next=request.path if request.method == "GET" else None))
        return None


@bp.route("/setup", methods=["GET", "POST"])
def setup():
    db = _db()
    if has_password(db):
        return redirect(url_for("auth.login"))
    error = None
    if request.method == "POST":
        error = create_password(request.form.get("password", ""), request.form.get("confirm", ""))
        if not error:
            flash("Password set. You'll need it each time you sign in.")
            return redirect(url_for("root"))
    return render_template("auth.html", mode="setup", error=error)


@bp.route("/login", methods=["GET", "POST"])
def login():
    db = _db()
    if not has_password(db):
        return redirect(url_for("auth.setup"))
    error = None
    if request.method == "POST":
        error = attempt_login(request.form.get("password", ""))
        if not error:
            nxt = request.args.get("next") or ""
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("root"))
    return render_template("auth.html", mode="login", error=error)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@bp.post("/password")
def change_password():
    error = change_password_checked(request.form.get("current", ""), request.form.get("password", ""),
                                    request.form.get("confirm", ""))
    if error:
        flash(f"Password not changed: {error}")
        return redirect(url_for("profile"))
    flash("Password changed. Other signed-in browsers were signed out.")
    return redirect(url_for("profile"))
