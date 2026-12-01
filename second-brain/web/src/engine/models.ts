// Port of secondbrain/models.py: categories, validation (normalizeFact) and one-line summaries.
import { fmtTime, normalizeDays, parseTime, ScheduleError } from './schedule';

export const SCHEDULE_KINDS = ['school', 'work', 'commitment', 'free', 'other'];
export const PERIODS = ['week', 'biweek', 'month', 'year'];
export const LOG_TYPES = ['workout', 'workout_skipped', 'meal', 'spend', 'income_received', 'other'];

export const CATEGORIES: Record<string, string> = {
  schedule: "A recurring time block: school, work, commitments, or 'free' windows when you're available.",
  sleep: 'Usual wake-up and bed times.',
  gym: 'Where you train, how long a session takes, a second gym to alternate with, and soccer time.',
  income: 'Money coming in and how often.',
  expense: 'A recurring cost (rent, phone, subscriptions, groceries...).',
  savings_goal: 'How much you want to save per period.',
  food: 'A food you like, dislike, or can\'t eat.',
  cooking: 'How long you can spend cooking and your food budget.',
  goal: 'A health, money or other goal.',
  log: 'Something that happened: a workout, a skipped workout, a meal, money spent or received.',
  no_school: 'A date or date range with no school (holidays, breaks, teacher work days).',
  note: 'Anything else worth remembering.',
};
export const SINGLETONS = new Set(['sleep', 'gym', 'cooking', 'savings_goal']);

export class ValidationError extends Error {}
type Data = Record<string, any>;

const blank = (v: unknown) => v === null || v === undefined || v === '';

function num(v: unknown, field: string, required = true): number | null {
  if (blank(v)) {
    if (required) throw new ValidationError(`${field} is required`);
    return null;
  }
  const n = Number(String(v).replace(/\$/g, '').replace(/,/g, '').trim());
  if (!Number.isFinite(n) || String(v).trim() === '') throw new ValidationError(`${field} must be a number, got '${v}'`);
  if (n < 0) throw new ValidationError(`${field} can't be negative`);
  return Math.round(n * 100) / 100;
}
function int(v: unknown, field: string, required = false, lo = 0, hi = 10_000): number | null {
  const n = num(v, field, required);
  if (n === null) return null;
  if (n < lo || n > hi) throw new ValidationError(`${field} out of range (${lo}-${hi})`);
  return Math.trunc(n);
}
function str(v: unknown, field: string, required = true): string | null {
  const s = v === null || v === undefined ? '' : String(v).trim();
  if (required && !s) throw new ValidationError(`${field} is required`);
  return s || null;
}
function oneOf(v: unknown, field: string, allowed: string[], dflt?: string): string {
  const s = (v === null || v === undefined ? '' : String(v).trim().toLowerCase()) || dflt || '';
  if (!allowed.includes(s)) throw new ValidationError(`${field} must be one of ${JSON.stringify(allowed)}, got '${v}'`);
  return s;
}
function time(v: unknown, field: string, required = true): string | null {
  if (blank(v)) {
    if (required) throw new ValidationError(`${field} is required`);
    return null;
  }
  try {
    return fmtTime(parseTime(v as string));
  } catch (e) {
    throw new ValidationError(`${field}: ${(e as Error).message}`);
  }
}
function isoDate(v: unknown, field: string, today: string | null): string | null {
  if (blank(v)) return today;
  const s = String(v).trim();
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  const d = m && new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  if (!m || !d || d.getUTCMonth() !== +m[2] - 1 || d.getUTCDate() !== +m[3]) throw new ValidationError(`${field} must be YYYY-MM-DD`);
  return s;
}
const nonEmpty = (o: Data) => Object.fromEntries(Object.entries(o).filter(([, v]) => v));

