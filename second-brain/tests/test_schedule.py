import pytest

from secondbrain.models import ValidationError, normalize_fact
from secondbrain.schedule import (Block, ScheduleError, blocks_for_day, find_conflicts, free_gaps,
                                  normalize_days, parse_time, weekly_conflicts)


@pytest.mark.parametrize("raw,expected", [
    ("14:45", 14 * 60 + 45), ("2:45pm", 14 * 60 + 45), ("2:45 PM", 14 * 60 + 45),
    ("5pm", 17 * 60), ("10 p.m.", 22 * 60), ("12am", 0), ("12pm", 12 * 60),
    ("noon", 720), ("midnight", 0), ("7", 7 * 60), ("07:30", 450),
])
def test_parse_time(raw, expected):
    assert parse_time(raw) == expected


@pytest.mark.parametrize("raw", ["25:00", "13pm", "lunchtime", "5:75", ""])
def test_parse_time_rejects_garbage(raw):
    with pytest.raises(ScheduleError):
        parse_time(raw)


@pytest.mark.parametrize("raw,expected", [
    (["Tue", "Thu"], ["tue", "thu"]),
    ("Tue/Thu", ["tue", "thu"]),
    ("tuesdays and thursdays", ["tue", "thu"]),
    (["weekdays"], ["mon", "tue", "wed", "thu", "fri"]),
    (["weekends"], ["sat", "sun"]),
    (["Mon-Wed"], ["mon", "tue", "wed"]),
    (["fri-mon"], ["mon", "fri", "sat", "sun"]),
    (["daily"], ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]),
])
def test_normalize_days(raw, expected):
    assert normalize_days(raw) == expected


def test_normalize_schedule_fact_from_loose_input():
    f = normalize_fact("schedule", {"label": "Work", "kind": "WORK", "days": "Tue/Thu", "start": "5pm", "end": "10pm"})
    assert f == {"label": "Work", "kind": "work", "days": ["tue", "thu"], "start": "17:00", "end": "22:00", "location": None}


def test_schedule_fact_rejects_end_before_start():
    with pytest.raises(ValidationError):
        normalize_fact("schedule", {"label": "Work", "kind": "work", "days": ["mon"], "start": "17:00", "end": "09:00"})


def test_schedule_fact_requires_end_unless_free():
    with pytest.raises(ValidationError):
        normalize_fact("schedule", {"label": "Work", "kind": "work", "days": ["mon"], "start": "17:00"})
    ok = normalize_fact("schedule", {"label": "Free", "kind": "free", "days": ["weekends"], "start": "noon"})
    assert ok["end"] is None and ok["days"] == ["sat", "sun"]


SCHED = [
    {"id": 1, "data": {"label": "School", "kind": "school", "days": ["mon", "tue", "wed", "thu", "fri"], "start": "08:00", "end": "14:45"}},
    {"id": 2, "data": {"label": "Work", "kind": "work", "days": ["tue", "thu"], "start": "17:00", "end": "22:00"}},
    {"id": 3, "data": {"label": "Free time", "kind": "free", "days": ["sat", "sun"], "start": "12:00", "end": None}},
]


def test_blocks_for_day_expands_recurring_blocks():
    tue = blocks_for_day(SCHED, "tue")
    assert [(b.label, b.start, b.end) for b in tue] == [("School", 480, 885), ("Work", 1020, 1320)]
    assert [b.label for b in blocks_for_day(SCHED, "wed")] == ["School"]
    sat = blocks_for_day(SCHED, "sat", day_end=23 * 60)
    assert sat[0].kind == "free" and sat[0].end == 23 * 60


def test_no_conflicts_in_clean_schedule():
    assert weekly_conflicts(SCHED) == []


def test_detects_overlap_conflict():
    sched = SCHED + [{"id": 4, "data": {"label": "Dentist", "kind": "commitment", "days": ["tue"], "start": "14:00", "end": "15:00"}}]
    conflicts = weekly_conflicts(sched)
    assert len(conflicts) == 1
    day, a, b = conflicts[0]
    assert day == "tue" and {a.label, b.label} == {"School", "Dentist"}


def test_back_to_back_is_not_a_conflict():
    blocks = [Block("A", "work", 600, 700), Block("B", "work", 700, 800)]
    assert find_conflicts(blocks) == []


def test_free_windows_ignore_overlap_check():
    blocks = [Block("Free", "free", 600, 900), Block("Work", "work", 700, 800)]
    assert find_conflicts(blocks) == []


def test_free_gaps_weekday():
    gaps = free_gaps(blocks_for_day(SCHED, "tue"), 7 * 60, 23 * 60)
    assert gaps == [(420, 480), (885, 1020), (1320, 1380)]


def test_free_gaps_respects_free_windows_on_weekends():
    # "free on weekends after noon" -> morning is NOT available
    gaps = free_gaps(blocks_for_day(SCHED, "sat", 23 * 60), 7 * 60, 23 * 60)
    assert gaps == [(720, 1380)]


def test_free_gaps_with_extra_busy_and_min_length():
    gaps = free_gaps(blocks_for_day(SCHED, "wed"), 7 * 60, 23 * 60, min_minutes=30, extra_busy=[(900, 960)])
    assert gaps == [(420, 480), (960, 1380)]
