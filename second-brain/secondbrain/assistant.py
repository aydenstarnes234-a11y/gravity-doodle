"""In-dashboard assistant: a chat bot that can read and change everything the app stores.

Claude gets a small set of tools; every write goes through the same validation as manual
edits (models.normalize_fact), and every change is recorded so the chat can show it.
Off limits on purpose: the password, the API key, and the app's code.
"""
from __future__ import annotations

import json
from datetime import date

from .ai import AIError, AIProvider
from .db import DB
from .models import CATEGORIES, SINGLETONS, ValidationError, normalize_fact, summarize_fact
from .profile import Profile
from .routine import plan_day
from .budget import summarize
from .seed import seed

FIELDS = {
    "schedule": "label, kind (school|work|commitment|free|other), days (list of mon..sun), start HH:MM, end HH:MM, location?, commute_minutes? (drive there), commute_back_minutes? (drive home after, if different), start_date?/end_date? YYYY-MM-DD",
    "sleep": "wake HH:MM, bed HH:MM",
    "gym": "name, location?, session_minutes?, travel_minutes?, alternate_gym?, soccer_minutes?",
    "income": "amount, period (week|biweek|month|year), source?",
    "expense": "name, amount, period (week|biweek|month|year), category",
    "savings_goal": "amount, period (week|biweek|month|year)",
    "food": "item, sentiment (like|dislike|allergy)",
    "cooking": "max_minutes?, food_budget_per_week?",
    "goal": "area (health|money|other), text, target?, workouts_per_week?",
    "log": "type (workout|workout_skipped|meal|spend|income_received|other), date YYYY-MM-DD, description, amount?, category?",
    "no_school": "label, start_date YYYY-MM-DD, end_date? YYYY-MM-DD",
    "note": "text",
}

TOOLS = [
    {
        "name": "list_facts",
        "description": "Everything stored about the user, each with its id. Call this before changing or deleting facts so you use the right ids.",
        "input_schema": {"type": "object", "properties": {
            "category": {"type": "string", "enum": list(CATEGORIES), "description": "Only this category (optional)."}}},
    },
    {
        "name": "add_fact",
        "description": "Store a new fact. Fields per category:\n" + "\n".join(f"- {k}: {v}" for k, v in FIELDS.items())
                       + f"\nCategories {sorted(SINGLETONS)} hold one value: adding one replaces the old one.",
        "input_schema": {"type": "object", "properties": {
            "category": {"type": "string", "enum": list(CATEGORIES)},
            "data": {"type": "object", "description": "The fields for that category."}},
            "required": ["category", "data"]},
    },
    {
        "name": "update_fact",
        "description": "Change some fields of a stored fact. Only the fields you pass change.",
        "input_schema": {"type": "object", "properties": {
            "id": {"type": "integer"},
            "changes": {"type": "object", "description": "Field -> new value."}},
            "required": ["id", "changes"]},
    },
    {
        "name": "delete_facts",
        "description": "Delete stored facts by id.",
        "input_schema": {"type": "object", "properties": {
            "ids": {"type": "array", "items": {"type": "integer"}}}, "required": ["ids"]},
    },
    {
        "name": "list_messages",
        "description": "Recent messages the user typed into the dashboard's input box, with ids and what was learned from each.",
        "input_schema": {"type": "object", "properties": {"limit": {"type": "integer", "description": "Default 20."}}},
    },
    {
        "name": "delete_message",
        "description": "Delete one message from the history; with_facts also deletes the facts learned from it.",
        "input_schema": {"type": "object", "properties": {
            "id": {"type": "integer"}, "with_facts": {"type": "boolean"}}, "required": ["id"]},
    },
    {
        "name": "get_day_plan",
        "description": "The planned timeline for a date (school, work, drives, meals, workouts, wind-down) plus this week's budget numbers.",
        "input_schema": {"type": "object", "properties": {
            "date": {"type": "string", "description": "YYYY-MM-DD; default today."}}},
    },
    {
        "name": "refresh_brief",
        "description": "Clear the cached daily brief so the dashboard writes a fresh one (priorities, money move, meals).",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "reset_everything",
        "description": "Delete ALL facts and messages. reseed=true reloads the seed profile. Only call after the user explicitly confirmed in chat.",
        "input_schema": {"type": "object", "properties": {
            "reseed": {"type": "boolean"}, "user_confirmed": {"type": "boolean"}},
            "required": ["reseed", "user_confirmed"]},
    },
]

SYSTEM = """You are the assistant inside the user's Second Brain dashboard: a personal planner for school, work shifts,
workouts, meals and money. You can read and change everything it stores using your tools; the dashboard's timeline,
routine, meals and budget are recomputed from those facts, so changing a fact is how you change the plan.

Do what the user asks: look things up with list_facts / get_day_plan, then make the change. To change something,
update or replace the existing fact rather than adding a duplicate. Times are 24h HH:MM; dates are YYYY-MM-DD.
If a tool returns an error, fix the input and try again, or tell the user what's wrong.
Before deleting more than three facts at once, or resetting everything, ask the user to confirm in chat first.
You cannot change the password, the API key, or the app's design or code - say so if asked.
Reply briefly in plain language: what you changed (or found) and anything you need from them. Today is {today}."""


class Changes:
    """Collects what the tools changed during one chat turn."""

    def __init__(self):
        self.items: list[dict] = []

    def add(self, action: str, category: str, summary: str, fid: int | None = None):
        self.items.append({"action": action, "category": category, "summary": summary, "id": fid})


