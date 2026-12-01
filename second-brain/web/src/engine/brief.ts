// Port of secondbrain/brief.py: deterministic brief + the AI part (meals, priorities, money move).
import type { Brief, Meal } from '../types';
import { fallbackMoneyMove, summarize, type MoneySummary } from './budget';
import { Profile } from './profile';
import { planDay, type DayPlan } from './routine';
import { addDays, DAY_NAMES, dayCode, pad, parseTime, weeklyConflicts, type ISODate } from './schedule';
import type { Store } from './store';

export const BRIEF_INSTRUCTIONS = `You are a sharp, encouraging personal planner. The person's 3-month goal: be the healthiest and richest they've been.
You get today's already-computed timeline and numbers. Do not change times or recompute money; use them.

Reply with only a JSON object with these keys:
- "headline": one sentence framing today.
- "priorities": exactly 3 short, concrete actions for today, most important first, tied to their goals and today's real gaps.
- "money_move": ONE concrete money action for today, with a dollar amount where it makes sense, based on the budget numbers and flags.
- "meals": an array of 3 objects, one each for "breakfast", "lunch", "dinner" (matching the slots in the timeline), each
  {"slot", "name", "minutes" (integer), "est_cost" (number), "ingredients" (array of strings), "steps" (2-5 short strings), "why" (one line)}.
  Use foods they like; NEVER use disliked or allergy foods (or dishes built on them). Cooking time must be within their limit
  (a packed meal is made the night before or in the morning). Keep cost realistic and within the daily food budget if one is given.
Be specific and brief. No emojis.`;

const hhmm = (m: number) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;

export function briefPayload(p: Profile, plan: DayPlan, money: MoneySummary, today: ISODate) {
  const since = addDays(today, -7);
  return {
    today: `${today} (${plan.weekday})`,
    timeline: plan.items.map(({ start, end, kind, label, slot }) => ({ start, end, kind, label, slot })),
    open_gaps: plan.open_gaps,
    workouts_this_week: plan.week.note,
    goals: p.goals.map(({ area, text, target }) => ({ area, text, target })),
    foods_liked: p.likes,
    foods_disliked_or_allergic: p.dislikes,
    max_cook_minutes: p.cookMinutes,
    daily_food_budget: p.foodBudgetPerWeek ? Math.round((p.foodBudgetPerWeek / 7) * 100) / 100 : null,
    budget: Object.fromEntries((['monthly_income', 'monthly_fixed', 'monthly_savings_goal', 'monthly_free', 'weekly_allowance',
      'week_spent', 'week_remaining', 'days_elapsed', 'flags'] as const).map((k) => [k, money[k]])),
    last_7_days: p.logs.filter((l) => (l.date ?? '') >= since).map(({ date, type, description, amount }) => ({ date, type, description, amount })),
  };
}

export function checkMeals(meals: Meal[], dislikes: string[], maxMinutes: number): [Meal[], string[]] {
  const kept: Meal[] = [], warnings: string[] = [];
  for (let m of meals) {
    const text = [m.name ?? '', ...(m.ingredients ?? [])].join(' ').toLowerCase();
    const bad = dislikes.filter((d) => text.includes(d.toLowerCase().replace(/s+$/, '')));
    if (bad.length) { warnings.push(`Dropped '${m.name}' - it uses ${bad.join(', ')}.`); continue; }
    if ((m.minutes ?? 0) > maxMinutes) {
      m = { ...m, why: `${m.why ?? ''} (Takes ${m.minutes} min - over your ${maxMinutes}-min limit; prep ahead.)`.trim() };
    }
    kept.push(m);
  }
  return [kept, warnings];
}

export function fallbackPriorities(plan: DayPlan, money: MoneySummary, conflicts: string[]): string[] {
  const out: string[] = [];
  if (conflicts.length) out.push('Fix the schedule conflict below - tell me which one is right.');
  const w = plan.items.filter((i) => i.kind === 'workout');
  out.push(w.length ? `Leave for the gym at ${w[0].start} - it's planned around today's schedule.` : 'Recovery day: get 8,000+ steps and protein at every meal.');
  if (money.flags.length) out.push(money.flags[0]);
  const gaps = [...plan.open_gaps].sort((a, b) => (parseTime(a[0]) - parseTime(a[1])) - (parseTime(b[0]) - parseTime(b[1])));
  if (gaps.length) out.push(`Use ${gaps[0][0]}-${gaps[0][1]} (your longest open block) for your most important task.`);
  out.push("Prep tomorrow's packed lunch tonight.");
  return out.slice(0, 3);
}

function missing(p: Profile): string[] {
  const out: string[] = [];
  if (!p.schedule.length) out.push('your weekly schedule (school/work hours)');
  if (!p.income.length) out.push('your income');
  if (!p.likes.length) out.push('foods you like');
  if (!p.goals.length) out.push('your health and money goals');
  if (!p.savingsGoal) out.push('how much you want to save each week or month');
  if (!p.sleep) out.push('when you wake up and go to bed (using 7am / 11pm for now)');
  return out;
}

/** Everything for one day's brief. Uses the stored AI part if it matches the current profile; never calls Claude itself. */
export function buildBrief(store: Store, today: ISODate): { brief: Brief; money: MoneySummary; needsAi: boolean; payload: object } {
  const p = Profile.fromFacts(store.facts());
  const plan = planDay(p, today);
  const money = summarize(p.income, p.expenses, p.savingsGoal, p.logs, today, p.foodBudgetPerWeek);
  const conflicts = weeklyConflicts(p.schedule).map(([d, a, b]) =>
    `${DAY_NAMES[d]}: ${a.label} (${hhmm(a.start)}-${hhmm(a.end)}) overlaps ${b.label} (${hhmm(b.start)}-${hhmm(b.end)})`);
  const todayConflicts = conflicts.filter((c) => c.startsWith(DAY_NAMES[dayCode(today)]));
  const yesterday = addDays(today, -1);
  const cached = store.s.briefs[today];
  const fresh = cached && cached.hash === store.profileHash(today);
  const ai = cached?.ai ?? null;

  const brief: Brief = {
    date: today, weekday: plan.weekday, plan: plan as Brief['plan'], money, conflicts, today_conflicts: todayConflicts,
    progress: {
      yesterday: p.logs.filter((l) => l.date === yesterday) as Brief['progress']['today'],
      today: p.logs.filter((l) => l.date === today) as Brief['progress']['today'],
      workouts: plan.week.note, week_spent: money.week_spent,
    },
    missing: missing(p), ai: null, ai_error: null, meal_warnings: [], headline: null, priorities: [], money_move: '',
  };
  if (ai) {
    const [meals, warnings] = checkMeals(Array.isArray(ai.meals) ? ai.meals : [], p.dislikes, p.cookMinutes);
    brief.ai = { ...ai, meals };
    brief.meal_warnings = warnings;
    brief.priorities = (Array.isArray(ai.priorities) ? ai.priorities : []).slice(0, 3).map(String);
    brief.money_move = String(ai.money_move ?? '');
    brief.headline = ai.headline ? String(ai.headline) : null;
    if (!fresh) brief.ai_status = 'Your info changed since this brief was written - tap Regenerate brief for an updated one.';
    const bySlot = Object.fromEntries(meals.map((m) => [m.slot, m]));
    for (const item of brief.plan.items) if (item.slot && bySlot[item.slot]) item.meal = bySlot[item.slot];
  } else {
    brief.priorities = fallbackPriorities(plan, money, todayConflicts);
    brief.money_move = fallbackMoneyMove(money);
  }
  return { brief, money, needsAi: !fresh, payload: briefPayload(p, plan, money, today) };
}
