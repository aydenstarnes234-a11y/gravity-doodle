"""Daily brief = deterministic plan (timeline, gaps, routine, money math)
+ one AI call for the judgment parts (meals with recipes, priorities, money move).
"""
from __future__ import annotations

import json
from datetime import date, timedelta

from .ai import AIError, AIProvider, AIUnavailable
from .budget import fallback_money_move, summarize
from .db import DB
from .profile import Profile
from .routine import plan_day
from .schedule import DAY_NAMES, DAYS, parse_time, weekly_conflicts

_S = {"type": "string"}
MEAL_SCHEMA = {
    "type": "object",
    "properties": {
        "slot": {"type": "string", "enum": ["breakfast", "lunch", "dinner"]},
        "name": _S,
        "minutes": {"type": "integer"},
        "est_cost": {"type": "number"},
        "ingredients": {"type": "array", "items": _S},
        "steps": {"type": "array", "items": _S},
        "why": _S,
    },
    "required": ["slot", "name", "minutes", "est_cost", "ingredients", "steps", "why"],
    "additionalProperties": False,
}
BRIEF_SCHEMA = {
    "type": "object",
    "properties": {
        "headline": _S,
        "priorities": {"type": "array", "items": _S},
        "money_move": _S,
        "meals": {"type": "array", "items": MEAL_SCHEMA},
    },
    "required": ["headline", "priorities", "money_move", "meals"],
    "additionalProperties": False,
}

SYSTEM = """You are a sharp, encouraging personal planner. The person's 3-month goal: be the healthiest and richest they've been.
You get today's already-computed timeline and numbers. Do not change times or recompute money; use them.

Return:
- headline: one sentence framing today.
- priorities: exactly 3 short, concrete actions for today, most important first, tied to their goals and today's real gaps.
- money_move: ONE concrete money action for today, with a dollar amount where it makes sense, based on the budget numbers and flags.
- meals: breakfast, lunch, dinner (one each, matching the slots in the timeline). Use foods they like; NEVER use disliked or allergy
  foods (or dishes built on them). Cooking time must be within their limit (a packed meal is made the night before or in the morning).
  Keep cost realistic and within the daily food budget if one is given. steps: 2-5 short steps. why: one line (protein, cost, timing).
Be specific and brief. No emojis."""


def _brief_payload(p: Profile, plan: dict, money: dict, today: date) -> dict:
    """Exactly what is sent to the AI for the brief. Locations, gym name, notes and raw messages are NOT included."""
    recent = [l for l in p.logs if l.get("date", "") >= (today - timedelta(days=7)).isoformat()]
    daily_food = round(p.food_budget_per_week / 7, 2) if p.food_budget_per_week else None
    return {
        "today": f"{today.isoformat()} ({plan['weekday']})",
        "timeline": [{k: i[k] for k in ("start", "end", "kind", "label", "slot")} for i in plan["items"]],
        "open_gaps": plan["open_gaps"],
        "workouts_this_week": plan["week"]["note"],
        "goals": [{k: g[k] for k in ("area", "text", "target")} for g in p.goals],
        "foods_liked": p.likes,
        "foods_disliked_or_allergic": p.dislikes,
        "max_cook_minutes": p.cook_minutes,
        "daily_food_budget": daily_food,
        "budget": {k: money[k] for k in ("monthly_income", "monthly_fixed", "monthly_savings_goal", "monthly_free",
                                         "weekly_allowance", "week_spent", "week_remaining", "days_elapsed", "flags")},
        "last_7_days": [{k: l.get(k) for k in ("date", "type", "description", "amount")} for l in recent],
    }


def check_meals(meals: list[dict], dislikes: list[str], max_minutes: int) -> tuple[list[dict], list[str]]:
    """Drop any meal that uses a disliked/allergy food; flag ones over the cook limit."""
    kept, warnings = [], []
    for m in meals:
        text = " ".join([m.get("name", "")] + list(m.get("ingredients", []))).lower()
        bad = [d for d in dislikes if d.lower().rstrip("s") in text]
        if bad:
            warnings.append(f"Dropped '{m.get('name')}' - it uses {', '.join(bad)}.")
            continue
        if m.get("minutes", 0) > max_minutes:
            m = {**m, "why": f"{m.get('why', '')} (Takes {m['minutes']} min - over your {max_minutes}-min limit; prep ahead.)".strip()}
        kept.append(m)
    return kept, warnings