/** Validate and canonicalize one fact. Throws ValidationError. */
export function normalizeFact(category: string, data: Data, today: string): Data {
  const d = { ...(data || {}) };
  switch (category) {
    case 'schedule': {
      let days;
      try { days = normalizeDays(d.days ?? []); } catch (e) {
        if (e instanceof ScheduleError) throw new ValidationError(e.message);
        throw e;
      }
      const out: Data = {
        label: str(d.label, 'label'),
        kind: oneOf(d.kind, 'kind', SCHEDULE_KINDS, 'other'),
        days,
        start: time(d.start, 'start'),
        end: time(d.end, 'end', false),
        location: str(d.location, 'location', false),
      };
      Object.assign(out, nonEmpty({
        commute_minutes: int(d.commute_minutes, 'commute_minutes', false, 0, 180),
        commute_back_minutes: int(d.commute_back_minutes, 'commute_back_minutes', false, 0, 180),
        start_date: isoDate(d.start_date, 'start_date', null),
        end_date: isoDate(d.end_date, 'end_date', null),
      }));
      if (out.end === null && out.kind !== 'free') throw new ValidationError('end time is required for school/work/commitments');
      if (out.end !== null && parseTime(out.end) <= parseTime(out.start) && out.end !== '00:00') {
        throw new ValidationError(`end ${out.end} is before start ${out.start}`);
      }
      return out;
    }
    case 'sleep':
      return { wake: time(d.wake, 'wake'), bed: time(d.bed, 'bed') };
    case 'gym':
      return {
        ...nonEmpty({
          alternate_gym: str(d.alternate_gym, 'alternate_gym', false),
          soccer_minutes: int(d.soccer_minutes, 'soccer_minutes', false, 0, 240),
        }),
        name: str(d.name, 'name'),
        location: str(d.location, 'location', false),
        session_minutes: int(d.session_minutes, 'session_minutes', false, 10, 240),
        travel_minutes: int(d.travel_minutes, 'travel_minutes', false, 0, 120),
      };
    case 'income':
      return { amount: num(d.amount, 'amount'), period: oneOf(d.period, 'period', PERIODS, 'week'), source: str(d.source, 'source', false) || 'income' };
    case 'expense':
      return {
        name: str(d.name, 'name'), amount: num(d.amount, 'amount'), period: oneOf(d.period, 'period', PERIODS, 'month'),
        category: (str(d.category, 'category', false) || 'other').toLowerCase(),
      };
    case 'savings_goal':
      return { amount: num(d.amount, 'amount'), period: oneOf(d.period, 'period', PERIODS, 'month') };
    case 'food':
      return { item: str(d.item, 'item')!.toLowerCase(), sentiment: oneOf(d.sentiment, 'sentiment', ['like', 'dislike', 'allergy']) };
    case 'cooking':
      return {
        max_minutes: int(d.max_minutes, 'max_minutes', false, 0, 240),
        food_budget_per_week: num(d.food_budget_per_week, 'food_budget_per_week', false),
      };
    case 'goal':
      return {
        area: oneOf(d.area, 'area', ['health', 'money', 'other'], 'other'), text: str(d.text, 'text'),
        target: str(d.target, 'target', false), workouts_per_week: int(d.workouts_per_week, 'workouts_per_week', false, 0, 14),
      };
    case 'log': {
      const t = oneOf(d.type, 'type', LOG_TYPES, 'other');
      return {
        type: t, date: isoDate(d.date, 'date', today),
        description: str(d.description, 'description', false) || t.replace(/_/g, ' '),
        amount: num(d.amount, 'amount', false),
        category: (str(d.category, 'category', false) || '').toLowerCase() || null,
      };
    }
    case 'no_school': {
      const start = isoDate(d.start_date, 'start_date', null);
      if (!start) throw new ValidationError('start_date is required');
      const end = isoDate(d.end_date, 'end_date', null) || start;
      if (end < start) throw new ValidationError('end_date is before start_date');
      return { label: str(d.label, 'label'), start_date: start, end_date: end };
    }
    case 'note':
      return { text: str(d.text, 'text') };
    default:
      throw new ValidationError(`unknown category '${category}'`);
  }
}

const money2 = (n: number) => n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const title = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export function summarizeFact(category: string, d: Data): string {
  try {
    switch (category) {
      case 'schedule': {
        const days = d.days.map(title).join(', ');
        const where = d.location ? ` @ ${d.location}` : '';
        const there = d.commute_minutes, back = d.commute_back_minutes;
        let extra = back && back !== there ? `, ${there || 0} min drive there, ${back} min home`
          : there ? `, ${there} min drive each way` : '';
        if (d.start_date || d.end_date) extra += `, ${d.start_date || '...'} to ${d.end_date || '...'}`;
        return `${d.label} (${d.kind}): ${days} ${d.start}-${d.end || 'bedtime'}${where}${extra}`;
      }
      case 'sleep': return `Wake ${d.wake}, bed ${d.bed}`;
      case 'gym': {
        const bits = [d.name];
        if (d.session_minutes) bits.push(`${d.session_minutes} min sessions`);
        if (d.travel_minutes !== null && d.travel_minutes !== undefined) bits.push(`${d.travel_minutes} min travel`);
        if (d.alternate_gym) bits.push(`alternates with ${d.alternate_gym}`);
        if (d.soccer_minutes) bits.push(`${d.soccer_minutes} min soccer before the gym`);
        return bits.join(', ');
      }
      case 'income': case 'expense': case 'savings_goal':
        return `${d.name || d.source || 'savings'}: $${money2(d.amount)} per ${d.period}`;
      case 'food': return `${d.sentiment}: ${d.item}`;
      case 'cooking': {
        let s = d.max_minutes !== null && d.max_minutes !== undefined ? `Up to ${d.max_minutes} min cooking` : 'Cooking';
        if (d.food_budget_per_week) s += `, food budget $${money2(d.food_budget_per_week)}/week`;
        return s;
      }
      case 'goal': return `[${d.area}] ${d.text}${d.target ? ` (target: ${d.target})` : ''}`;
      case 'log': {
        const amt = d.amount !== null && d.amount !== undefined ? ` $${money2(d.amount)}` : '';
        return `${d.date} ${d.type.replace(/_/g, ' ')}: ${d.description}${amt}`;
      }
      case 'no_school': return `${d.label}: ${d.start_date === d.end_date ? d.start_date : `${d.start_date} to ${d.end_date}`}`;
      case 'note': return d.text;
    }
  } catch { /* fall through */ }
  return JSON.stringify(d);
}
