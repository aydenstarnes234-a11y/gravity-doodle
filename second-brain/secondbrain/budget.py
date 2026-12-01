"""Budget math. Deterministic and tested; the AI never does arithmetic for you."""
from __future__ import annotations

from datetime import date, timedelta

PER_MONTH = {"week": 52 / 12, "biweek": 26 / 12, "month": 1.0, "year": 1 / 12}
WEEKS_PER_MONTH = 52 / 12


def monthly(amount: float, period: str) -> float:
    return amount * PER_MONTH[period]


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def summarize(income: list[dict], expenses: list[dict], savings_goal: dict | None,
              logs: list[dict], today: date, food_budget_per_week: float | None = None) -> dict:
    """All inputs are fact `data` dicts. Returns numbers rounded to cents plus flags."""
    monthly_income = sum(monthly(i["amount"], i["period"]) for i in income)
    monthly_fixed = sum(monthly(e["amount"], e["period"]) for e in expenses)
    monthly_savings = monthly(savings_goal["amount"], savings_goal["period"]) if savings_goal else 0.0
    monthly_free = monthly_income - monthly_fixed - monthly_savings
    weekly_allowance = max(monthly_free, 0.0) / WEEKS_PER_MONTH

    ws = week_start(today)
    week_logs = [l for l in logs if ws.isoformat() <= l.get("date", "") <= today.isoformat()]
    spends = [l for l in week_logs if l["type"] == "spend" and l.get("amount") is not None]
    week_spent = sum(l["amount"] for l in spends)
    unpriced = [l for l in week_logs if l["type"] == "spend" and l.get("amount") is None]
    food_spent = sum(l["amount"] for l in spends if (l.get("category") or "") in ("food", "takeout", "groceries", "eating out"))
    days_elapsed = (today - ws).days + 1
    pace_limit = weekly_allowance * days_elapsed / 7

    flags = []
    if not income:
        flags.append("No income recorded yet - tell me what you earn so I can budget.")
    if monthly_free < 0:
        flags.append(f"Your plan is short ${-monthly_free:,.2f}/month: fixed costs + savings goal exceed income.")
    if week_spent > weekly_allowance and income:
        flags.append(f"Over budget this week: spent ${week_spent:,.2f} of a ${weekly_allowance:,.2f} allowance.")
    elif week_spent > pace_limit and income:
        flags.append(f"Ahead of pace: ${week_spent:,.2f} spent by day {days_elapsed}; on-pace is ${pace_limit:,.2f}.")
    if food_budget_per_week and food_spent > food_budget_per_week:
        flags.append(f"Food spending ${food_spent:,.2f} is over your ${food_budget_per_week:,.2f}/week food budget.")
    if unpriced:
        flags.append(f"{len(unpriced)} purchase(s) this week have no amount - tell me roughly what they cost.")

    r = lambda x: round(x + 0.0, 2)  # noqa: E731
    return {
        "monthly_income": r(monthly_income),
        "monthly_fixed": r(monthly_fixed),
        "monthly_savings_goal": r(monthly_savings),
        "monthly_free": r(monthly_free),
        "weekly_allowance": r(weekly_allowance),
        "week_spent": r(week_spent),
        "week_remaining": r(weekly_allowance - week_spent),
        "pace_limit": r(pace_limit),
        "food_spent_week": r(food_spent),
        "food_budget_per_week": food_budget_per_week,
        "days_elapsed": days_elapsed,
        "savings_rate": r(monthly_savings / monthly_income * 100) if monthly_income else 0.0,
        "flags": flags,
    }


def fallback_money_move(s: dict) -> str:
    """Rule-based money move, used when the AI is unavailable."""
    if s["monthly_income"] == 0:
        return "Tell me your income (amount and how often) so I can build your budget."
    if s["monthly_free"] < 0:
        return f"Cut or renegotiate one fixed cost, or lower the savings goal by ${-s['monthly_free']:,.0f}/month, so the plan balances."
    if s["week_spent"] > s["weekly_allowance"]:
        return "No-spend day today: eat what's at home and skip all non-essential purchases."
    if s["week_spent"] > s["pace_limit"]:
        return f"Keep today's spending under ${max(s['week_remaining'], 0) / max(8 - s['days_elapsed'], 1):,.0f} to finish the week on budget."
    if s["monthly_savings_goal"] > 0:
        return f"Move ${s['monthly_savings_goal'] / WEEKS_PER_MONTH:,.0f} to savings now, before you can spend it."
    return f"Set a savings goal: even ${s['monthly_free'] * 0.2:,.0f}/month (20% of your free cash) adds up fast."
