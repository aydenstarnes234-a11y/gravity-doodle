// Port of secondbrain/profile.py: a typed view over stored facts, with defaults.
import type { NoSchool, ScheduleFact } from './schedule';

export interface FactRow { id: number; category: string; data: Record<string, any>; origin: string; source_message_id: number | null; created_at?: string; updated_at?: string }

export class Profile {
  schedule: ScheduleFact[] = [];
  sleep: Record<string, any> | null = null;
  gym: Record<string, any> | null = null;
  income: Record<string, any>[] = [];
  expenses: Record<string, any>[] = [];
  savingsGoal: Record<string, any> | null = null;
  likes: string[] = [];
  dislikes: string[] = [];
  allergies: string[] = [];
  cooking: Record<string, any> | null = null;
  goals: Record<string, any>[] = [];
  logs: Record<string, any>[] = [];
  notes: string[] = [];
  noSchool: NoSchool[] = [];

  static fromFacts(facts: FactRow[]): Profile {
    const p = new Profile();
    for (const f of facts) {
      const d = f.data;
      switch (f.category) {
        case 'schedule': p.schedule.push({ id: f.id, data: d }); break;
        case 'sleep': p.sleep = d; break;
        case 'gym': p.gym = d; break;
        case 'income': p.income.push(d); break;
        case 'expense': p.expenses.push(d); break;
        case 'savings_goal': p.savingsGoal = d; break;
        case 'food':
          if (d.sentiment === 'like') p.likes.push(d.item);
          else { p.dislikes.push(d.item); if (d.sentiment === 'allergy') p.allergies.push(d.item); }
          break;
        case 'cooking': p.cooking = d; break;
        case 'goal': p.goals.push(d); break;
        case 'log': p.logs.push(d); break;
        case 'note': p.notes.push(d.text); break;
        case 'no_school': p.noSchool.push(d as NoSchool); break;
      }
    }
    return p;
  }

  get wake(): string { return this.sleep?.wake || '07:00'; }
  get bed(): string { return this.sleep?.bed || '23:00'; }
  get sessionMinutes(): number { return this.gym?.session_minutes || 60; }
  get travelMinutes(): number { const t = this.gym?.travel_minutes; return t === null || t === undefined ? 15 : t; }
  get soccerMinutes(): number { return this.gym?.soccer_minutes || 0; }
  get workoutsPerWeek(): number { return this.goals.find((g) => g.workouts_per_week)?.workouts_per_week ?? 4; }
  get cookMinutes(): number { const m = this.cooking?.max_minutes; return m === null || m === undefined ? 30 : m; }
  get foodBudgetPerWeek(): number | null { return this.cooking?.food_budget_per_week ?? null; }
}
