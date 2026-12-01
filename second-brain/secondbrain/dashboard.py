"""Data for the dashboard charts. Pure functions over the profile; no AI."""
from __future__ import annotations

from datetime import date, timedelta

from .budget import week_start
from .profile import Profile
from .routine import plan_week_workouts
from .schedule import DAY_NAMES, DAYS, blocks_for_day, fmt_12h, parse_time

# Visible window of the week chart
VIEW_START, VIEW_END = 6 * 60, 24 * 60

# Series in fixed categorical order (colors are assigned by this order in CSS, never cycled)
SERIES = [
    ("school", "School"),
    ("work", "Work"),
    ("workout", "Workout"),
    ("other", "Other commitments"),
    ("commute", "Driving"),
]
_KIND_TO_SERIES = {"school": "school", "work": "work", "commitment": "other", "other": "other", "commute": "commute"}


def _pct(minutes: int) -> float:
    m = min(max(minutes, VIEW_START), VIEW_END)
    return round((m - VIEW_START) / (VIEW_END - VIEW_START) * 100, 3)


def week_schedule(p: Profile, today: date) -> dict:
    ws = week_start(today)
    week = plan_week_workouts(p, today)
    done = {l["date"] for l in p.logs if l["type"] == "workout"}
    skipped = {l["date"] for l in p.logs if l["type"] == "workout_skipped"}
    bed = parse_time(p.bed)
    rows = []
    for i in range(7):
        d = ws + timedelta(days=i)
        segs = []
        for b in blocks_for_day(p.schedule, DAYS[i], bed, on=d, no_school=p.no_school):
            if b.busy:
                segs.append((_KIND_TO_SERIES.get(b.kind, "other"), b.label, b.start, b.end))
        planned = week["planned"].get(d.isoformat())
        if planned:
            a, b_ = parse_time(planned[0]), parse_time(planned[1])
            label = "Soccer + gym" if p.soccer_minutes and b_ - a >= p.soccer_minutes + p.session_minutes else "Gym"
            segs.append(("workout", label, a, b_))
        iso = d.isoformat()
        status = "done" if iso in done else "skipped" if iso in skipped else "planned" if planned else ""
        rows.append({
            "date": iso,
            "day": DAY_NAMES[DAYS[i]][:3],
            "is_today": d == today,
            "workout_status": status,
            "segments": [{
                "series": s, "label": label,
                "time": f"{fmt_12h(a)}-{fmt_12h(b)}",
                "left": _pct(a), "width": max(_pct(b) - _pct(a), 0.4),
            } for s, label, a, b in sorted(segs, key=lambda x: x[2]) if b > VIEW_START],
        })
    ticks = [{"label": fmt_12h(h * 60), "left": _pct(h * 60)} for h in range(6, 25, 3)]
    present = {seg["series"] for r in rows for seg in r["segments"]}
    legend = [{"series": k, "label": v} for k, v in SERIES if k in present]
    return {"rows": rows, "ticks": ticks, "legend": legend, "note": week["note"]}


def daily_spending(p: Profile, today: date, weekly_allowance: float) -> dict:
    ws = week_start(today)
    days = []
    for i in range(7):
        d = ws + timedelta(days=i)
        total = sum(l["amount"] for l in p.logs
                    if l["type"] == "spend" and l.get("amount") is not None and l.get("date") == d.isoformat())
        days.append({"day": DAY_NAMES[DAYS[i]][:3], "date": d.isoformat(), "amount": round(total, 2),
                     "future": d > today, "is_today": d == today})
    daily_limit = round(weekly_allowance / 7, 2)
    top = max([x["amount"] for x in days] + [daily_limit, 1.0])
    scale = top * 1.15
    for x in days:
        x["height"] = round(x["amount"] / scale * 100, 2)
        x["over"] = x["amount"] > daily_limit > 0
    return {"days": days, "daily_limit": daily_limit, "limit_pos": round(daily_limit / scale * 100, 2),
            "max_label": round(scale)}


def kpis(money: dict, week_note: dict) -> dict:
    """Headline numbers + meter fills (0-100) and severity."""
    allowance = money["weekly_allowance"]
    spent_pct = (money["week_spent"] / allowance * 100) if allowance else (100.0 if money["week_spent"] else 0.0)
    spend_level = "critical" if spent_pct > 100 else "warning" if money["week_spent"] > money["pace_limit"] else "ok"
    target, done = week_note["target"], week_note["done"]
    return {
        "spent": money["week_spent"], "allowance": allowance, "spent_pct": round(min(spent_pct, 100), 1),
        "spend_level": spend_level,
        "workouts_done": done, "workouts_target": target,
        "workouts_pct": round(min(done / target * 100, 100), 1) if target else 0,
        "workouts_left": len(week_note["planned"]),
        "free_month": money["monthly_free"], "savings_month": money["monthly_savings_goal"],
        "savings_rate": money["savings_rate"],
    }
