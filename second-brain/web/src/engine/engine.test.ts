// The TypeScript planner must give the same answers as the Python one (golden.json is written by
// second-brain/scripts/make_golden.py from the tested Python code).
import golden from './golden.json';
import { summarize } from './budget';
import { dailySpending, kpis, weekSchedule } from './dashboard';
import { normalizeFact, summarizeFact } from './models';
import { Profile, type FactRow } from './profile';
import { planDay, planWeekWorkouts } from './routine';

type Golden = {
  today: string;
  scenarios: { name: string; facts: FactRow[]; days: Record<string, any> }[];
  validation: { category: string; input: Record<string, unknown>; ok?: Record<string, unknown>; summary?: string; error?: string }[];
};
const g = golden as unknown as Golden;

for (const sc of g.scenarios) {
  describe(`scenario: ${sc.name}`, () => {
    const p = Profile.fromFacts(sc.facts);
    for (const [day, want] of Object.entries(sc.days)) {
      test(`${day} plan, money, charts`, () => {
        expect(planDay(p, day)).toEqual(want.plan);
        const money = summarize(p.income, p.expenses, p.savingsGoal, p.logs, day, p.foodBudgetPerWeek);
        expect(money).toEqual(want.money);
        expect(weekSchedule(p, day)).toEqual(want.week);
        expect(dailySpending(p, day, money.weekly_allowance)).toEqual(want.spend);
        expect(kpis(money, planWeekWorkouts(p, day))).toEqual(want.kpi);
      });
    }
  });
}

describe('validation matches Python', () => {
  for (const c of g.validation) {
    test(`${c.category} ${JSON.stringify(c.input)}`, () => {
      if (c.ok) {
        const out = normalizeFact(c.category, c.input, g.today);
        expect(out).toEqual(c.ok);
        expect(summarizeFact(c.category, out)).toBe(c.summary);
      } else {
        expect(() => normalizeFact(c.category, c.input, g.today)).toThrow();
      }
    });
  }
});
