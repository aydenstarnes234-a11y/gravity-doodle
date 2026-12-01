"""Routine planner: places workouts, meals and wind-down around your real schedule.

Deterministic so it is predictable and testable. Every item carries a one-line reason.
The planner re-runs from the current profile every time, so when the schedule or your
progress changes (a new shift, a skipped workout), the plan adjusts automatically.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta

from .budget import week_start
from .profile import Profile
from .schedule import DAY_NAMES, DAYS, Block, blocks_for_day, fmt_12h, fmt_time, free_gaps, parse_time


@dataclass
class Item:
    start: int
    end: int
    kind: str          # school/work/commitment/other/workout/meal/wind_down
    label: str
    reason: str = ""
    slot: str | None = None   # breakfast/lunch/dinner for meals

    def to_dict(self) -> dict:
        d = asdict(self)
        d["start"], d["end"] = fmt_time(self.start), fmt_time(self.end)
        return d


def _day_bounds(p: Profile) -> tuple[int, int]:
    return parse_time(p.wake), parse_time(p.bed)


def _covering(blocks: list[Block], t: int) -> Block | None:
    return next((b for b in blocks if b.busy and b.start <= t < b.end), None)


def _neighbors(blocks: list[Block], start: int, end: int) -> tuple[Block | None, Block | None]:
    busy = [b for b in blocks if b.busy]
    before = max((b for b in busy if b.end <= start), key=lambda b: b.end, default=None)
    after = min((b for b in busy if b.start >= end), key=lambda b: b.start, default=None)
    return before, after


def _blocks(p: Profile, d: date) -> list[Block]:
    """The day's blocks, honoring school-year dates, no-school days and drive time."""
    return blocks_for_day(p.schedule, DAYS[d.weekday()], parse_time(p.bed), on=d, no_school=p.no_school)


# ---------------------------------------------------------------- workouts
def workout_slot(p: Profile, d: date) -> tuple[int, int, int] | None:
    """Best (start, end, slack) for a workout on date `d` incl. travel, or None if it doesn't fit.

    If soccer time is set, it tries soccer + gym first, then the gym alone.
    `slack` is how many minutes of the chosen gap are left over - a day where the
    workout would eat the whole gap (and push dinner out) is a worse choice.
    """
    wake, bed = _day_bounds(p)
    blocks = _blocks(p, d)
    gym_only = p.session_minutes + 2 * p.travel_minutes
    has_obligations = any(b.kind in ("school", "work") for b in blocks)
    preferred = 15 * 60 if has_obligations else 13 * 60
    latest_end = bed - 60  # don't train right before bed
    for need in ([p.soccer_minutes + gym_only] if p.soccer_minutes else []) + [gym_only]:
        best = None
        for s, e in free_gaps(blocks, wake + 60, latest_end, min_minutes=need):
            if 11 * 60 <= s < 14 * 60:   # gap opens around midday: leave 30 min for lunch first
                s += 30
            if e - s < need:
                continue
            start = min(max(s, preferred), e - need)
            score = (0 if start >= preferred else 1, abs(start - preferred))
            if best is None or score < best[0]:
                best = (score, (start, start + need, (e - s) - need))
        if best:
            return best[1]
    return None


def plan_week_workouts(p: Profile, today: date) -> dict:
    """Decide which remaining days this week get a workout.

    Counts workouts already logged this week; a workout (or skip) logged today removes
    today; the remaining target is spread over the rest of the week, avoiding
    back-to-back days when there's a choice.
    """
    ws = week_start(today)
    days = [ws + timedelta(days=i) for i in range(7)]
    logs = [l for l in p.logs if ws.isoformat() <= l.get("date", "") <= (ws + timedelta(days=6)).isoformat()]
    done_dates = {l["date"] for l in logs if l["type"] == "workout"}
    skipped_dates = {l["date"] for l in logs if l["type"] == "workout_skipped"}
    target = p.workouts_per_week
    needed = max(target - len([l for l in logs if l["type"] == "workout"]), 0)

    candidates = []
    for d in days:
        if d < today or d.isoformat() in done_dates or d.isoformat() in skipped_dates:
            continue
        slot = workout_slot(p, d)
        if slot:
            candidates.append((d, slot))

    chosen: dict[date, tuple[int, int]] = {}
    done = {date.fromisoformat(x) for x in done_dates}
    # Fill in passes, from most to least desirable: roomy + spaced out, spaced out,
    # roomy, anything. Within a pass, earlier days first.
    for need_room, allow_adjacent in ((True, False), (False, False), (True, True), (False, True)):
        for d, (s, e, slack) in candidates:
            if len(chosen) >= needed:
                break
            if d in chosen or (need_room and slack < 60):
                continue
            near = {d - timedelta(days=1), d + timedelta(days=1)}
            if not allow_adjacent and near & (done | set(chosen)):
                continue
            chosen[d] = (s, e)

    note = f"{len(done_dates)} of {target} workouts done this week"
    if skipped_dates:
        note += f"; skipped {', '.join(DAY_NAMES[DAYS[date.fromisoformat(s).weekday()]] for s in sorted(skipped_dates))}"
    short = needed - len(chosen)
    if short > 0:
        note += f"; only room for {len(chosen)} more - {short} won't fit this week"
    return {
        "target": target,
        "done": len(done_dates),
        "skipped": sorted(skipped_dates),
        "planned": {d.isoformat(): (fmt_time(s), fmt_time(e)) for d, (s, e) in sorted(chosen.items())},
        "note": note + ".",
    }


