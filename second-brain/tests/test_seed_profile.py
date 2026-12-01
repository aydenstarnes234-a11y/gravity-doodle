"""The seed profile: school calendar, shift days and drive time show up in the plan."""
from datetime import date

import pytest

from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.brief import build_brief
from secondbrain.dashboard import week_schedule
from secondbrain.db import DB
from secondbrain.models import normalize_fact
from secondbrain.profile import Profile
from secondbrain.routine import plan_day
from secondbrain.seed import seed


@pytest.fixture(scope="module")
def p():
    db = DB(":memory:")
    seed(db)
    return Profile.from_facts(db.facts())


def items(p, d, kind=None, label=None):
    out = plan_day(p, d)["items"]
    return [i for i in out if (kind is None or i["kind"] == kind) and (label is None or i["label"] == label)]


def test_seed_facts_pass_validation():
    db = DB(":memory:")
    seed(db)
    for f in db.facts():
        assert normalize_fact(f["category"], f["data"]) is not None


# ---- school calendar
@pytest.mark.parametrize("d", [
    date(2026, 8, 4),     # day before the first day
    date(2026, 9, 7),     # Labor Day
    date(2026, 9, 8),     # PL day
    date(2026, 10, 12),   # Fall Break (Monday)
    date(2026, 11, 25),   # Thanksgiving Break
    date(2026, 12, 23),   # Winter Break
    date(2027, 1, 1),     # Winter Break, last day
    date(2027, 1, 4),     # In-service
    date(2027, 1, 18),    # MLK Day
    date(2027, 2, 15),    # February Winter Break
    date(2027, 4, 7),     # Spring Break
    date(2027, 5, 24),    # In-service (after the last day)
])
def test_no_school_days(p, d):
    assert items(p, d, kind="school") == []
    assert not [i for i in items(p, d, kind="commute") if "school" in i["label"]]


@pytest.mark.parametrize("d", [
    date(2026, 8, 5),     # first day of school
    date(2026, 9, 9),     # back after Labor Day + PL day
    date(2026, 12, 18),   # end of 1st semester
    date(2027, 1, 5),     # 2nd semester begins
    date(2027, 5, 21),    # last day of school
])
def test_school_days(p, d):
    school = items(p, d, kind="school")
    assert [(s["start"], s["end"]) for s in school] == [("07:30", "12:45")]


# ---- shift days
WEEK = {  # a normal school week: Mon Nov 30 - Sun Dec 6, 2026
    date(2026, 11, 30): None, date(2026, 12, 1): ("17:00", "22:45"), date(2026, 12, 2): None,
    date(2026, 12, 3): None, date(2026, 12, 4): ("16:00", "22:45"), date(2026, 12, 5): ("16:00", "22:45"),
    date(2026, 12, 6): ("15:00", "22:45"),
}


@pytest.mark.parametrize("d,shift", WEEK.items())
def test_shift_days(p, d, shift):
    work = items(p, d, kind="work")
    assert [(w["start"], w["end"]) for w in work] == ([shift] if shift else [])


def test_week_chart_shows_shifts_and_school(p):
    rows = week_schedule(p, date(2026, 12, 1))["rows"]
    labels = {r["day"]: {s["label"] for s in r["segments"]} for r in rows}
    assert "Work" in labels["Tue"] and "Work" in labels["Sun"] and "Work" not in labels["Mon"]
    assert "School" in labels["Fri"] and "School" not in labels["Sat"]
    holiday = {s["label"] for r in week_schedule(p, date(2026, 11, 25))["rows"] for s in r["segments"]}
    assert "School" not in holiday


# ---- drive time
def test_drive_to_school_means_leaving_at_seven(p):
    d = date(2026, 12, 2)
    drives = items(p, d, kind="commute")
    assert ("07:00", "07:30", "Drive to school") in [(i["start"], i["end"], i["label"]) for i in drives]
    assert ("12:45", "13:15", "Drive home") in [(i["start"], i["end"], i["label"]) for i in drives]
    breakfast = [i for i in plan_day(p, d)["items"] if i["slot"] == "breakfast"][0]
    assert breakfast["end"] <= "07:00"
    lunch = [i for i in plan_day(p, d)["items"] if i["slot"] == "lunch"][0]
    assert lunch["start"] >= "13:15"                          # after getting home, not at school


def test_drive_to_work_and_home_at_1115(p):
    d = date(2026, 12, 1)
    drives = [(i["start"], i["end"], i["label"]) for i in items(p, d, kind="commute")]
    assert ("16:30", "17:00", "Drive to work") in drives
    assert ("22:45", "23:15", "Drive home") in drives
    wind = items(p, d, kind="wind_down")[0]
    assert (wind["start"], wind["end"]) == ("23:15", "23:45")
    assert "Home at 11:15pm" in wind["reason"]


def test_pre_work_time_split_into_soccer_and_alternating_gyms(p):
    for d in (date(2026, 12, 5), date(2026, 12, 6)):        # Sat/Sun: before 4pm / 3pm shifts
        acts = items(p, d, kind="workout")
        assert acts[0]["label"] == "Soccer"
        assert "Workout at" in acts[1]["label"]
        drive = [i for i in items(p, d, kind="commute") if i["label"] == "Drive to work"][0]
        assert acts[1]["end"] <= drive["start"]               # done before leaving for work
    sat = items(p, date(2026, 12, 5), kind="workout")[1]["label"]
    sun = items(p, date(2026, 12, 6), kind="workout")[1]["label"]
    assert {sat.split(" (")[0], sun.split(" (")[0]} == {"Workout at YMCA", "Workout at HotWorx"}


def test_brief_uses_goals_and_keeps_private_notes_local(p):
    db = DB(":memory:")
    seed(db)
    prov = FixtureProvider({"brief": {"headline": "h", "priorities": ["a", "b", "c"], "money_move": "m", "meals": []}})
    b = build_brief(db, prov, date(2026, 12, 1))
    sent = prov.calls[0]["user"]
    assert "Quit smoking" in sent and "Stop spending money" in sent
    assert "Drive to work" in sent and '"monthly_income": 2140.67' in sent
    assert "Reid Henninger" not in sent and "Richmond Hill" not in sent   # notes/locations never sent with the brief
    assert any("save" in m for m in b["missing"])                          # savings goal still to set


def test_shorter_drive_home_from_school():
    """'It only takes 10 minutes to get from school to home': leave at 7:00, home at 12:55."""
    db = DB(":memory:")
    seed(db)
    school = next(f for f in db.facts("schedule") if f["data"]["kind"] == "school")
    data = normalize_fact("schedule", {**school["data"], "commute_back_minutes": 10})
    db.update_fact(school["id"], data)
    p = Profile.from_facts(db.facts())
    drives = [(i["start"], i["end"], i["label"]) for i in items(p, date(2026, 12, 2), kind="commute")]
    assert ("07:00", "07:30", "Drive to school") in drives
    assert ("12:45", "12:55", "Drive home") in drives
    lunch = [i for i in plan_day(p, date(2026, 12, 2))["items"] if i["slot"] == "lunch"][0]
    assert lunch["start"] == "12:55"
    assert "30 min drive there, 10 min home" in __import__("secondbrain.models", fromlist=["x"]).summarize_fact("schedule", data)
