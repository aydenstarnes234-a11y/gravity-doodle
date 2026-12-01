"""Free-form message -> structured facts.

Flow: store the raw message -> ask the AI for facts to add / ids to remove ->
validate every item locally -> apply to SQLite -> record exactly what changed.
"""
from __future__ import annotations

import json
from datetime import date

from .ai import AIError, AIProvider
from .db import DB
from .models import CATEGORIES, LOG_TYPES, PERIODS, SCHEDULE_KINDS, SINGLETONS, ValidationError, normalize_fact, summarize_fact
from .schedule import DAYS


def _obj(props: dict, optional: tuple = ()) -> dict:
    return {"type": "object", "properties": props,
            "required": [k for k in props if k not in optional], "additionalProperties": False}


def _arr(items: dict) -> dict:
    return {"type": "array", "items": items}


_S, _N, _I = {"type": "string"}, {"type": "number"}, {"type": "integer"}
_PERIOD = {"type": "string", "enum": PERIODS}

ADD_SCHEMAS = {
    "schedule": _obj({"label": _S, "kind": {"type": "string", "enum": SCHEDULE_KINDS},
                      "days": _arr({"type": "string", "enum": DAYS}), "start": _S, "end": _S, "location": _S,
                      "commute_minutes": _I, "commute_back_minutes": _I, "start_date": _S, "end_date": _S},
                     optional=("end", "location", "commute_minutes", "commute_back_minutes", "start_date", "end_date")),
    "sleep": _obj({"wake": _S, "bed": _S}),
    "gym": _obj({"name": _S, "location": _S, "session_minutes": _I, "travel_minutes": _I,
                 "alternate_gym": _S, "soccer_minutes": _I},
                optional=("location", "session_minutes", "travel_minutes", "alternate_gym", "soccer_minutes")),
    "income": _obj({"amount": _N, "period": _PERIOD, "source": _S}, optional=("source",)),
    "expense": _obj({"name": _S, "amount": _N, "period": _PERIOD, "category": _S}),
    "savings_goal": _obj({"amount": _N, "period": _PERIOD}),
    "food": _obj({"item": _S, "sentiment": {"type": "string", "enum": ["like", "dislike", "allergy"]}}),
    "cooking": _obj({"max_minutes": _I, "food_budget_per_week": _N}, optional=("max_minutes", "food_budget_per_week")),
    "goal": _obj({"area": {"type": "string", "enum": ["health", "money", "other"]}, "text": _S, "target": _S,
                  "workouts_per_week": _I}, optional=("target", "workouts_per_week")),
    "log": _obj({"type": {"type": "string", "enum": LOG_TYPES}, "date": _S, "description": _S,
                 "amount": _N, "category": _S}, optional=("amount", "category")),
    "no_school": _obj({"label": _S, "start_date": _S, "end_date": _S}, optional=("end_date",)),
    "note": _obj({"text": _S}),
}

EXTRACT_SCHEMA = _obj({
    "reply": _S,
    "follow_up": _S,
    "remove_ids": _arr(_I),
    "add": _obj({k: _arr(v) for k, v in ADD_SCHEMAS.items()}),
}, optional=("follow_up",))

SYSTEM = """You turn one person's casual messages about their life into structured facts for their personal planner.
You receive today's date, the facts already stored (each with an #id), and one new message.

Return JSON with:
- add: new facts, grouped by category. Only include what the message actually says or clearly implies. Never invent numbers, times or names.
- remove_ids: ids of stored facts this message makes outdated or wrong. To CHANGE a fact, remove the old id and add the corrected fact.
  Example: stored "#4 schedule Work tue,thu 17:00-22:00", message "I don't work Thursdays anymore" -> remove 4, add Work on tue only.
- reply: one short, friendly sentence confirming what you understood (no lists).
- follow_up: ONE short question, only if something essential is missing to use what they said (e.g. a purchase with no amount, income with no amount). Omit it otherwise.

Category rules:
- schedule: recurring blocks. kind = school | work | commitment | free | other. Times are 24h "HH:MM". Days are mon..sun codes.
  "free on weekends after noon" -> kind "free", days sat,sun, start "12:00", no end. Use one fact per distinct time range.
  commute_minutes = one-way drive to that block; commute_back_minutes = the drive home after it, only if different. start_date/end_date (YYYY-MM-DD) only when the block runs for a set period (e.g. a school year).
- no_school: a date or range with no school (holiday, break, "no school Friday"); dates YYYY-MM-DD.
- gym: alternate_gym = a second gym they rotate with; soccer_minutes = soccer time played before the gym.
- sleep, gym, cooking, savings_goal hold one value each: when they change, remove the old id.
- income/expense: amount per period (week | biweek | month | year). expense.category is short: housing, food, transport, bills, subscriptions, debt, other.
- food: one fact per food item; sentiment like | dislike | allergy. "spicy food" is a valid item.
- cooking: max_minutes they have to cook; food_budget_per_week if they state one.
- goal: area health | money | other; workouts_per_week if they name a frequency.
- log: things that happened. type workout | workout_skipped | meal | spend | income_received | other. date is YYYY-MM-DD,
  resolved relative to today ("yesterday" = today minus 1). "Ordered food" is a spend (category takeout) AND a meal; if no price
  was given leave amount out and ask roughly how much in follow_up.
- note: anything else worth remembering that fits nowhere else.
Do not re-add facts that are already stored unchanged."""