def fallback_priorities(plan: dict, money: dict, conflicts: list) -> list[str]:
    out = []
    if conflicts:
        out.append("Fix the schedule conflict below - tell me which one is right.")
    w = [i for i in plan["items"] if i["kind"] == "workout"]
    if w:
        out.append(f"Leave for the gym at {w[0]['start']} - it's planned around today's schedule.")
    else:
        out.append("Recovery day: get 8,000+ steps and protein at every meal.")
    if money["flags"]:
        out.append(money["flags"][0])
    gaps = sorted(plan["open_gaps"], key=lambda g: parse_time(g[0]) - parse_time(g[1]))  # longest first
    if gaps:
        out.append(f"Use {gaps[0][0]}-{gaps[0][1]} (your longest open block) for your most important task.")
    out.append("Prep tomorrow's packed lunch tonight.")
    return out[:3]


def build_brief(db: DB, provider: AIProvider, today: date | None = None, force: bool = False) -> dict:
    today = today or date.today()
    p = Profile.from_facts(db.facts())
    plan = plan_day(p, today)
    money = summarize(p.income, p.expenses, p.savings_goal, p.logs, today, p.food_budget_per_week)
    conflicts = [
        f"{DAY_NAMES[d]}: {a.label} ({a.start // 60:02d}:{a.start % 60:02d}-{a.end // 60:02d}:{a.end % 60:02d}) "
        f"overlaps {b.label} ({b.start // 60:02d}:{b.start % 60:02d}-{b.end // 60:02d}:{b.end % 60:02d})"
        for d, a, b in weekly_conflicts(p.schedule)
    ]
    today_conflicts = [c for c in conflicts if c.startswith(DAY_NAMES[DAYS[today.weekday()]])]

    yesterday = (today - timedelta(days=1)).isoformat()
    progress = {
        "yesterday": [l for l in p.logs if l.get("date") == yesterday],
        "today": [l for l in p.logs if l.get("date") == today.isoformat()],
        "workouts": plan["week"]["note"],
        "week_spent": money["week_spent"],
    }

    brief = {
        "date": today.isoformat(), "weekday": plan["weekday"], "plan": plan, "money": money,
        "conflicts": conflicts, "today_conflicts": today_conflicts, "progress": progress,
        "missing": _missing(p), "ai": None, "ai_error": None, "meal_warnings": [],
    }

    h = db.profile_hash()
    cached = db.get_brief(today)
    if cached and cached["profile_hash"] == h and not force:
        ai = cached["ai"]
    else:
        payload = _brief_payload(p, plan, money, today)
        try:
            ai = provider.generate_json(task="brief", system=SYSTEM, user=json.dumps(payload, indent=1), schema=BRIEF_SCHEMA)
            db.save_brief(today, h, ai)
        except AIUnavailable as e:
            ai, brief["ai_error"] = None, str(e)
        except AIError as e:
            ai, brief["ai_error"] = (cached or {}).get("ai"), f"{e} (showing last saved brief if any)"

    if ai:
        meals, warnings = check_meals(ai.get("meals", []), p.dislikes, p.cook_minutes)
        brief["ai"] = {**ai, "meals": meals}
        brief["meal_warnings"] = warnings
        brief["priorities"] = ai.get("priorities", [])[:3]
        brief["money_move"] = ai.get("money_move")
        brief["headline"] = ai.get("headline")
    else:
        brief["priorities"] = fallback_priorities(plan, money, today_conflicts)
        brief["money_move"] = fallback_money_move(money)
        brief["headline"] = None

    # attach meal suggestions to the timeline slots
    by_slot = {m["slot"]: m for m in (brief["ai"] or {}).get("meals", [])}
    for item in plan["items"]:
        if item.get("slot") in by_slot:
            item["meal"] = by_slot[item["slot"]]
    return brief


def _missing(p: Profile) -> list[str]:
    """Essential gaps in the profile, phrased as things to tell the app."""
    out = []
    if not p.schedule:
        out.append("your weekly schedule (school/work hours)")
    if not p.income:
        out.append("your income")
    if not p.likes:
        out.append("foods you like")
    if not p.goals:
        out.append("your health and money goals")
    if not p.savings_goal:
        out.append("how much you want to save each week or month")
    if not p.sleep:
        out.append("when you wake up and go to bed (using 7am / 11pm for now)")
    return out
