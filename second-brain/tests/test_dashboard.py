from datetime import date

from secondbrain.budget import summarize
from secondbrain.dashboard import daily_spending, kpis, week_schedule
from secondbrain.db import DB
from secondbrain.profile import Profile
from secondbrain.routine import plan_week_workouts
from tests.example_profile import seed

TUE = date(2026, 12, 1)


def profile():
    db = DB(":memory:")
    seed(db, TUE)
    return Profile.from_facts(db.facts())


def test_week_schedule_rows_and_positions():
    w = week_schedule(profile(), TUE)
    assert [r["day"] for r in w["rows"]] == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    assert [r["is_today"] for r in w["rows"]].index(True) == 1
    assert w["rows"][0]["workout_status"] == "skipped"          # seed: skipped the gym yesterday
    tue = {s["label"]: s for s in w["rows"][1]["segments"]}
    # 08:00 in a 06:00-24:00 window = 2/18 of the width
    assert abs(tue["School"]["left"] - 11.111) < 0.01
    assert tue["Work"]["series"] == "work"
    assert [l["series"] for l in w["legend"]] == ["school", "work", "workout"]  # fixed order, only present series


def test_daily_spending_and_limit():
    p = profile()
    s = daily_spending(p, TUE, weekly_allowance=70.0)
    mon = s["days"][0]
    assert mon["amount"] == 18.5 and mon["over"]                # $18.50 > $10/day
    assert s["daily_limit"] == 10.0
    assert all(d["future"] for d in s["days"][2:])
    assert 0 < s["limit_pos"] < mon["height"] <= 100


def test_kpis():
    p = profile()
    money = summarize(p.income, p.expenses, p.savings_goal, p.logs, TUE, p.food_budget_per_week)
    k = kpis(money, plan_week_workouts(p, TUE))
    assert k["spent"] == 18.5 and k["workouts_done"] == 0 and k["workouts_target"] == 4
    assert k["spend_level"] == "ok" and 0 < k["spent_pct"] < 100
    over = dict(money, week_spent=money["weekly_allowance"] + 1)
    assert kpis(over, plan_week_workouts(p, TUE))["spend_level"] == "critical"
