"""Schedule parsing, conflict detection and free-gap calculation.

Pure functions, no AI and no database: everything here is deterministic and tested.
Times are handled internally as minutes since midnight.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_NAMES = {
    "mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday",
    "fri": "Friday", "sat": "Saturday", "sun": "Sunday",
}
_DAY_ALIASES = {
    "m": "mon", "mo": "mon", "mon": "mon", "monday": "mon", "mondays": "mon",
    "tu": "tue", "tue": "tue", "tues": "tue", "tuesday": "tue", "tuesdays": "tue",
    "w": "wed", "we": "wed", "wed": "wed", "weds": "wed", "wednesday": "wed", "wednesdays": "wed",
    "th": "thu", "thu": "thu", "thur": "thu", "thurs": "thu", "thursday": "thu", "thursdays": "thu",
    "f": "fri", "fr": "fri", "fri": "fri", "friday": "fri", "fridays": "fri",
    "sa": "sat", "sat": "sat", "saturday": "sat", "saturdays": "sat",
    "su": "sun", "sun": "sun", "sunday": "sun", "sundays": "sun",
}
_DAY_GROUPS = {
    "weekdays": DAYS[:5], "weekday": DAYS[:5],
    "weekends": DAYS[5:], "weekend": DAYS[5:],
    "daily": DAYS, "everyday": DAYS, "every day": DAYS, "all": DAYS,
}

BUSY_KINDS = {"school", "work", "commitment", "gym", "other", "commute"}


class ScheduleError(ValueError):
    """Raised when a time or day can't be understood."""


def parse_time(value: str | int) -> int:
    """Parse '14:45', '2:45pm', '2:45 PM', '5pm', '5', 'noon', 'midnight' -> minutes.

    A bare hour without am/pm is read as 24h ('5' -> 05:00) - the AI layer is
    asked to always send 24h HH:MM, so this only matters for hand edits.
    """
    if isinstance(value, int):
        if 0 <= value <= 24 * 60:
            return value
        raise ScheduleError(f"minutes out of range: {value}")
    s = str(value).strip().lower().replace(".", "")
    if s == "noon":
        return 12 * 60
    if s == "midnight":
        return 0
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|a|p)?", s)
    if not m:
        raise ScheduleError(f"can't read time: {value!r}")
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if minute > 59:
        raise ScheduleError(f"bad minutes in {value!r}")
    if ampm:
        if not 1 <= hour <= 12:
            raise ScheduleError(f"bad hour in {value!r}")
        hour = hour % 12 + (12 if ampm.startswith("p") else 0)
    elif hour > 24 or (hour == 24 and minute):
        raise ScheduleError(f"bad hour in {value!r}")
    return hour * 60 + minute


def fmt_time(minutes: int) -> str:
    minutes = max(0, min(minutes, 24 * 60))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def fmt_12h(minutes: int) -> str:
    h, m = divmod(minutes % (24 * 60), 60)
    suffix = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d}{suffix}" if m else f"{h12}{suffix}"


def normalize_days(values) -> list[str]:
    """Turn ['Tue', 'thurs'] / 'weekdays' / 'Mon-Wed' into canonical sorted day codes."""
    if isinstance(values, str):
        values = re.split(r"[,/&]|\band\b", values)
    out: set[str] = set()
    for raw in values:
        token = str(raw).strip().lower().rstrip(".")
        if not token:
            continue
        if token in _DAY_GROUPS:
            out.update(_DAY_GROUPS[token])
            continue
        rng = re.fullmatch(r"([a-z]+)\s*(?:-|to|through|thru)\s*([a-z]+)", token)
        if rng and rng.group(1) in _DAY_ALIASES and rng.group(2) in _DAY_ALIASES:
            a = DAYS.index(_DAY_ALIASES[rng.group(1)])
            b = DAYS.index(_DAY_ALIASES[rng.group(2)])
            idx = range(a, b + 1) if a <= b else list(range(a, 7)) + list(range(0, b + 1))
            out.update(DAYS[i] for i in idx)
            continue
        if token not in _DAY_ALIASES:
            raise ScheduleError(f"can't read day: {raw!r}")
        out.add(_DAY_ALIASES[token])
    if not out:
        raise ScheduleError("no days given")
    return [d for d in DAYS if d in out]