def execute_tool(db: DB, name: str, args: dict, changes: Changes, today: date) -> str:
    """Run one tool call. Returns text for Claude; raises ValueError for a bad request (sent back as an error)."""
    args = args or {}
    if name == "list_facts":
        cat = args.get("category")
        facts = [f for f in db.facts(cat) if f["category"] != "log" or f["data"].get("date", "") >= _days_ago(today, 30)]
        return json.dumps([{"id": f["id"], "category": f["category"], "data": f["data"]} for f in facts])

    if name == "add_fact":
        cat = args.get("category")
        if cat not in CATEGORIES:
            raise ValueError(f"unknown category {cat!r}")
        try:
            data = normalize_fact(cat, args.get("data") or {}, today)
        except ValidationError as e:
            raise ValueError(f"not saved: {e}") from e
        if cat in SINGLETONS:
            for old in db.facts(cat):
                db.delete_fact(old["id"])
                changes.add("removed", cat, summarize_fact(cat, old["data"]), old["id"])
        fid = db.add_fact(cat, data, origin="user")
        changes.add("added", cat, summarize_fact(cat, data), fid)
        return json.dumps({"ok": True, "id": fid, "stored": data})

    if name == "update_fact":
        f = db.get_fact(int(args.get("id", 0)))
        if not f:
            raise ValueError(f"no fact with id {args.get('id')}")
        merged = {**f["data"], **(args.get("changes") or {})}
        try:
            data = normalize_fact(f["category"], merged, today)
        except ValidationError as e:
            raise ValueError(f"not saved: {e}") from e
        db.update_fact(f["id"], data, origin="user")
        changes.add("updated", f["category"], summarize_fact(f["category"], data), f["id"])
        return json.dumps({"ok": True, "id": f["id"], "stored": data})

    if name == "delete_facts":
        done = []
        for fid in args.get("ids") or []:
            f = db.get_fact(int(fid))
            if f:
                db.delete_fact(f["id"])
                changes.add("removed", f["category"], summarize_fact(f["category"], f["data"]), f["id"])
                done.append(f["id"])
        return json.dumps({"deleted": done})

    if name == "list_messages":
        msgs = db.messages(int(args.get("limit") or 20))
        return json.dumps([{"id": m["id"], "text": m["text"], "created_at": m["created_at"],
                            "learned": [a["summary"] for a in m["result"].get("added", [])]} for m in msgs])

    if name == "delete_message":
        mid = int(args.get("id", 0))
        if not any(m["id"] == mid for m in db.messages(10_000)):
            raise ValueError(f"no message with id {mid}")
        db.delete_message(mid, with_facts=bool(args.get("with_facts")))
        changes.add("removed", "message", f"message #{mid}" + (" and its facts" if args.get("with_facts") else ""))
        return json.dumps({"ok": True})

    if name == "get_day_plan":
        try:
            d = date.fromisoformat(args["date"]) if args.get("date") else today
        except ValueError as e:
            raise ValueError("date must be YYYY-MM-DD") from e
        p = Profile.from_facts(db.facts())
        plan = plan_day(p, d)
        money = summarize(p.income, p.expenses, p.savings_goal, p.logs, d, p.food_budget_per_week)
        return json.dumps({
            "date": plan["date"], "weekday": plan["weekday"],
            "timeline": [{k: i[k] for k in ("start", "end", "label", "reason")} for i in plan["items"]],
            "open_time": plan["open_gaps"], "workouts": plan["week"]["note"],
            "budget": {k: money[k] for k in ("weekly_allowance", "week_spent", "week_remaining", "monthly_free", "flags")},
        })

    if name == "refresh_brief":
        db.clear_briefs()
        changes.add("updated", "brief", "daily brief will be rewritten")
        return json.dumps({"ok": True})

    if name == "reset_everything":
        if not args.get("user_confirmed"):
            raise ValueError("ask the user to confirm in chat first, then call again with user_confirmed=true")
        db.wipe()
        if args.get("reseed"):
            seed(db)
        changes.add("removed", "everything", "all facts and messages" + (", reloaded the seed profile" if args.get("reseed") else ""))
        return json.dumps({"ok": True})

    raise ValueError(f"unknown tool {name!r}")


def _days_ago(today: date, n: int) -> str:
    return date.fromordinal(today.toordinal() - n).isoformat()


HISTORY_TURNS = 20


def chat(db: DB, provider: AIProvider, text: str, today: date | None = None) -> dict:
    """One chat turn: store the user's text, let Claude use tools, store and return the reply."""
    today = today or date.today()
    text = text.strip()
    history = db.chat_history(HISTORY_TURNS)
    db.add_chat("user", text)
    messages = [{"role": h["role"], "content": h["text"]} for h in history] + [{"role": "user", "content": text}]
    changes = Changes()

    def run(name: str, args: dict) -> str:
        return execute_tool(db, name, args, changes, today)

    try:
        reply = provider.run_tools(task="assistant", system=SYSTEM.format(today=f"{today.isoformat()} ({today.strftime('%A')})"),
                                   messages=messages, tools=TOOLS, execute=run)
    except AIError as e:
        reply = f"I couldn't do that: {e}"
    reply = (reply or "Done.").strip()
    db.add_chat("assistant", reply, changes.items)
    if changes.items:
        db.clear_briefs()  # the brief is rebuilt from the new facts
    return {"reply": reply, "changes": changes.items}
