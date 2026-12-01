"""Fact categories and local validation.

Everything the AI extracts goes through `normalize_fact` before it touches the
database, so a sloppy or wrong model output can't corrupt the profile.
"""
from __future__ import annotations

from datetime import date

from .schedule import ScheduleError, fmt_time, normalize_days, parse_time

SCHEDULE_KINDS = ["school", "work", "commitment", "free", "other"]
PERIODS = ["week", "biweek", "month", "year"]
LOG_TYPES = ["workout", "workout_skipped", "meal", "spend", "income_received", "other"]

# Human-readable description of each category, used in the UI and the AI prompt.
CATEGORIES: dict[str, str] = {
    "schedule": "A recurring time block: school, work, commitments, or 'free' windows when you're available.",
    "sleep": "Usual wake-up and bed times.",
    "gym": "Where you train, how long a session takes, a second gym to alternate with, and soccer time.",
    "income": "Money coming in and how often.",
    "expense": "A recurring cost (rent, phone, subscriptions, groceries...).",
    "savings_goal": "How much you want to save per period.",
    "food": "A food you like, dislike, or can't eat.",
    "cooking": "How long you can spend cooking and your food budget.",
    "goal": "A health, money or other goal.",
    "log": "Something that happened: a workout, a skipped workout, a meal, money spent or received.",
    "no_school": "A date or date range with no school (holidays, breaks, teacher work days).",
    "note": "Anything else worth remembering.",
}

# Single-instance categories: a new one replaces the old one.
SINGLETONS = {"sleep", "gym", "cooking", "savings_goal"}


class ValidationError(ValueError):
    pass


def _num(v, field, required=True):
    if v is None or v == "":
        if required:
            raise ValidationError(f"{field} is required")
        return None
    try:
        n = float(str(v).replace("$", "").replace(",", ""))
    except ValueError as e:
        raise ValidationError(f"{field} must be a number, got {v!r}") from e
    if n < 0:
        raise ValidationError(f"{field} can't be negative")
    return round(n, 2)


def _int(v, field, required=False, lo=0, hi=10_000):
    n = _num(v, field, required)
    if n is None:
        return None
    if not lo <= n <= hi:
        raise ValidationError(f"{field} out of range ({lo}-{hi})")
    return int(n)


def _str(v, field, required=True):
    s = (str(v).strip() if v is not None else "")
    if required and not s:
        raise ValidationError(f"{field} is required")
    return s or None


def _enum(v, field, allowed, default=None):
    s = (str(v).strip().lower() if v is not None else "") or default
    if s not in allowed:
        raise ValidationError(f"{field} must be one of {allowed}, got {v!r}")
    return s


def _time(v, field, required=True):
    if v in (None, ""):
        if required:
            raise ValidationError(f"{field} is required")
        return None
    try:
        return fmt_time(parse_time(v))
    except ScheduleError as e:
        raise ValidationError(f"{field}: {e}") from e


def _date(v, field, today: date | None):
    if v in (None, ""):
        return today.isoformat() if today else None
    try:
        return date.fromisoformat(str(v)).isoformat()
    except ValueError as e:
        raise ValidationError(f"{field} must be YYYY-MM-DD") from e


def _list(v):
    if v is None:
        return []
    if isinstance(v, str):
        return [x.strip() for x in v.split(",") if x.strip()]
    return [str(x).strip() for x in v if str(x).strip()]


