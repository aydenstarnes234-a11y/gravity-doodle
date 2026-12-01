// Port of secondbrain/routine.py: workouts, meals and wind-down placed around the real schedule.
import type { Profile } from './profile';
import {
  addDays, blocksForDay, DAY_NAMES, dayCode, fmt12h, fmtTime, freeGaps, isBusy, parseTime, weekStart, weekday, DAYS,
  type Block, type Interval, type ISODate,
} from './schedule';

export interface Item { start: number; end: number; kind: string; label: string; reason: string; slot: string | null }
export interface WeekPlan { target: number; done: number; skipped: string[]; planned: Record<string, [string, string]>; note: string }
export interface DayPlan {
  date: string; weekday: string; wake: string; bed: string;
  items: { start: string; end: string; kind: string; label: string; reason: string; slot: string | null }[];
  open_gaps: [string, string][]; week: WeekPlan;
}

const bounds = (p: Profile) => [parseTime(p.wake), parseTime(p.bed)] as const;
export const dayBlocks = (p: Profile, d: ISODate) => blocksForDay(p.schedule, dayCode(d), parseTime(p.bed), d, p.noSchool);
const capitalize = (s: string) => (s ? s[0].toUpperCase() + s.slice(1).toLowerCase() : s);

/** First element with the smallest key (Python min). */
function minBy<T>(xs: T[], key: (x: T) => number): T | undefined {
  let best: T | undefined, bk = Infinity;
  for (const x of xs) { const k = key(x); if (best === undefined || k < bk) { best = x; bk = k; } }
  return best;
}
function maxBy<T>(xs: T[], key: (x: T) => number): T | undefined {
  let best: T | undefined, bk = -Infinity;
  for (const x of xs) { const k = key(x); if (best === undefined || k > bk) { best = x; bk = k; } }
  return best;
}
const covering = (blocks: Block[], t: number) => blocks.find((b) => isBusy(b) && b.start <= t && t < b.end);
function neighbors(blocks: Block[], start: number, end: number): [Block | undefined, Block | undefined] {
  const busy = blocks.filter(isBusy);
  return [maxBy(busy.filter((b) => b.end <= start), (b) => b.end), minBy(busy.filter((b) => b.start >= end), (b) => b.start)];
}

export function workoutSlot(p: Profile, d: ISODate): [number, number, number] | null {
  const [wake, bed] = bounds(p);
  const blocks = dayBlocks(p, d);
  const gymOnly = p.sessionMinutes + 2 * p.travelMinutes;
  const preferred = blocks.some((b) => b.kind === 'school' || b.kind === 'work') ? 900 : 780;
  const latestEnd = bed - 60;
  const needs = (p.soccerMinutes ? [p.soccerMinutes + gymOnly] : []).concat([gymOnly]);
  for (const need of needs) {
    let best: { score: [number, number]; slot: [number, number, number] } | null = null;
    for (const [s0, e] of freeGaps(blocks, wake + 60, latestEnd, need)) {
      let s = s0;
      if (s >= 660 && s < 840) s += 30;
      if (e - s < need) continue;
      const start = Math.min(Math.max(s, preferred), e - need);
      const score: [number, number] = [start >= preferred ? 0 : 1, Math.abs(start - preferred)];
      if (!best || score[0] < best.score[0] || (score[0] === best.score[0] && score[1] < best.score[1])) {
        best = { score, slot: [start, start + need, e - s - need] };
      }
    }
    if (best) return best.slot;
  }
  return null;
}

export function planWeekWorkouts(p: Profile, today: ISODate): WeekPlan {
  const ws = weekStart(today);
  const days = Array.from({ length: 7 }, (_, i) => addDays(ws, i));
  const we = addDays(ws, 6);
  const logs = p.logs.filter((l) => ws <= (l.date ?? '') && (l.date ?? '') <= we);
  const doneDates = new Set(logs.filter((l) => l.type === 'workout').map((l) => l.date as string));
  const skipped = new Set(logs.filter((l) => l.type === 'workout_skipped').map((l) => l.date as string));
  const target = p.workoutsPerWeek;
  const needed = Math.max(target - logs.filter((l) => l.type === 'workout').length, 0);

  const candidates: [ISODate, [number, number, number]][] = [];
  for (const d of days) {
    if (d < today || doneDates.has(d) || skipped.has(d)) continue;
    const slot = workoutSlot(p, d);
    if (slot) candidates.push([d, slot]);
  }
  const chosen = new Map<ISODate, [number, number]>();
  for (const [needRoom, allowAdjacent] of [[true, false], [false, false], [true, true], [false, true]]) {
    for (const [d, [s, e, slack]] of candidates) {
      if (chosen.size >= needed) break;
      if (chosen.has(d) || (needRoom && slack < 60)) continue;
      const near = [addDays(d, -1), addDays(d, 1)];
      if (!allowAdjacent && near.some((n) => doneDates.has(n) || chosen.has(n))) continue;
      chosen.set(d, [s, e]);
    }
  }
  let note = `${doneDates.size} of ${target} workouts done this week`;
  const sk = [...skipped].sort();
  if (sk.length) note += `; skipped ${sk.map((s) => DAY_NAMES[DAYS[weekday(s)]]).join(', ')}`;
  const short = needed - chosen.size;
  if (short > 0) note += `; only room for ${chosen.size} more - ${short} won't fit this week`;
  const planned: Record<string, [string, string]> = {};
  for (const d of [...chosen.keys()].sort()) { const [s, e] = chosen.get(d)!; planned[d] = [fmtTime(s), fmtTime(e)]; }
  return { target, done: doneDates.size, skipped: sk, planned, note: note + '.' };
}