def day_code(d: date) -> str:
    return DAYS[d.weekday()]


@dataclass(frozen=True)
class Block:
    label: str
    kind: str
    start: int
    end: int
    fact_id: int | None = None

    @property
    def busy(self) -> bool:
        return self.kind in BUSY_KINDS

    def overlaps(self, other: "Block") -> bool:
        return self.start < other.end and other.start < self.end


def school_closed(on: date, no_school: list[dict]) -> dict | None:
    """The no-school entry ({label, start_date, end_date}) covering `on`, if any."""
    iso = on.isoformat()
    return next((n for n in no_school if n["start_date"] <= iso <= (n.get("end_date") or n["start_date"])), None)


def blocks_for_day(schedule_facts: list[dict], day: str, day_end: int = 24 * 60,
                   on: date | None = None, no_school: list[dict] = ()) -> list[Block]:
    """Expand schedule facts ({id, data}) into the Blocks that occur on `day`.

    With a concrete date `on`: blocks outside their start_date/end_date are skipped, and
    school blocks are skipped on no-school days. A block with commute_minutes gets a
    'commute' block before and after it (the drive there and back).
    """
    out = []
    closed = school_closed(on, no_school) if on else None
    for f in schedule_facts:
        d = f["data"]
        if day not in d.get("days", []):
            continue
        if on and ((d.get("start_date") and on.isoformat() < d["start_date"]) or
                   (d.get("end_date") and on.isoformat() > d["end_date"])):
            continue
        if closed and d.get("kind") == "school":
            continue
        start = parse_time(d["start"])
        end = parse_time(d["end"]) if d.get("end") else day_end
        if end <= start:  # runs past midnight: clip to end of day
            end = 24 * 60
        label = d.get("label") or d.get("kind", "block")
        out.append(Block(label, d.get("kind", "other"), start, end, f.get("id")))
        c = d.get("commute_minutes") or 0
        back = d.get("commute_back_minutes") or c   # drive home, when it differs from the drive there
        if c:
            out.append(Block(f"Drive to {label.lower()}", "commute", max(start - c, 0), start, f.get("id")))
        if back:
            out.append(Block("Drive home", "commute", end, min(end + back, 24 * 60), f.get("id")))
    return sorted(out, key=lambda b: (b.start, b.end))


def find_conflicts(blocks: list[Block]) -> list[tuple[Block, Block]]:
    """Pairs of busy blocks that overlap. 'free' windows never conflict."""
    busy = [b for b in blocks if b.busy]
    out = []
    for i, a in enumerate(busy):
        for b in busy[i + 1:]:
            if a.overlaps(b):
                out.append((a, b))
    return out


def weekly_conflicts(schedule_facts: list[dict]) -> list[tuple[str, Block, Block]]:
    out = []
    for day in DAYS:
        for a, b in find_conflicts(blocks_for_day(schedule_facts, day)):
            out.append((day, a, b))
    return out


def subtract(intervals: list[tuple[int, int]], cut: tuple[int, int]) -> list[tuple[int, int]]:
    out = []
    cs, ce = cut
    for s, e in intervals:
        if ce <= s or cs >= e:
            out.append((s, e))
            continue
        if s < cs:
            out.append((s, cs))
        if ce < e:
            out.append((ce, e))
    return out


def free_gaps(blocks: list[Block], day_start: int, day_end: int, min_minutes: int = 15,
              extra_busy: list[tuple[int, int]] = ()) -> list[tuple[int, int]]:
    """Open time on a day.

    If the day has explicit 'free' windows ("free on weekends after noon"), only those
    windows count as available; otherwise the whole waking day does. Busy blocks and
    `extra_busy` intervals (already-planned routine items) are cut out.
    """
    free_windows = [(max(b.start, day_start), min(b.end, day_end)) for b in blocks if b.kind == "free"]
    avail = [w for w in free_windows if w[0] < w[1]] or [(day_start, day_end)]
    for b in blocks:
        if b.busy:
            avail = subtract(avail, (b.start, b.end))
    for iv in extra_busy:
        avail = subtract(avail, iv)
    return sorted((s, e) for s, e in avail if e - s >= min_minutes)