# ---------------------------------------------------------------- one day
def plan_day(p: Profile, d: date, week_plan: dict | None = None) -> dict:
    week_plan = week_plan or plan_week_workouts(p, d)
    wake, bed = _day_bounds(p)
    day = DAYS[d.weekday()]
    blocks = _blocks(p, d)
    items: list[Item] = [Item(b.start, b.end, b.kind, b.label) for b in blocks if b.busy]
    taken: list[tuple[int, int]] = []

    def place(start, end, **kw):
        it = Item(start, end, **kw)
        items.append(it)
        taken.append((start, end))
        return it

    # Breakfast
    first = min((b for b in blocks if b.busy and b.start >= wake), key=lambda b: b.start, default=None)
    b_start = wake + 15
    if first and first.start < b_start + 15:
        b_start = wake
    why = f"Eat within 30 min of waking so you have fuel before {first.label.lower()} at {fmt_12h(first.start)}." \
        if first and first.start - b_start <= 180 else "Eat within 30 min of waking to steady energy and cut mid-morning snacking."
    place(b_start, b_start + 15, kind="meal", slot="breakfast", label="Breakfast", reason=why)

    # Workout
    workout = active = None
    planned = week_plan["planned"].get(d.isoformat())
    if planned:
        s, e = parse_time(planned[0]), parse_time(planned[1])
        before, after = _neighbors(blocks, s, e)
        gym = (p.gym or {}).get("name") or "the gym"
        ctx = []
        if before:
            ctx.append(f"after {before.label.lower()} ends at {fmt_12h(before.end)}")
        if after:
            ctx.append(f"done before {after.label.lower()} at {fmt_12h(after.start)}")
        reason = (f"{' and '.join(ctx).capitalize() or 'Your longest open stretch'}; "
                  f"{week_plan['note'][0].lower() + week_plan['note'][1:]}")
        t = p.travel_minutes
        alt = (p.gym or {}).get("alternate_gym")
        # alternate across the week, counted from Monday's plan so the rotation is the same whichever day you look
        monday_plan = sorted(plan_week_workouts(p, week_start(d))["planned"]) if alt else []
        n = monday_plan.index(d.isoformat()) if d.isoformat() in monday_plan else \
            week_plan["done"] + sorted(week_plan["planned"]).index(d.isoformat())
        if alt and n % 2 == 1:
            gym = alt  # alternate sessions: main gym for strength, the other for a lower-impact/sauna day
            reason = f"Alternating with {(p.gym or {}).get('name')}: lower-impact session and sauna for recovery. " + reason
        elif alt:
            reason = f"Strength day at {gym} (next session is at {alt}). " + reason
        if p.soccer_minutes and e - s >= p.soccer_minutes + p.session_minutes + 2 * t:
            active = place(s, s + p.soccer_minutes, kind="workout", label="Soccer",
                           reason="Cardio you enjoy, first while you're fresh - then straight to the gym.")
            s += p.soccer_minutes
        workout = place(s, e, kind="workout", label=f"Workout at {gym} (train {fmt_12h(s + t)}-{fmt_12h(e - t)})",
                        reason=reason)
        active = active or workout

    # Lunch
    covering = _covering(blocks, 12 * 60)
    after = free_gaps(blocks, covering.end, 14 * 60 + 30, 30, taken) if covering and covering.end <= 13 * 60 + 30 else []
    if after:  # early dismissal: eat once you're out instead of packing it
        place(after[0][0], after[0][0] + 30, kind="meal", slot="lunch", label="Lunch",
              reason=f"{covering.label} is out at {fmt_12h(covering.end)} - eat as soon as you're home, not from a drive-through.")
    elif covering and covering.kind in ("school", "work"):
        place(12 * 60, 12 * 60 + 30, kind="meal", slot="lunch", label="Lunch (packed)",
              reason=f"You're at {covering.label.lower()} then - pack it the night before so you don't buy food.")
    else:
        gaps = free_gaps(blocks, 10 * 60 + 30, 14 * 60, 30, taken)
        # if training follows, finish eating at least an hour before it starts (when there's room)
        early = [(a, min(b, active.start - 60)) for a, b in gaps if active and min(b, active.start - 60) - a >= 30]
        if early:
            gaps = early
        if gaps:
            s = min((max(g[0], min(12 * 60, g[1] - 30)) for g in gaps), key=lambda x: abs(x - 12 * 60))
            reason = "Midday meal keeps you from overeating at dinner."
            if active and active.start >= s + 30:
                what = "soccer" if active.label == "Soccer" else "your workout"
                reason = f"Fuel up 1-3 hours before {what} at {fmt_12h(active.start)}."
            place(s, s + 30, kind="meal", slot="lunch", label="Lunch", reason=reason)

    # Dinner
    dur = min(p.cook_minutes + 15, 60)
    target = 18 * 60
    if workout and 15 * 60 <= workout.end <= 20 * 60:
        target = workout.end
    gaps = free_gaps(blocks, 15 * 60 + 30, 21 * 60, dur, taken)
    if gaps:
        s = min((min(max(g[0], target), g[1] - dur) for g in gaps), key=lambda x: abs(x - target))
        nxt = _neighbors(blocks, s, s + dur)[1]
        if workout and 0 <= s - workout.end <= 60:
            reason = "Within an hour after training - protein now helps recovery."
        elif nxt and nxt.start - (s + dur) <= 45:
            reason = f"Eat before {nxt.label.lower()} at {fmt_12h(nxt.start)} so you're not hungry on the job."
        else:
            reason = "Regular dinner time; leaves 3+ hours before bed for digestion and sleep."
        place(s, s + dur, kind="meal", slot="dinner", label=f"Cook + eat dinner ({p.cook_minutes} min cook)", reason=reason)
    else:
        cov = _covering(blocks, 18 * 60) or _covering(blocks, 19 * 60)
        at = 18 * 60 if _covering(blocks, 18 * 60) else 19 * 60
        where = f"during {cov.label.lower()}" if cov else "when you can"
        place(at, at + 20, kind="meal", slot="dinner", label="Dinner (packed)",
              reason=f"No open slot this evening - bring a packed dinner and eat {where} instead of buying food.")

    # Wind-down
    w_start = bed - 45
    busy_late = max((b.end for b in blocks if b.busy and b.start < bed and b.end > w_start), default=None)
    if busy_late:
        w_start = min(busy_late, bed - 15)
    tomorrow = d + timedelta(days=1)
    t_first = min((b for b in _blocks(p, tomorrow) if b.busy), key=lambda b: b.start, default=None)
    sleep_h = ((wake - bed) % (24 * 60)) / 60
    if busy_late:
        reason = (f"Home at {fmt_12h(busy_late)}: shower, lay out tomorrow, phone charging away from the bed, "
                  f"lights out at {fmt_12h(bed)}")
    else:
        reason = "Screens off, prep tomorrow"
        reason += f" ({t_first.label.lower()} at {fmt_12h(t_first.start)})" if t_first else ""
    reason += f" - {sleep_h:g} h of sleep before your {fmt_12h(wake)} alarm."
    place(w_start, bed, kind="wind_down", label="Wind down", reason=reason)

    items.sort(key=lambda i: (i.start, i.end))
    open_gaps = free_gaps(blocks, wake, bed, 30, taken)
    return {
        "date": d.isoformat(),
        "weekday": DAY_NAMES[day],
        "wake": p.wake,
        "bed": p.bed,
        "items": [i.to_dict() for i in items],
        "open_gaps": [(fmt_time(s), fmt_time(e)) for s, e in open_gaps],
        "week": week_plan,
    }
