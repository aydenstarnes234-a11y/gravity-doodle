// Port of secondbrain/budget.py. Deterministic money math.
import { addDays, weekStart, type ISODate } from './schedule';

const PER_MONTH: Record<string, number> = { week: 52 / 12, biweek: 26 / 12, month: 1, year: 1 / 12 };
export const WEEKS_PER_MONTH = 52 / 12;
export const monthly = (amount: number, period: string) => amount * PER_MONTH[period];

/** Python's round(x, 2): round half to even on the binary value. */
export function r2(x: number): number {
  const v = x + 0.0;
  const scaled = v * 100;
  const fl = Math.floor(scaled);
  const diff = scaled - fl;
  let out: number;
  if (Math.abs(diff - 0.5) < 1e-9) out = fl % 2 === 0 ? fl : fl + 1;
  else out = Math.round(scaled);
  return out / 100 + 0;
}

const fmt = (n: number) => n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmt0 = (n: number) => Math.round(n).toLocaleString('en-US');

export interface MoneySummary {
  monthly_income: number; monthly_fixed: number; monthly_savings_goal: number; monthly_free: number;
  weekly_allowance: number; week_spent: number; week_remaining: number; pace_limit: number;
  food_spent_week: number; food_budget_per_week: number | null; days_elapsed: number; savings_rate: number; flags: string[];
}

export function summarize(income: any[], expenses: any[], savingsGoal: any | null, logs: any[], today: ISODate,
  foodBudgetPerWeek: number | null = null): MoneySummary {
  const monthlyIncome = income.reduce((s, i) => s + monthly(i.amount, i.period), 0);
  const monthlyFixed = expenses.reduce((s, e) => s + monthly(e.amount, e.period), 0);
  const monthlySavings = savingsGoal ? monthly(savingsGoal.amount, savingsGoal.period) : 0;
  const monthlyFree = monthlyIncome - monthlyFixed - monthlySavings;
  const weeklyAllowance = Math.max(monthlyFree, 0) / WEEKS_PER_MONTH;

  const ws = weekStart(today);
  const weekLogs = logs.filter((l) => ws <= (l.date ?? '') && (l.date ?? '') <= today);
  const spends = weekLogs.filter((l) => l.type === 'spend' && l.amount !== null && l.amount !== undefined);
  const weekSpent = spends.reduce((s, l) => s + l.amount, 0);
  const unpriced = weekLogs.filter((l) => l.type === 'spend' && (l.amount === null || l.amount === undefined));
  const foodSpent = spends.filter((l) => ['food', 'takeout', 'groceries', 'eating out'].includes(l.category || ''))
    .reduce((s, l) => s + l.amount, 0);
  let daysElapsed = 1;
  while (addDays(ws, daysElapsed - 1) < today) daysElapsed++;
  const paceLimit = (weeklyAllowance * daysElapsed) / 7;

  const flags: string[] = [];
  if (!income.length) flags.push('No income recorded yet - tell me what you earn so I can budget.');
  if (monthlyFree < 0) flags.push(`Your plan is short $${fmt(-monthlyFree)}/month: fixed costs + savings goal exceed income.`);
  if (weekSpent > weeklyAllowance && income.length) {
    flags.push(`Over budget this week: spent $${fmt(weekSpent)} of a $${fmt(weeklyAllowance)} allowance.`);
  } else if (weekSpent > paceLimit && income.length) {
    flags.push(`Ahead of pace: $${fmt(weekSpent)} spent by day ${daysElapsed}; on-pace is $${fmt(paceLimit)}.`);
  }
  if (foodBudgetPerWeek && foodSpent > foodBudgetPerWeek) {
    flags.push(`Food spending $${fmt(foodSpent)} is over your $${fmt(foodBudgetPerWeek)}/week food budget.`);
  }
  if (unpriced.length) flags.push(`${unpriced.length} purchase(s) this week have no amount - tell me roughly what they cost.`);

  return {
    monthly_income: r2(monthlyIncome), monthly_fixed: r2(monthlyFixed), monthly_savings_goal: r2(monthlySavings),
    monthly_free: r2(monthlyFree), weekly_allowance: r2(weeklyAllowance), week_spent: r2(weekSpent),
    week_remaining: r2(weeklyAllowance - weekSpent), pace_limit: r2(paceLimit), food_spent_week: r2(foodSpent),
    food_budget_per_week: foodBudgetPerWeek, days_elapsed: daysElapsed,
    savings_rate: monthlyIncome ? r2((monthlySavings / monthlyIncome) * 100) : 0, flags,
  };
}

export function fallbackMoneyMove(s: MoneySummary): string {
  if (s.monthly_income === 0) return 'Tell me your income (amount and how often) so I can build your budget.';
  if (s.monthly_free < 0) return `Cut or renegotiate one fixed cost, or lower the savings goal by $${fmt0(-s.monthly_free)}/month, so the plan balances.`;
  if (s.week_spent > s.weekly_allowance) return 'No-spend day today: eat what\'s at home and skip all non-essential purchases.';
  if (s.week_spent > s.pace_limit) {
    return `Keep today's spending under $${fmt0(Math.max(s.week_remaining, 0) / Math.max(8 - s.days_elapsed, 1))} to finish the week on budget.`;
  }
  if (s.monthly_savings_goal > 0) return `Move $${fmt0(s.monthly_savings_goal / WEEKS_PER_MONTH)} to savings now, before you can spend it.`;
  return `Set a savings goal: even $${fmt0(s.monthly_free * 0.2)}/month (20% of your free cash) adds up fast.`;
}
