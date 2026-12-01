// Shapes returned by the Flask JSON API (secondbrain/api.py).

export type Series = 'school' | 'work' | 'workout' | 'other' | 'commute';

export interface Meal {
  slot: string;
  name: string;
  minutes: number;
  est_cost: number;
  ingredients: string[];
  steps: string[];
  why: string;
}

export interface PlanItem {
  start: string;
  end: string;
  kind: string;
  label: string;
  reason: string;
  slot: 'breakfast' | 'lunch' | 'dinner' | null;
  meal?: Meal;
}

export interface Log {
  type: string;
  date: string;
  description: string;
  amount: number | null;
  category?: string | null;
}

export interface Money {
  monthly_income: number;
  monthly_fixed: number;
  monthly_savings_goal: number;
  monthly_free: number;
  weekly_allowance: number;
  week_spent: number;
  week_remaining: number;
  pace_limit: number;
  flags: string[];
}

export interface Brief {
  date: string;
  weekday: string;
  headline: string | null;
  priorities: string[];
  money_move: string;
  ai_error: string | null;
  /** Informational note about the AI part (e.g. it's being written, or it's out of date). */
  ai_status?: string | null;
  missing: string[];
  meal_warnings: string[];
  conflicts: string[];
  today_conflicts: string[];
  money: Money;
  plan: {
    wake: string;
    bed: string;
    items: PlanItem[];
    open_gaps: [string, string][];
    week: { target: number; done: number; note: string; planned: Record<string, [string, string]> };
  };
  progress: { today: Log[]; yesterday: Log[]; workouts: string; week_spent: number };
  ai: { meals: Meal[] } | null;
}

export interface Kpi {
  spent: number;
  allowance: number;
  spent_pct: number;
  spend_level: 'ok' | 'warning' | 'critical';
  workouts_done: number;
  workouts_target: number;
  workouts_pct: number;
  workouts_left: number;
  free_month: number;
  savings_month: number;
  savings_rate: number;
}

export interface Segment {
  series: Series;
  label: string;
  time: string;
  left: number;
  width: number;
}

export interface WeekRow {
  date: string;
  day: string;
  is_today: boolean;
  workout_status: '' | 'done' | 'skipped' | 'planned';
  segments: Segment[];
}

export interface Week {
  rows: WeekRow[];
  ticks: { label: string; left: number }[];
  legend: { series: Series; label: string }[];
  note: string;
}

export interface SpendDay {
  day: string;
  date: string;
  amount: number;
  future: boolean;
  is_today: boolean;
  height: number;
  over: boolean;
}

export interface Spend {
  days: SpendDay[];
  daily_limit: number;
  limit_pos: number;
}

export interface Change {
  id: number;
  category: string;
  summary: string;
}

export interface TellResult {
  message_id: number;
  reply: string;
  follow_up: string | null;
  added: Change[];
  removed: Change[];
  rejected: { category: string; error: string }[];
  unchanged?: { category: string; summary: string }[];
  error?: string;
}

export interface Message {
  id: number;
  text: string;
  created_at: string;
  reply: string | null;
  follow_up: string | null;
  result: Partial<TellResult>;
}

export interface Dashboard {
  date: string;
  today: string;
  prev: string;
  next: string;
  provider: string;
  brief: Brief;
  kpi: Kpi;
  week: Week;
  spend: Spend;
  last: Message | null;
}

export type FactValue = string | number | boolean | null | string[];

export interface Fact {
  id: number;
  category: string;
  data: Record<string, FactValue>;
  origin: 'ai' | 'user' | 'seed';
  source_message_id: number | null;
  summary: string;
}

export interface ChatChange {
  action: 'added' | 'updated' | 'removed';
  category: string;
  summary: string;
  id: number | null;
}

export interface ChatTurn {
  role: 'user' | 'assistant';
  text: string;
  changes: ChatChange[];
}