export function planDay(p: Profile, d: ISODate, weekPlan?: WeekPlan): DayPlan {
  const week = weekPlan ?? planWeekWorkouts(p, d);
  const [wake, bed] = bounds(p);
  const blocks = dayBlocks(p, d);
  const items: Item[] = blocks.filter(isBusy).map((b) => ({ start: b.start, end: b.end, kind: b.kind, label: b.label, reason: '', slot: null }));
  const taken: Interval[] = [];
  const place = (start: number, end: number, kw: { kind: string; label: string; reason: string; slot?: string }): Item => {
    const it: Item = { start, end, kind: kw.kind, label: kw.label, reason: kw.reason, slot: kw.slot ?? null };
    items.push(it);
    taken.push([start, end]);
    return it;
  };

  // Breakfast
  const first = minBy(blocks.filter((b) => isBusy(b) && b.start >= wake), (b) => b.start);
  let bStart = wake + 15;
  if (first && first.start < bStart + 15) bStart = wake;
  const why = first && first.start - bStart <= 180
    ? `Eat within 30 min of waking so you have fuel before ${first.label.toLowerCase()} at ${fmt12h(first.start)}.`
    : 'Eat within 30 min of waking to steady energy and cut mid-morning snacking.';
  place(bStart, bStart + 15, { kind: 'meal', slot: 'breakfast', label: 'Breakfast', reason: why });

  // Workout
  let workout: Item | undefined, active: Item | undefined;
  const planned = week.planned[d];
  if (planned) {
    let s = parseTime(planned[0]);
    const e = parseTime(planned[1]);
    const [before, after] = neighbors(blocks, s, e);
    let gym = p.gym?.name || 'the gym';
    const ctx: string[] = [];
    if (before) ctx.push(`after ${before.label.toLowerCase()} ends at ${fmt12h(before.end)}`);
    if (after) ctx.push(`done before ${after.label.toLowerCase()} at ${fmt12h(after.start)}`);
    let reason = `${capitalize(ctx.join(' and ')) || 'Your longest open stretch'}; ${week.note[0].toLowerCase() + week.note.slice(1)}`;
    const t = p.travelMinutes;
    const alt = p.gym?.alternate_gym;
    const mondayPlan = alt ? Object.keys(planWeekWorkouts(p, weekStart(d)).planned).sort() : [];
    const n = mondayPlan.includes(d) ? mondayPlan.indexOf(d) : week.done + Object.keys(week.planned).sort().indexOf(d);
    if (alt && n % 2 === 1) {
      gym = alt;
      reason = `Alternating with ${p.gym?.name}: lower-impact session and sauna for recovery. ` + reason;
    } else if (alt) {
      reason = `Strength day at ${gym} (next session is at ${alt}). ` + reason;
    }
    if (p.soccerMinutes && e - s >= p.soccerMinutes + p.sessionMinutes + 2 * t) {
      active = place(s, s + p.soccerMinutes, { kind: 'workout', label: 'Soccer', reason: "Cardio you enjoy, first while you're fresh - then straight to the gym." });
      s += p.soccerMinutes;
    }
    workout = place(s, e, { kind: 'workout', label: `Workout at ${gym} (train ${fmt12h(s + t)}-${fmt12h(e - t)})`, reason });
    active = active ?? workout;
  }

  // Lunch
  const cov = covering(blocks, 720);
  const afterGaps = cov && cov.end <= 810 ? freeGaps(blocks, cov.end, 870, 30, taken) : [];
  if (afterGaps.length && cov) {
    place(afterGaps[0][0], afterGaps[0][0] + 30, { kind: 'meal', slot: 'lunch', label: 'Lunch',
      reason: `${cov.label} is out at ${fmt12h(cov.end)} - eat as soon as you're home, not from a drive-through.` });
  } else if (cov && (cov.kind === 'school' || cov.kind === 'work')) {
    place(720, 750, { kind: 'meal', slot: 'lunch', label: 'Lunch (packed)',
      reason: `You're at ${cov.label.toLowerCase()} then - pack it the night before so you don't buy food.` });
  } else {
    let gaps = freeGaps(blocks, 630, 840, 30, taken);
    const early = active ? gaps.map(([a, b]) => [a, Math.min(b, active!.start - 60)] as Interval).filter(([a, b]) => b - a >= 30) : [];
    if (early.length) gaps = early;
    if (gaps.length) {
      const s = minBy(gaps.map((g) => Math.max(g[0], Math.min(720, g[1] - 30))), (x) => Math.abs(x - 720))!;
      let reason = 'Midday meal keeps you from overeating at dinner.';
      if (active && active.start >= s + 30) {
        reason = `Fuel up 1-3 hours before ${active.label === 'Soccer' ? 'soccer' : 'your workout'} at ${fmt12h(active.start)}.`;
      }
      place(s, s + 30, { kind: 'meal', slot: 'lunch', label: 'Lunch', reason });
    }
  }

  // Dinner
  const dur = Math.min(p.cookMinutes + 15, 60);
  let target = 1080;
  if (workout && workout.end >= 900 && workout.end <= 1200) target = workout.end;
  const dgaps = freeGaps(blocks, 930, 1260, dur, taken);
  if (dgaps.length) {
    const s = minBy(dgaps.map((g) => Math.min(Math.max(g[0], target), g[1] - dur)), (x) => Math.abs(x - target))!;
    const nxt = neighbors(blocks, s, s + dur)[1];
    let reason: string;
    if (workout && s - workout.end >= 0 && s - workout.end <= 60) reason = 'Within an hour after training - protein now helps recovery.';
    else if (nxt && nxt.start - (s + dur) <= 45) reason = `Eat before ${nxt.label.toLowerCase()} at ${fmt12h(nxt.start)} so you're not hungry on the job.`;
    else reason = 'Regular dinner time; leaves 3+ hours before bed for digestion and sleep.';
    place(s, s + dur, { kind: 'meal', slot: 'dinner', label: `Cook + eat dinner (${p.cookMinutes} min cook)`, reason });
  } else {
    const c = covering(blocks, 1080) ?? covering(blocks, 1140);
    const at = covering(blocks, 1080) ? 1080 : 1140;
    place(at, at + 20, { kind: 'meal', slot: 'dinner', label: 'Dinner (packed)',
      reason: `No open slot this evening - bring a packed dinner and eat ${c ? `during ${c.label.toLowerCase()}` : 'when you can'} instead of buying food.` });
  }

  // Wind-down
  let wStart = bed - 45;
  const late = blocks.filter((b) => isBusy(b) && b.start < bed && b.end > wStart).map((b) => b.end);
  const busyLate = late.length ? Math.max(...late) : null;
  if (busyLate !== null) wStart = Math.min(busyLate, bed - 15);
  const tFirst = minBy(dayBlocks(p, addDays(d, 1)).filter(isBusy), (b) => b.start);
  const sleepH = ((((wake - bed) % 1440) + 1440) % 1440) / 60;
  let reason: string;
  if (busyLate !== null) {
    reason = `Home at ${fmt12h(busyLate)}: shower, lay out tomorrow, phone charging away from the bed, lights out at ${fmt12h(bed)}`;
  } else {
    reason = 'Screens off, prep tomorrow' + (tFirst ? ` (${tFirst.label.toLowerCase()} at ${fmt12h(tFirst.start)})` : '');
  }
  reason += ` - ${String(Number(sleepH.toPrecision(6)))} h of sleep before your ${fmt12h(wake)} alarm.`;
  place(wStart, bed, { kind: 'wind_down', label: 'Wind down', reason });

  items.sort((a, b) => a.start - b.start || a.end - b.end);
  return {
    date: d, weekday: DAY_NAMES[dayCode(d)], wake: p.wake, bed: p.bed,
    items: items.map((i) => ({ start: fmtTime(i.start), end: fmtTime(i.end), kind: i.kind, label: i.label, reason: i.reason, slot: i.slot })),
    open_gaps: freeGaps(blocks, wake, bed, 30, taken).map(([s, e]) => [fmtTime(s), fmtTime(e)]),
    week,
  };
}
