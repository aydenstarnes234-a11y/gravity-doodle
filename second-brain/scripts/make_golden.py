"""Write reference outputs from the Python planner for the TypeScript port's tests, and the seed
profile as JSON for the Claude-page version.

Run from second-brain/:  python scripts/make_golden.py
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from secondbrain.budget import summarize  # noqa: E402
from secondbrain.dashboard import daily_spending, kpis, week_schedule  # noqa: E402
from secondbrain.db import DB  # noqa: E402
from secondbrain.models import normalize_fact, summarize_fact  # noqa: E402
from secondbrain.profile import Profile  # noqa: E402
from secondbrain.routine import plan_day, plan_week_workouts  # noqa: E402
from secondbrain.seed import NO_SCHOOL, SEED_FACTS, seed  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "web" / "src" / "engine" / "golden.json"


def facts_of(db):
    return [{"id": f["id"], "category": f["category"], "data": f["data"], "origin": f["origin"],
             "source_message_id": f["source_message_id"]} for f in db.facts()]


def scenario(name, db, dates):
    p = Profile.from_facts(db.facts())
    out = {"name": name, "facts": facts_of(db), "days": {}}
    for d in dates:
        money = summarize(p.income, p.expenses, p.savings_goal, p.logs, d, p.food_budget_per_week)
        week = plan_week_workouts(p, d)
        out["days"][d.isoformat()] = {
            "plan": plan_day(p, d),
            "money": money,
            "week": week_schedule(p, d),
            "spend": daily_spending(p, d, money["weekly_allowance"]),
            "kpi": kpis(money, week),
        }
    return out


def main():
    week = [date(2026, 11, 30) + timedelta(days=i) for i in range(7)]
    extra = [date(2026, 8, 4), date(2026, 8, 5), date(2026, 9, 7), date(2026, 11, 25), date(2026, 12, 22), date(2027, 5, 21)]

    a = DB(":memory:")
    seed(a)

    b = DB(":memory:")
    seed(b)
    for data in [
        {"type": "workout", "date": "2026-11-30", "description": "Leg day", "amount": None, "category": None},
        {"type": "workout_skipped", "date": "2026-12-01", "description": "Skipped", "amount": None, "category": None},
        {"type": "spend", "date": "2026-11-30", "description": "Takeout", "amount": 18.5, "category": "takeout"},
        {"type": "spend", "date": "2026-12-01", "description": "Gas", "amount": 61.25, "category": "transport"},
        {"type": "spend", "date": "2026-12-02", "description": "Snack", "amount": None, "category": "food"},
    ]:
        b.add_fact("log", data)
    b.add_fact("savings_goal", {"amount": 100.0, "period": "week"})
    b.add_fact("food", {"item": "chicken", "sentiment": "like"})
    b.add_fact("cooking", {"max_minutes": 20, "food_budget_per_week": 40.0})
    b.add_fact("schedule", {"label": "Dentist", "kind": "commitment", "days": ["wed"], "start": "14:00", "end": "15:00", "location": None})
    b.add_fact("sleep", {"wake": "06:30", "bed": "23:00"})
    school = next(f for f in b.facts("schedule") if f["data"]["kind"] == "school")
    b.update_fact(school["id"], {**school["data"], "commute_back_minutes": 10})

    cases = [
        ("schedule", {"label": "Work", "kind": "WORK", "days": "Tue/Thu", "start": "5pm", "end": "10:45pm", "commute_minutes": "30"}),
        ("schedule", {"label": "Free", "kind": "free", "days": ["weekends"], "start": "noon"}),
        ("schedule", {"label": "School", "kind": "school", "days": "weekdays", "start": "7:30", "end": "12:45",
                      "commute_minutes": 30, "commute_back_minutes": "10"}),
        ("schedule", {"label": "X", "kind": "work", "days": ["mon"], "start": "17:00", "end": "09:00"}),
        ("schedule", {"label": "X", "kind": "work", "days": ["funday"], "start": "17:00", "end": "18:00"}),
        ("gym", {"name": "YMCA", "alternate_gym": "HotWorx", "soccer_minutes": 60}),
        ("income", {"amount": "$1,200", "period": "month"}),
        ("income", {"amount": -5}),
        ("expense", {"name": "Car", "amount": 215.85, "period": "week", "category": "Transport"}),
        ("food", {"item": "Mushrooms", "sentiment": "DISLIKE"}),
        ("log", {"type": "spend", "description": "Lunch", "amount": "14", "category": "Food"}),
        ("log", {"type": "spend", "date": "2026-02-30"}),
        ("no_school", {"label": "Break", "start_date": "2026-12-21"}),
        ("no_school", {"label": "Bad", "start_date": "2026-12-21", "end_date": "2026-12-01"}),
        ("sleep", {"wake": "6:15am", "bed": "11:45 pm"}),
        ("goal", {"text": "Quit smoking", "area": "health", "workouts_per_week": "4"}),
        ("note", {"text": "  hi  "}),
        ("bogus", {}),
    ]
    validation = []
    for cat, data in cases:
        try:
            out = normalize_fact(cat, data, date(2026, 12, 1))
            validation.append({"category": cat, "input": data, "ok": out, "summary": summarize_fact(cat, out)})
        except ValueError as e:
            validation.append({"category": cat, "input": data, "error": str(e)})

    golden = {"today": "2026-12-01", "scenarios": [scenario("seed", a, week + extra), scenario("with-logs", b, week)],
              "validation": validation}
    OUT.write_text(json.dumps(golden, indent=1, default=list))
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")
    seed_out = OUT.parent / "seed.json"
    seed_out.write_text(json.dumps({
        "facts": [{"category": c, "data": d} for c, d in SEED_FACTS],
        "no_school": [{"label": l, "start_date": s, "end_date": e} for l, s, e in NO_SCHOOL],
    }, indent=1))
    print(f"wrote {seed_out}")


if __name__ == "__main__":
    main()
