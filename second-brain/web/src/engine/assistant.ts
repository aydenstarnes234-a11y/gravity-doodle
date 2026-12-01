// Port of secondbrain/assistant.py: tools that read and change everything, run by Claude on the viewer's plan.
import type { ChatChange, ChatTurn } from '../types';
import { summarize } from './budget';
import { CATEGORIES, normalizeFact, SINGLETONS, summarizeFact, ValidationError } from './models';
import { Profile } from './profile';
import { planDay } from './routine';
import { addDays, type ISODate } from './schedule';
import type { Store } from './store';

const FIELDS: Record<string, string> = {
  schedule: 'label, kind (school|work|commitment|free|other), days (list of mon..sun), start HH:MM, end HH:MM, location?, commute_minutes? (drive there), commute_back_minutes? (drive home after, if different), start_date?/end_date? YYYY-MM-DD',
  sleep: 'wake HH:MM, bed HH:MM',
  gym: 'name, location?, session_minutes?, travel_minutes?, alternate_gym?, soccer_minutes?',
  income: 'amount, period (week|biweek|month|year), source?',
  expense: 'name, amount, period (week|biweek|month|year), category',
  savings_goal: 'amount, period (week|biweek|month|year)',
  food: 'item, sentiment (like|dislike|allergy)',
  cooking: 'max_minutes?, food_budget_per_week?',
  goal: 'area (health|money|other), text, target?, workouts_per_week?',
  log: 'type (workout|workout_skipped|meal|spend|income_received|other), date YYYY-MM-DD, description, amount?, category?',
  no_school: 'label, start_date YYYY-MM-DD, end_date? YYYY-MM-DD',
  note: 'text',
};

export interface ToolDef { name: string; description: string; inputSchema?: Record<string, unknown> }

export const TOOLS: ToolDef[] = [
  { name: 'add_fact', description: 'Store a new fact. Returns the stored fact. Categories sleep, gym, cooking, savings_goal hold one value: adding one replaces the old one. Fields are listed in the instructions.',
    inputSchema: { type: 'object', properties: { category: { type: 'string', enum: Object.keys(CATEGORIES) }, data: { type: 'object' } }, required: ['category', 'data'] } },
  { name: 'update_fact', description: 'Change some fields of a stored fact by id; only the fields you pass change. Returns the stored fact.',
    inputSchema: { type: 'object', properties: { id: { type: 'integer' }, changes: { type: 'object' } }, required: ['id', 'changes'] } },
  { name: 'delete_facts', description: 'Delete stored facts by id. Returns the ids deleted.',
    inputSchema: { type: 'object', properties: { ids: { type: 'array', items: { type: 'integer' } } }, required: ['ids'] } },
  { name: 'list_facts', description: 'Everything stored, each with its id (also given in the message). Use if you need to re-check after changes.',
    inputSchema: { type: 'object', properties: { category: { type: 'string' } } } },
  { name: 'get_day_plan', description: 'The planned timeline (school, work, drives, meals, workouts, wind-down) and this week\'s budget numbers for a date YYYY-MM-DD.',
    inputSchema: { type: 'object', properties: { date: { type: 'string' } } } },
  { name: 'list_messages', description: 'Recent messages typed into the dashboard box, with ids.', inputSchema: { type: 'object', properties: {} } },
  { name: 'delete_message', description: 'Delete one message; with_facts also deletes the facts learned from it.',
    inputSchema: { type: 'object', properties: { id: { type: 'integer' }, with_facts: { type: 'boolean' } }, required: ['id'] } },
  { name: 'reset_everything', description: 'Delete ALL facts and messages; reseed=true reloads the seed profile. The person is asked to confirm on screen.',
    inputSchema: { type: 'object', properties: { reseed: { type: 'boolean' } }, required: ['reseed'] } },
];