def build_context(db: DB, today: date, log_days: int = 14) -> str:
    """The stored-facts section sent with each extraction request (no message history)."""
    lines = []
    cutoff = date.fromordinal(today.toordinal() - log_days).isoformat()
    for f in db.facts():
        if f["category"] == "log" and f["data"].get("date", "") < cutoff:
            continue
        lines.append(f"#{f['id']} {f['category']} {json.dumps(f['data'], sort_keys=True)}")
    return "\n".join(lines) or "(nothing stored yet)"


def build_user_payload(db: DB, message: str, today: date) -> str:
    return (f"Today: {today.isoformat()} ({today.strftime('%A')})\n\n"
            f"Stored facts:\n{build_context(db, today)}\n\n"
            f"New message:\n{message.strip()}")


def apply_extraction(db: DB, result: dict, message_id: int | None, today: date) -> dict:
    """Validate and apply an extraction result. Returns an audit record of what changed."""
    added, removed, rejected, skipped = [], [], [], []

    for fid in result.get("remove_ids") or []:
        f = db.get_fact(int(fid))
        if f:
            db.delete_fact(f["id"])
            removed.append({"id": f["id"], "category": f["category"], "summary": summarize_fact(f["category"], f["data"])})

    existing = {(f["category"], json.dumps(f["data"], sort_keys=True)) for f in db.facts()}
    for category, items in (result.get("add") or {}).items():
        if category not in CATEGORIES:
            rejected.append({"category": category, "data": items, "error": "unknown category"})
            continue
        for raw in items or []:
            try:
                data = normalize_fact(category, raw, today)
            except ValidationError as e:
                rejected.append({"category": category, "data": raw, "error": str(e)})
                continue
            key = (category, json.dumps(data, sort_keys=True))
            if key in existing:
                skipped.append({"category": category, "summary": summarize_fact(category, data)})
                continue
            if category in SINGLETONS:
                for old in db.facts(category):
                    db.delete_fact(old["id"])
                    removed.append({"id": old["id"], "category": category, "summary": summarize_fact(category, old["data"])})
            fid = db.add_fact(category, data, origin="ai", source_message_id=message_id)
            existing.add(key)
            added.append({"id": fid, "category": category, "summary": summarize_fact(category, data)})

    return {"added": added, "removed": removed, "rejected": rejected, "unchanged": skipped}


def process_message(db: DB, provider: AIProvider, text: str, today: date | None = None) -> dict:
    """Store a message, extract facts, apply them. Always stores the raw message."""
    today = today or date.today()
    text = text.strip()
    mid = db.add_message(text)
    try:
        result = provider.generate_json(task="extract", system=SYSTEM,
                                        user=build_user_payload(db, text, today), schema=EXTRACT_SCHEMA)
    except AIError as e:
        audit = {"added": [], "removed": [], "rejected": [], "unchanged": [], "error": str(e)}
        reply = f"Saved your message, but couldn't analyze it: {e}"
        db.finish_message(mid, reply, None, audit)
        return {"message_id": mid, "reply": reply, "follow_up": None, **audit}

    audit = apply_extraction(db, result, mid, today)
    reply = (result.get("reply") or "Got it.").strip()
    follow_up = (result.get("follow_up") or "").strip() or None
    if audit["rejected"] and not follow_up:
        follow_up = "I couldn't use part of that (" + "; ".join(r["error"] for r in audit["rejected"][:2]) + ") - can you rephrase?"
    db.finish_message(mid, reply, follow_up, audit)
    return {"message_id": mid, "reply": reply, "follow_up": follow_up, **audit}
