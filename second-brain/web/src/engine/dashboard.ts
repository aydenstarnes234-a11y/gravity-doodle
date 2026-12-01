// Port of secondbrain/dashboard.py: data for the week chart, the spending chart and the stats cards.
import type { Kpi, Spend, Week } from '../types';
import type { MoneySummary } from './budget';
import type { Profile } from './profile';
import { planWeekWorkouts, type WeekPlan } from './routine';
import { addDays, blocksForDay, DAY_NAMES, DAYS, fmt12h, isBusy, parseTime, weekStart, type ISODate } from './schedule';

const VIEW_START = 360, VIEW_END = 1440;
const SERIES: [string, string][] = [
  ['school', 'School'], ['work', 'Work'], ['workout', 'Workout'], ['other', 'Other commitments'], ['commute', 'Driving'],
];
const KIND_TO_SERIES: Record<string, string> = { school: 'school', work: 'work', commitment: 'other', other: 'other', commute: 'commute' };

/** Python round(x, n) for the values used here (half-even on exact ties). */
export function roundN(x: number, n: number): number {
  const f = 10 ** n;
  const scaled = x * f;
  const fl = Math.floor(scaled);
  if (Math.abs(scaled - fl - 0.5) < 1e-9) return (fl % 2 === 0 ? fl : fl + 1) / f;
  return Math.round(scaled) / f;
}
const pct = (m: number) => roundN(((Math.min(Math.max(m, VIEW_START), VIEW_END) - VIEW_START) / (VIEW_END - VIEW_START)) * 100, 3);

export function weekSchedule(p: Profile, today: ISODate): Week {
  const ws = weekStart(today);
  const week = planWeekWorkouts(p, today);
  const done = new Set(p.logs.filter((l) => l.type === 'workout').map((l) => l.date));
  const skipped = new Set(p.logs.filter((l) => l.type === 'workout_skipped').map((l) => l.date));
  const bed = parseTime(p.bed);
  const rows = DAYS.map((code, i) => {
    const d = addDays(ws, i);
    const segs: [string, string, number, number][] = [];
    for (const b of blocksForDay(p.schedule, code, bed, d, p.noSchool)) {
      if (isBusy(b)) segs.push([KIND_TO_SERIES[b.kind] ?? 'other', b.label, b.start, b.end]);
    }
    const planned = week.planned[d];
    if (planned) {
      const a = parseTime(planned[0]), b = parseTime(planned[1]);
      segs.push(['workout', p.soccerMinutes && b - a >= p.soccerMinutes + p.sessionMinutes ? 'Soccer + gym' : 'Gym', a, b]);
    }
    const status = done.has(d) ? 'done' : skipped.has(d) ? 'skipped' : planned ? 'planned' : '';
    return {
      date: d, day: DAY_NAMES[code].slice(0, 3), is_today: d === today, workout_status: status as Week['rows'][number]['workout_status'],
      segments: [...segs].sort((x, y) => x[2] - y[2]).filter(([, , , b]) => b > VIEW_START).map(([s, label, a, b]) => ({
        series: s as Week['legend'][number]['series'], label, time: `${fmt12h(a)}-${fmt12h(b)}`,
        left: pct(a), width: Math.max(pct(b) - pct(a), 0.4),
      })),
    };
  });
  const ticks = [6, 9, 12, 15, 18, 21, 24].map((h) => ({ label: fmt12h(h * 60), left: pct(h * 60) }));
  const present = new Set(rows.flatMap((r) => r.segments.map((s) => s.series)));
  const legend = SERIES.filter(([k]) => present.has(k as never)).map(([k, v]) => ({ series: k as Week['legend'][number]['series'], label: v }));
  return { rows, ticks, legend, note: week.note };
}

export function dailySpending(p: Profile, today: ISODate, weeklyAllowance: number): Spend & { max_label: number } {
  const ws = weekStart(today);
  const days = DAYS.map((code, i) => {
    const d = addDays(ws, i);
    const total = p.logs.filter((l) => l.type === 'spend' && l.amount !== null && l.amount !== undefined && l.date === d)
      .reduce((s, l) => s + l.amount, 0);
    return { day: DAY_NAMES[code].slice(0, 3), date: d, amount: roundN(total, 2), future: d > today, is_today: d === today, height: 0, over: false };
  });
  const dailyLimit = roundN(weeklyAllowance / 7, 2);
  const scale = Math.max(...days.map((x) => x.amount), dailyLimit, 1) * 1.15;
  for (const x of days) {
    x.height = roundN((x.amount / scale) * 100, 2);
    x.over = x.amount > dailyLimit && dailyLimit > 0;
  }
  return { days, daily_limit: dailyLimit, limit_pos: roundN((dailyLimit / scale) * 100, 2), max_label: Math.round(scale) };
}

export function kpis(money: MoneySummary, week: WeekPlan): Kpi {
  const allowance = money.weekly_allowance;
  const spentPct = allowance ? (money.week_spent / allowance) * 100 : money.week_spent ? 100 : 0;
  const level = spentPct > 100 ? 'critical' : money.week_spent > money.pace_limit ? 'warning' : 'ok';
  return {
    spent: money.week_spent, allowance, spent_pct: roundN(Math.min(spentPct, 100), 1), spend_level: level,
    workouts_done: week.done, workouts_target: week.target,
    workouts_pct: week.target ? roundN(Math.min((week.done / week.target) * 100, 100), 1) : 0,
    workouts_left: Object.keys(week.planned).length,
    free_month: money.monthly_free, savings_month: money.monthly_savings_goal, savings_rate: money.savings_rate,
  };
}