export const INSTRUCTIONS = `You are the assistant inside the user's Second Brain dashboard: a personal planner for school, work shifts,
workouts, meals and money. You can read and change everything it stores with your tools; the dashboard's timeline,
routine, meals and budget are recomputed from those facts, so changing a fact is how you change the plan.

Do what the user asks. The current stored facts (with ids) come with each message. To change something, update or
replace the existing fact rather than adding a duplicate. Times are 24h HH:MM; dates are YYYY-MM-DD.
Fields per category:
${Object.entries(FIELDS).map(([k, v]) => `- ${k}: ${v}`).join('\n')}
If a tool returns an error, fix the input and try again, or tell the user what's wrong.
You cannot change the app's design or code - say so if asked.
Reply briefly in plain language: what you changed (or found) and anything you need from them.`;

export const TELL_HINT = `This came from the dashboard's quick-input box: store what it says (schedule, sleep, gym, money, food, goals,
or what happened today as a log: workouts done or skipped, meals, money spent). Resolve dates relative to today.
If a purchase has no amount, log it without one and ask roughly how much. Reply in one short sentence.`;

export class Changes {
  items: ChatChange[] = [];
  add(action: ChatChange['action'], category: string, summary: string, id: number | null = null) {
    this.items.push({ action, category, summary, id });
  }
}

export type Confirm = (message: string) => Promise<boolean>;

export function factsForPrompt(store: Store, today: ISODate) {
  const since = addDays(today, -30);
  return store.facts().filter((f) => f.category !== 'log' || (f.data.date ?? '') >= since)
    .map((f) => ({ id: f.id, category: f.category, data: f.data }));
}

/** Run one tool call against the store. Throws Error (sent back to Claude) for a bad request. */
export async function executeTool(store: Store, name: string, args: Record<string, any>, changes: Changes, today: ISODate,
  confirm: Confirm, sourceMessageId: number | null = null): Promise<unknown> {
  args = args || {};
  switch (name) {
    case 'list_facts':
      return factsForPrompt(store, today).filter((f) => !args.category || f.category === args.category);
    case 'add_fact': {
      const cat = String(args.category ?? '');
      if (!(cat in CATEGORIES)) throw new Error(`unknown category '${cat}'`);
      let data;
      try { data = normalizeFact(cat, args.data ?? {}, today); } catch (e) {
        throw new Error(`not saved: ${(e as Error).message}`);
      }
      if (SINGLETONS.has(cat)) {
        for (const old of store.facts(cat)) { store.deleteFact(old.id); changes.add('removed', cat, summarizeFact(cat, old.data), old.id); }
      }
      const id = store.addFact(cat, data, sourceMessageId ? 'ai' : 'user', sourceMessageId);
      changes.add('added', cat, summarizeFact(cat, data), id);
      return { ok: true, id, stored: data };
    }
    case 'update_fact': {
      const f = store.getFact(Number(args.id));
      if (!f) throw new Error(`no fact with id ${args.id}`);
      let data;
      try { data = normalizeFact(f.category, { ...f.data, ...(args.changes ?? {}) }, today); } catch (e) {
        if (e instanceof ValidationError) throw new Error(`not saved: ${e.message}`);
        throw e;
      }
      store.updateFact(f.id, data, 'user');
      changes.add('updated', f.category, summarizeFact(f.category, data), f.id);
      return { ok: true, id: f.id, stored: data };
    }
    case 'delete_facts': {
      const ids = (Array.isArray(args.ids) ? args.ids : []).map(Number).filter((id: number) => store.getFact(id));
      if (ids.length > 3 && !(await confirm(`The assistant wants to delete ${ids.length} items. Allow it?`))) {
        throw new Error('the user declined this deletion on screen');
      }
      for (const id of ids) {
        const f = store.getFact(id)!;
        store.deleteFact(id);
        changes.add('removed', f.category, summarizeFact(f.category, f.data), id);
      }
      return { deleted: ids };
    }
    case 'get_day_plan': {
      const d = args.date && /^\d{4}-\d{2}-\d{2}$/.test(String(args.date)) ? String(args.date) : today;
      const p = Profile.fromFacts(store.facts());
      const plan = planDay(p, d);
      const m = summarize(p.income, p.expenses, p.savingsGoal, p.logs, d, p.foodBudgetPerWeek);
      return {
        date: plan.date, weekday: plan.weekday,
        timeline: plan.items.map(({ start, end, label }) => ({ start, end, label })),
        open_time: plan.open_gaps, workouts: plan.week.note,
        budget: { weekly_allowance: m.weekly_allowance, week_spent: m.week_spent, week_remaining: m.week_remaining, monthly_free: m.monthly_free, flags: m.flags },
      };
    }
    case 'list_messages':
      return store.s.messages.slice(0, 20).map((m) => ({ id: m.id, text: m.text, created_at: m.created_at }));
    case 'delete_message': {
      const id = Number(args.id);
      if (!store.s.messages.some((m) => m.id === id)) throw new Error(`no message with id ${id}`);
      store.deleteMessage(id, Boolean(args.with_facts));
      changes.add('removed', 'message', `message #${id}${args.with_facts ? ' and its facts' : ''}`);
      return { ok: true };
    }
    case 'reset_everything': {
      const reseed = Boolean(args.reseed);
      if (!(await confirm(reseed ? 'The assistant wants to replace everything with your seed profile. Allow it?' : 'The assistant wants to delete ALL your data. Allow it?'))) {
        throw new Error('the user declined the reset on screen');
      }
      store.wipe();
      if (reseed) (await import('./seed')).seed(store);
      changes.add('removed', 'everything', reseed ? 'all data, reloaded the seed profile' : 'all facts and messages');
      return { ok: true };
    }
  }
  throw new Error(`unknown tool '${name}'`);
}

