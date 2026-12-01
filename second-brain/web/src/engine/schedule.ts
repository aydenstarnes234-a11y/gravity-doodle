// Port of secondbrain/schedule.py: time/day parsing, blocks, conflicts, free gaps. Minutes since midnight.

export const DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'] as const;
export type Day = (typeof DAYS)[number];
export const DAY_NAMES: Record<Day, string> = {
  mon: 'Monday', tue: 'Tuesday', wed: 'Wednesday', thu: 'Thursday', fri: 'Friday', sat: 'Saturday', sun: 'Sunday',
};
const ALIASES: Record<string, Day> = {
  m: 'mon', mo: 'mon', mon: 'mon', monday: 'mon', mondays: 'mon',
  tu: 'tue', tue: 'tue', tues: 'tue', tuesday: 'tue', tuesdays: 'tue',
  w: 'wed', we: 'wed', wed: 'wed', weds: 'wed', wednesday: 'wed', wednesdays: 'wed',
  th: 'thu', thu: 'thu', thur: 'thu', thurs: 'thu', thursday: 'thu', thursdays: 'thu',
  f: 'fri', fr: 'fri', fri: 'fri', friday: 'fri', fridays: 'fri',
  sa: 'sat', sat: 'sat', saturday: 'sat', saturdays: 'sat',
  su: 'sun', sun: 'sun', sunday: 'sun', sundays: 'sun',
};
const GROUPS: Record<string, readonly Day[]> = {
  weekdays: DAYS.slice(0, 5), weekday: DAYS.slice(0, 5), weekends: DAYS.slice(5), weekend: DAYS.slice(5),
  daily: DAYS, everyday: DAYS, 'every day': DAYS, all: DAYS,
};
export const BUSY_KINDS = new Set(['school', 'work', 'commitment', 'gym', 'other', 'commute']);

export class ScheduleError extends Error {}

export function parseTime(value: string | number): number {
  if (typeof value === 'number') {
    if (value >= 0 && value <= 1440) return value;
    throw new ScheduleError(`minutes out of range: ${value}`);
  }
  const s = String(value).trim().toLowerCase().replace(/\./g, '');
  if (s === 'noon') return 720;
  if (s === 'midnight') return 0;
  const m = /^(\d{1,2})(?::(\d{2}))?\s*(am|pm|a|p)?$/.exec(s);
  if (!m) throw new ScheduleError(`can't read time: '${value}'`);
  let hour = Number(m[1]);
  const minute = Number(m[2] ?? 0);
  const ampm = m[3];
  if (minute > 59) throw new ScheduleError(`bad minutes in '${value}'`);
  if (ampm) {
    if (hour < 1 || hour > 12) throw new ScheduleError(`bad hour in '${value}'`);
    hour = (hour % 12) + (ampm.startsWith('p') ? 12 : 0);
  } else if (hour > 24 || (hour === 24 && minute)) {
    throw new ScheduleError(`bad hour in '${value}'`);
  }
  return hour * 60 + minute;
}

export const pad = (n: number) => String(n).padStart(2, '0');
export function fmtTime(min: number): string {
  const m = Math.max(0, Math.min(min, 1440));
  return `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
}
export function fmt12h(min: number): string {
  const t = ((min % 1440) + 1440) % 1440;
  const h = Math.floor(t / 60), m = t % 60;
  const suffix = h < 12 ? 'am' : 'pm';
  const h12 = h % 12 || 12;
  return m ? `${h12}:${pad(m)}${suffix}` : `${h12}${suffix}`;
}

export function normalizeDays(values: unknown): Day[] {
  let list: unknown[];
  if (typeof values === 'string') list = values.split(/[,/&]|\band\b/);
  else if (Array.isArray(values)) list = values;
  else list = [];
  const out = new Set<Day>();
  for (const raw of list) {
    const token = String(raw).trim().toLowerCase().replace(/\.$/, '');
    if (!token) continue;
    if (token in GROUPS) { GROUPS[token].forEach((d) => out.add(d)); continue; }
    const rng = /^([a-z]+)\s*(?:-|to|through|thru)\s*([a-z]+)$/.exec(token);
    if (rng && ALIASES[rng[1]] && ALIASES[rng[2]]) {
      const a = DAYS.indexOf(ALIASES[rng[1]]), b = DAYS.indexOf(ALIASES[rng[2]]);
      const idx = a <= b ? range(a, b + 1) : [...range(a, 7), ...range(0, b + 1)];
      idx.forEach((i) => out.add(DAYS[i]));
      continue;
    }
    if (!ALIASES[token]) throw new ScheduleError(`can't read day: '${raw}'`);
    out.add(ALIASES[token]);
  }
  if (!out.size) throw new ScheduleError('no days given');
  return DAYS.filter((d) => out.has(d));
}
const range = (a: number, b: number) => Array.from({ length: Math.max(b - a, 0) }, (_, i) => a + i);