def normalize_fact(category: str, data: dict, today: date | None = None) -> dict:
    """Validate and canonicalize one fact. Raises ValidationError."""
    today = today or date.today()
    d = dict(data or {})
    if category == "schedule":
        try:
            days = normalize_days(d.get("days") or [])
        except ScheduleError as e:
            raise ValidationError(str(e)) from e
        out = {
            "label": _str(d.get("label"), "label"),
            "kind": _enum(d.get("kind"), "kind", SCHEDULE_KINDS, "other"),
            "days": days,
            "start": _time(d.get("start"), "start"),
            "end": _time(d.get("end"), "end", required=False),
            "location": _str(d.get("location"), "location", required=False),
        }
        # optional extras: stored only when given
        extras = {
            "commute_minutes": _int(d.get("commute_minutes"), "commute_minutes", lo=0, hi=180),
            "commute_back_minutes": _int(d.get("commute_back_minutes"), "commute_back_minutes", lo=0, hi=180),
            "start_date": _date(d.get("start_date"), "start_date", None),
            "end_date": _date(d.get("end_date"), "end_date", None),
        }
        out.update({k: v for k, v in extras.items() if v})
        if out["end"] is None and out["kind"] != "free":
            raise ValidationError("end time is required for school/work/commitments")
        if out["end"] is not None and parse_time(out["end"]) <= parse_time(out["start"]) and out["end"] != "00:00":
            raise ValidationError(f"end {out['end']} is before start {out['start']}")
        return out
    if category == "sleep":
        return {"wake": _time(d.get("wake"), "wake"), "bed": _time(d.get("bed"), "bed")}
    if category == "gym":
        extras = {
            "alternate_gym": _str(d.get("alternate_gym"), "alternate_gym", required=False),
            "soccer_minutes": _int(d.get("soccer_minutes"), "soccer_minutes", lo=0, hi=240),
        }
        return {**{k: v for k, v in extras.items() if v}, **{
            "name": _str(d.get("name"), "name"),
            "location": _str(d.get("location"), "location", required=False),
            "session_minutes": _int(d.get("session_minutes"), "session_minutes", lo=10, hi=240),
            "travel_minutes": _int(d.get("travel_minutes"), "travel_minutes", lo=0, hi=120),
        }}
    if category == "income":
        return {
            "amount": _num(d.get("amount"), "amount"),
            "period": _enum(d.get("period"), "period", PERIODS, "week"),
            "source": _str(d.get("source"), "source", required=False) or "income",
        }
    if category == "expense":
        return {
            "name": _str(d.get("name"), "name"),
            "amount": _num(d.get("amount"), "amount"),
            "period": _enum(d.get("period"), "period", PERIODS, "month"),
            "category": (_str(d.get("category"), "category", required=False) or "other").lower(),
        }
    if category == "savings_goal":
        return {
            "amount": _num(d.get("amount"), "amount"),
            "period": _enum(d.get("period"), "period", PERIODS, "month"),
        }
    if category == "food":
        return {
            "item": _str(d.get("item"), "item").lower(),
            "sentiment": _enum(d.get("sentiment"), "sentiment", ["like", "dislike", "allergy"]),
        }
    if category == "cooking":
        return {
            "max_minutes": _int(d.get("max_minutes"), "max_minutes", lo=0, hi=240),
            "food_budget_per_week": _num(d.get("food_budget_per_week"), "food_budget_per_week", required=False),
        }
    if category == "goal":
        return {
            "area": _enum(d.get("area"), "area", ["health", "money", "other"], "other"),
            "text": _str(d.get("text"), "text"),
            "target": _str(d.get("target"), "target", required=False),
            "workouts_per_week": _int(d.get("workouts_per_week"), "workouts_per_week", lo=0, hi=14),
        }
    if category == "log":
        t = _enum(d.get("type"), "type", LOG_TYPES, "other")
        amount = _num(d.get("amount"), "amount", required=False)
        return {
            "type": t,
            "date": _date(d.get("date"), "date", today),
            "description": _str(d.get("description"), "description", required=False) or t.replace("_", " "),
            "amount": amount,
            "category": (_str(d.get("category"), "category", required=False) or "").lower() or None,
        }
    if category == "no_school":
        start = _date(d.get("start_date"), "start_date", None)
        if not start:
            raise ValidationError("start_date is required")
        end = _date(d.get("end_date"), "end_date", None) or start
        if end < start:
            raise ValidationError("end_date is before start_date")
        return {"label": _str(d.get("label"), "label"), "start_date": start, "end_date": end}
    if category == "note":
        return {"text": _str(d.get("text"), "text")}
    raise ValidationError(f"unknown category {category!r}")


def coerce_form_value(original, raw: str):
    """Convert a string from the edit form back to the type of the original value."""
    if isinstance(original, list):
        return _list(raw)
    if isinstance(original, bool):
        return raw.lower() in ("1", "true", "yes", "on")
    if isinstance(original, (int, float)) and raw.strip():
        return raw.strip()
    return raw.strip() or None


def summarize_fact(category: str, d: dict) -> str:
    """One-line human summary used in the profile view."""
    try:
        if category == "schedule":
            days = ", ".join(x.title() for x in d["days"])
            end = d.get("end") or "bedtime"
            where = f" @ {d['location']}" if d.get("location") else ""
            there, back = d.get("commute_minutes"), d.get("commute_back_minutes")
            if back and back != there:
                extra = f", {there or 0} min drive there, {back} min home"
            else:
                extra = f", {there} min drive each way" if there else ""
            if d.get("start_date") or d.get("end_date"):
                extra += f", {d.get('start_date') or '...'} to {d.get('end_date') or '...'}"
            return f"{d['label']} ({d['kind']}): {days} {d['start']}-{end}{where}{extra}"
        if category == "sleep":
            return f"Wake {d['wake']}, bed {d['bed']}"
        if category == "gym":
            bits = [d["name"]]
            if d.get("session_minutes"):
                bits.append(f"{d['session_minutes']} min sessions")
            if d.get("travel_minutes") is not None:
                bits.append(f"{d['travel_minutes']} min travel")
            if d.get("alternate_gym"):
                bits.append(f"alternates with {d['alternate_gym']}")
            if d.get("soccer_minutes"):
                bits.append(f"{d['soccer_minutes']} min soccer before the gym")
            return ", ".join(bits)
        if category in ("income", "expense", "savings_goal"):
            name = d.get("name") or d.get("source") or "savings"
            return f"{name}: ${d['amount']:,.2f} per {d['period']}"
        if category == "food":
            return f"{d['sentiment']}: {d['item']}"
        if category == "cooking":
            s = f"Up to {d['max_minutes']} min cooking" if d.get("max_minutes") is not None else "Cooking"
            if d.get("food_budget_per_week"):
                s += f", food budget ${d['food_budget_per_week']:,.2f}/week"
            return s
        if category == "goal":
            return f"[{d['area']}] {d['text']}" + (f" (target: {d['target']})" if d.get("target") else "")
        if category == "log":
            amt = f" ${d['amount']:,.2f}" if d.get("amount") is not None else ""
            return f"{d['date']} {d['type'].replace('_', ' ')}: {d['description']}{amt}"
        if category == "no_school":
            span = d["start_date"] if d["start_date"] == d["end_date"] else f"{d['start_date']} to {d['end_date']}"
            return f"{d['label']}: {span}"
        if category == "note":
            return d["text"]
    except (KeyError, TypeError):
        pass
    return str(d)