/** What the page needs from "ask Claude": tool use when available, otherwise a JSON list of operations. */
export interface Claude {
  canUseTools: boolean;
  withTools(turns: ChatTurnInput[], tools: (ToolDef & { execute: (input: Record<string, unknown>) => Promise<unknown> })[]): Promise<string>;
  json(prompt: string | ChatTurnInput[]): Promise<any>;
}
export interface ChatTurnInput { role: 'user' | 'assistant'; content: string }

function currentData(store: Store, today: ISODate) {
  return `Today is ${today}.\nStored facts (JSON, with ids):\n${JSON.stringify(factsForPrompt(store, today))}`;
}

/** One assistant turn (chat panel or the quick-input box). Applies changes to the store and returns the reply. */
export async function runAssistant(store: Store, claude: Claude, history: ChatTurn[], text: string, today: ISODate,
  confirm: Confirm, opts: { tell?: boolean; sourceMessageId?: number | null } = {}): Promise<{ reply: string; changes: ChatChange[] }> {
  const changes = new Changes();
  const turns: ChatTurnInput[] = [
    { role: 'user', content: INSTRUCTIONS },
    ...history.slice(-20).map((h) => ({ role: h.role, content: h.text })),
    { role: 'user', content: `${currentData(store, today)}\n\n${opts.tell ? TELL_HINT + '\n\n' : ''}Message: ${text}` },
  ];
  const run = (name: string) => (input: Record<string, unknown>) =>
    executeTool(store, name, input, changes, today, confirm, opts.sourceMessageId ?? null);

  let reply: string;
  if (claude.canUseTools) {
    reply = await claude.withTools(turns, TOOLS.map((t) => ({ ...t, execute: run(t.name) })));
  } else {
    // Fallback when this view can't run page tools: Claude returns the operations as JSON and the page applies them.
    turns[turns.length - 1].content += `\n\nReply with only a JSON object {"reply": string, "operations": [{"tool": one of ${
      JSON.stringify(TOOLS.filter((t) => !['list_facts', 'get_day_plan', 'list_messages'].includes(t.name)).map((t) => t.name))}, "input": object}]}.`;
    const out = await claude.json(turns);
    const errors: string[] = [];
    for (const op of Array.isArray(out?.operations) ? out.operations : []) {
      try { await run(String(op.tool))(op.input ?? {}); } catch (e) { errors.push((e as Error).message); }
    }
    reply = String(out?.reply ?? 'Done.') + (errors.length ? `\n\n(Couldn't do part of it: ${errors.join('; ')})` : '');
  }
  return { reply: (reply || 'Done.').trim(), changes: changes.items };
}