// ---- dates (local calendar dates as YYYY-MM-DD strings; no time zones involved)
export type ISODate = string;
export function parseDate(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}
export const isoOf = (d: Date): ISODate => d.toISOString().slice(0, 10);
export const addDays = (iso: ISODate, n: number): ISODate => {
  const d = parseDate(iso);
  d.setUTCDate(d.getUTCDate() + n);
  return isoOf(d);
};
/** Monday=0 ... Sunday=6, like Python's weekday(). */
export const weekday = (iso: ISODate) => (parseDate(iso).getUTCDay() + 6) % 7;
export const dayCode = (iso: ISODate): Day => DAYS[weekday(iso)];
export const weekStart = (iso: ISODate) => addDays(iso, -weekday(iso));
export function localToday(): ISODate {
  const n = new Date();
  return `${n.getFullYear()}-${pad(n.getMonth() + 1)}-${pad(n.getDate())}`;
}

export interface Block { label: string; kind: string; start: number; end: number; factId: number | null }
export const isBusy = (b: Block) => BUSY_KINDS.has(b.kind);

export interface ScheduleFact { id: number; data: Record<string, any> }
export interface NoSchool { label: string; start_date: string; end_date?: string | null }

export function schoolClosed(on: ISODate, noSchool: NoSchool[]): NoSchool | undefined {
  return noSchool.find((n) => n.start_date <= on && on <= (n.end_date || n.start_date));
}

export function blocksForDay(facts: ScheduleFact[], day: Day, dayEnd = 1440, on?: ISODate, noSchool: NoSchool[] = []): Block[] {
  const out: Block[] = [];
  const closed = on ? schoolClosed(on, noSchool) : undefined;
  for (const f of facts) {
    const d = f.data;
    if (!(d.days ?? []).includes(day)) continue;
    if (on && ((d.start_date && on < d.start_date) || (d.end_date && on > d.end_date))) continue;
    if (closed && d.kind === 'school') continue;
    const start = parseTime(d.start);
    let end = d.end ? parseTime(d.end) : dayEnd;
    if (end <= start) end = 1440;
    const label = d.label || d.kind || 'block';
    out.push({ label, kind: d.kind ?? 'other', start, end, factId: f.id });
    const c = d.commute_minutes || 0;
    const back = d.commute_back_minutes || c; // drive home, when it differs from the drive there
    if (c) out.push({ label: `Drive to ${label.toLowerCase()}`, kind: 'commute', start: Math.max(start - c, 0), end: start, factId: f.id });
    if (back) out.push({ label: 'Drive home', kind: 'commute', start: end, end: Math.min(end + back, 1440), factId: f.id });
  }
  return out.sort((a, b) => a.start - b.start || a.end - b.end);
}

export function findConflicts(blocks: Block[]): [Block, Block][] {
  const busy = blocks.filter(isBusy);
  const out: [Block, Block][] = [];
  busy.forEach((a, i) => busy.slice(i + 1).forEach((b) => { if (a.start < b.end && b.start < a.end) out.push([a, b]); }));
  return out;
}

export function weeklyConflicts(facts: ScheduleFact[]): [Day, Block, Block][] {
  return DAYS.flatMap((d) => findConflicts(blocksForDay(facts, d)).map(([a, b]) => [d, a, b] as [Day, Block, Block]));
}

export type Interval = [number, number];
export function subtract(intervals: Interval[], cut: Interval): Interval[] {
  const out: Interval[] = [];
  const [cs, ce] = cut;
  for (const [s, e] of intervals) {
    if (ce <= s || cs >= e) { out.push([s, e]); continue; }
    if (s < cs) out.push([s, cs]);
    if (ce < e) out.push([ce, e]);
  }
  return out;
}

export function freeGaps(blocks: Block[], dayStart: number, dayEnd: number, minMinutes = 15, extraBusy: Interval[] = []): Interval[] {
  const windows = blocks.filter((b) => b.kind === 'free')
    .map((b) => [Math.max(b.start, dayStart), Math.min(b.end, dayEnd)] as Interval)
    .filter(([s, e]) => s < e);
  let avail: Interval[] = windows.length ? windows : [[dayStart, dayEnd]];
  for (const b of blocks) if (isBusy(b)) avail = subtract(avail, [b.start, b.end]);
  for (const iv of extraBusy) avail = subtract(avail, iv);
  return avail.filter(([s, e]) => e - s >= minMinutes).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
}
