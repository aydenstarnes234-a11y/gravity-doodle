"""Plan adjustment: the routine re-plans when schedule or progress changes."""
from datetime import date

from secondbrain.profile import Profile
from secondbrain.routine import plan_day, plan_week_workouts

MON, TUE, WED, SAT = date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 5)

BASE = [
    {"id": 1, "category": "schedule", "data": {"label": "School", "kind": "school", "days": ["mon", "tue", "wed", "thu", "fri"], "start": "08:00", "end": "14:45"}},
    {"id": 2, "category": "schedule", "data": {"label": "Work", "kind": "work", "days": ["tue", "thu"], "start": "17:00", "end": "22:00"}},
    {"id": 3, "category": "schedule", "data": {"label": "Free time", "kind": "free", "days": ["sat", "sun"], "start": "12:00", "end": None}},
    {"id": 4, "category": "gym", "data": {"name": "Iron Gym", "session_minutes": 60, "travel_minutes": 15}},
    {"id": 5, "category": "cooking", "data": {"max_minutes": 20, "food_budget_per_week": None}},
]


def prof(*extra):
    return Profile.from_facts(BASE + list(extra))


def log(id_, type_, d):
    return {"id": id_, "category": "log", "data": {"type": type_, "date": d.isoformat(), "description": type_, "amount": None}}


def by_kind(plan, kind):
    return [i for i in plan["items"] if i["kind"] == kind]


def test_week_spreads_workouts_on_roomy_non_adjacent_days():
    w = plan_week_workouts(prof(), MON)
    assert list(w["planned"]) == ["2026-11-30", "2026-12-02", "2026-12-04", "2026-12-06"]
    assert w["planned"]["2026-11-30"] == ("15:00", "16:30")   # after school, incl. 15 min travel each way
    assert w["planned"]["2026-12-06"] == ("13:00", "14:30")   # weekend: only after noon


def test_skipped_workout_moves_to_later_day():
    # Planned Monday; user says "I skipped the gym today" on Monday.
    w = plan_week_workouts(prof(log(10, "workout_skipped", MON)), MON)
    assert "2026-11-30" not in w["planned"]
    assert len(w["planned"]) == 4
    assert w["skipped"] == ["2026-11-30"]
    assert "skipped Monday" in w["note"]


def test_completed_workouts_reduce_remaining_target():
    w = plan_week_workouts(prof(log(10, "workout", MON), log(11, "workout", TUE)), WED)
    assert w["done"] == 2
    assert len(w["planned"]) == 2
    assert "2026-12-02" not in w["planned"] or "2026-12-03" not in w["planned"]


def test_goal_sets_workouts_per_week():
    goal = {"id": 9, "category": "goal", "data": {"area": "health", "text": "lift 3x", "target": None, "workouts_per_week": 3}}
    assert len(plan_week_workouts(prof(goal), MON)["planned"]) == 3


def test_new_shift_moves_workout_and_dinner():
    before = plan_day(prof(), WED)
    assert by_kind(before, "workout")[0]["start"] == "15:00"
    # "I picked up a Wednesday shift 3:15-9pm"
    shift = {"id": 20, "category": "schedule", "data": {"label": "Work", "kind": "work", "days": ["wed"], "start": "15:15", "end": "21:00"}}
    after = plan_day(prof(shift), WED)
    assert by_kind(after, "workout") == []           # no 90-min gap left on Wednesday
    dinner = [i for i in after["items"] if i["slot"] == "dinner"][0]
    assert "packed" in dinner["label"].lower()
    assert "2026-12-02" not in plan_week_workouts(prof(shift), MON)["planned"]


def test_plan_has_reasons_and_no_overlaps():
    for d in (MON, TUE, WED, SAT):
        plan = plan_day(prof(), d)
        own = [i for i in plan["items"] if i["kind"] in ("workout", "meal", "wind_down")]
        assert all(i["reason"] for i in own)
        movable = [i for i in plan["items"] if i["kind"] in ("workout", "wind_down") or i["slot"] in ("breakfast",)]
        busy = [i for i in plan["items"] if i["kind"] in ("school", "work")]
        for a in movable:
            for b in busy:
                assert not (a["start"] < b["end"] and b["start"] < a["end"]), (d, a, b)


def test_lunch_packed_on_school_days_and_dinner_before_shift():
    plan = plan_day(prof(), TUE)
    lunch = [i for i in plan["items"] if i["slot"] == "lunch"][0]
    assert lunch["label"] == "Lunch (packed)"
    assert len([i for i in plan["items"] if i["slot"] == "dinner"]) == 1


def test_wake_and_bed_change_shifts_breakfast_and_wind_down():
    sleep = {"id": 30, "category": "sleep", "data": {"wake": "06:00", "bed": "22:00"}}
    plan = plan_day(prof(sleep), WED)
    assert [i for i in plan["items"] if i["slot"] == "breakfast"][0]["start"] == "06:15"
    wd = by_kind(plan, "wind_down")[0]
    assert (wd["start"], wd["end"]) == ("21:15", "22:00")
