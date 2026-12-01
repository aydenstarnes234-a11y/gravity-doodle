"""Local web UI (Flask). Binds to 127.0.0.1 only."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from flask import Flask, Response, flash, jsonify, redirect, render_template, request, send_from_directory, url_for

from .ai import AIProvider, get_provider
from . import api, auth
from .brief import build_brief
from .dashboard import daily_spending, kpis, week_schedule
from .db import DB
from .extract import process_message
from .profile import Profile
from .models import CATEGORIES, ValidationError, coerce_form_value, normalize_fact, summarize_fact
from .seed import seed


def create_app(db: DB | None = None, provider: AIProvider | None = None, auto_seed: bool = True) -> Flask:
    app = Flask(__name__)
    db = db or DB()
    provider = provider or get_provider()
    if auto_seed and db.is_empty():
        seed(db)
    app.config.update(DB=db, PROVIDER=provider)
    auth.init_app(app)
    app.register_blueprint(api.bp)

    # React dashboard (built with `npm run build` in second-brain/web). The page shell and its
    # JS/CSS are public so it can show its own sign-in screen; all data comes from /api.
    web_dist = Path(__file__).resolve().parent.parent / "web" / "dist"

    @app.get("/app/", defaults={"path": ""}, endpoint="react_app")
    @app.get("/app/<path:path>", endpoint="react_app")
    def react_app(path):
        if not (web_dist / "index.html").exists():
            return ("React dashboard not built yet. Run: cd second-brain/web && npm install && npm run build", 404)
        if path and (web_dist / path).is_file():
            return send_from_directory(web_dist, path)
        return send_from_directory(web_dist, "index.html")

    @app.template_filter("money")
    def money(v):
        return "-" if v is None else (f"-${-v:,.2f}" if v < 0 else f"${v:,.2f}")

    @app.template_filter("dow")
    def dow(iso):
        return date.fromisoformat(iso).strftime("%a")

    def _day() -> date:
        try:
            return date.fromisoformat(request.args.get("date", ""))
        except ValueError:
            return date.today()

    @app.get("/", endpoint="root")
    def root():
        # The React dashboard is the main app once built; otherwise fall back to the classic pages.
        return redirect("/app/" if (web_dist / "index.html").exists() else url_for("index"))

    @app.get("/classic")
    def index():
        d = _day()
        brief = build_brief(db, provider, d)
        p = Profile.from_facts(db.facts())
        dash = {
            "kpi": kpis(brief["money"], brief["plan"]["week"]),
            "week": week_schedule(p, d),
            "spend": daily_spending(p, d, brief["money"]["weekly_allowance"]),
        }
        return render_template("index.html", brief=brief, dash=dash, last=db.last_message(), provider=provider.name,
                               day=d, prev=d - timedelta(days=1), next=d + timedelta(days=1), today=date.today())

    @app.post("/tell")
    def tell():
        text = (request.form.get("text") or "").strip()
        if text:
            process_message(db, provider, text)
        return redirect(url_for("index"))

    @app.post("/brief/regenerate")
    def regenerate():
        d = _day()
        build_brief(db, provider, d, force=True)
        return redirect(url_for("index", date=d.isoformat()))

    @app.get("/profile")
    def profile():
        groups = {c: [] for c in CATEGORIES}
        for f in db.facts():
            f["summary"] = summarize_fact(f["category"], f["data"])
            f["fields"] = {k: (", ".join(v) if isinstance(v, list) else ("" if v is None else v)) for k, v in f["data"].items()}
            groups.setdefault(f["category"], []).append(f)
        groups["log"] = sorted(groups.get("log", []), key=lambda f: f["data"].get("date", ""), reverse=True)
        return render_template("profile.html", groups=groups, categories=CATEGORIES)

    @app.post("/facts/<int:fid>/edit")
    def edit_fact(fid):
        f = db.get_fact(fid)
        if not f:
            flash("That fact no longer exists.")
            return redirect(url_for("profile"))
        data = {k: coerce_form_value(v, request.form.get(f"f_{k}", "")) for k, v in f["data"].items()}
        try:
            db.update_fact(fid, normalize_fact(f["category"], data), origin="user")
            flash(f"Saved #{fid}.")
        except ValidationError as e:
            flash(f"Not saved (#{fid}): {e}")
        return redirect(url_for("profile") + f"#fact-{fid}")

    @app.post("/facts/<int:fid>/delete")
    def delete_fact(fid):
        db.delete_fact(fid)
        flash(f"Deleted #{fid}.")
        return redirect(url_for("profile"))

    @app.get("/history")
    def history():
        return render_template("history.html", messages=db.messages())

    @app.post("/messages/<int:mid>/delete")
    def delete_message(mid):
        db.delete_message(mid, with_facts=request.form.get("with_facts") == "1")
        flash("Message deleted" + (" with everything learned from it." if request.form.get("with_facts") == "1" else "."))
        return redirect(url_for("history"))

    @app.get("/export.json")
    def export():
        return Response(jsonify(db.export()).get_data(), mimetype="application/json",
                        headers={"Content-Disposition": "attachment; filename=second-brain-export.json"})

    @app.post("/wipe")
    def wipe():
        db.wipe()
        if request.form.get("reseed") == "1":
            seed(db)
            flash("Reset to the seed profile.")
        else:
            flash("Everything deleted. Start by telling me about your week.")
        return redirect(url_for("profile"))

    return app
