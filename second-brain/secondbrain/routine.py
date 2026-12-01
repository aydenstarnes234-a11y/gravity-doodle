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


# ---------------------------------------------------------------- workouts
def workout_slot(p: Profile, day: str) -> tuple[int, int, int] | None:
    """Best (start, end, slack) for a workout on `day` incl. travel, or None if it doesn't fit.

    `slack` is how many minutes of the chosen gap are left over - a day where the
    workout would eat the whole gap (and push dinner out) is a worse choice.
    """
    wake, bed = _day_bounds(p)
    blocks = blocks_for_day(p.schedule, day, bed)
    need = p.session_minutes + 2 * p.travel_minutes
    has_obligations = any(b.kind in ("school", "work") for b in blocks)
    preferred = 15 * 60 if has_obligations else 13 * 60
    latest_end = bed - 60  # don't train right before bed
    gaps = free_gaps(blocks, wake + 60, latest_end, min_minutes=need)
    best = None
    for s, e in gaps:
        start = max(s, preferred) if max(s, preferred) + need <= e else s
        score = (0 if start >= preferred else 1, abs(start - preferred))
        if best is None or score < best[0]:
            best = (score, (start, start + need, (e - s) - need))
    return best[1] if best else None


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
        slot = workout_slot(p, DAYS[d.weekday()])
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
    blocks = blocks_for_day(p.schedule, day, bed)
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
        if first else "Eat within 30 min of waking to steady energy and cut mid-morning snacking."
    place(b_start, b_start + 15, kind="meal", slot="breakfast", label="Breakfast", reason=why)

    # Workout
    workout = None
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
        workout = place(s, e, kind="workout", label=f"Workout at {gym} (train {fmt_12h(s + t)}-{fmt_12h(e - t)})",
                        reason=reason)

    # Lunch
    covering = _covering(blocks, 12 * 60)
    if covering and covering.kind in ("school", "work"):
        place(12 * 60, 12 * 60 + 30, kind="meal", slot="lunch", label="Lunch (packed)",
              reason=f"You're at {covering.label.lower()} then - pack it the night before so you don't buy food.")
    else:
        gaps = free_gaps(blocks, 11 * 60, 14 * 60, 30, taken)
        if gaps:
            s = min((max(g[0], min(12 * 60, g[1] - 30)) for g in gaps), key=lambda x: abs(x - 12 * 60))
            reason = "Midday meal keeps you from overeating at dinner."
            if workout and workout.start >= s + 30:
                reason = f"Fuel up 1-3 hours before your {fmt_12h(workout.start)} workout."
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
        w_start = min(busy_late + 10, bed - 15)
    tomorrow = d + timedelta(days=1)
    t_blocks = blocks_for_day(p.schedule, DAYS[tomorrow.weekday()], bed)
    t_first = min((b for b in t_blocks if b.busy), key=lambda b: b.start, default=None)
    reason = "Screens off, prep tomorrow"
    reason += f" ({t_first.label.lower()} at {fmt_12h(t_first.start)})" if t_first else ""
    reason += f" - protects sleep so you're up at {fmt_12h(wake)} with energy."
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
