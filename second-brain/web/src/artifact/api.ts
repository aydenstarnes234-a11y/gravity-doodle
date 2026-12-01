// The Claude-page version of src/api.ts: same functions, no server. Data lives in this page's Claude
// storage (owner-only), and the AI parts ask Claude on the viewer's own plan. Swapped in by the
// "artifact" build (vite --mode artifact).
import { askConfirm } from '../confirm';
import { runAssistant, type Claude, type ChatTurnInput } from '../engine/assistant';
import { BRIEF_INSTRUCTIONS, buildBrief } from '../engine/brief';
import { kpis, dailySpending, weekSchedule } from '../engine/dashboard';
import { CATEGORIES, normalizeFact, summarizeFact } from '../engine/models';
import { Profile } from '../engine/profile';
import { planWeekWorkouts } from '../engine/routine';
import { addDays, localToday } from '../engine/schedule';
import { seed } from '../engine/seed';
import { MemoryPersist, Store, type Persist, type State } from '../engine/store';
import type { ChatChange, ChatTurn, Dashboard, Fact, FactValue, Message, TellResult } from '../types';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) { super(message); this.status = status; }
}

// ---- platform capabilities ----------------------------------------------------
type Use = (name: string) => Promise<any>;
const use: Use = (name) => ((window as any).claude?.use ? (window as any).claude.use(name) : Promise.resolve(null));

const DOC = 'brain/state';
let notes: string[] = [];

class ClaudeStorage implements Persist {
  constructor(private db: any) {}
  async load(): Promise<State | null> {
    const snap = await Promise.race([
      this.db.doc(DOC).get(),
      new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 10_000)),
    ]) as { exists: boolean; data(): unknown };
    // Snapshots are frozen (read-only); the store edits its state in place, so work on a deep copy.
    return snap.exists ? (JSON.parse(JSON.stringify(snap.data())) as State) : null;
  }
  async save(s: State) {
    try {
      await this.db.doc(DOC).set(JSON.parse(JSON.stringify(s)));
    } catch (e: any) {
      if (e?.code === 'unavailable') {
        await new Promise((r) => setTimeout(r, 500 + Math.random() * 1000));
        await this.db.doc(DOC).set(JSON.parse(JSON.stringify(s)));
      } else {
        notes = [`Couldn't save your last change (${e?.code ?? 'error'}). Reload the page to see what was kept.`];
        throw e;
      }
    }
  }
}

let storeP: Promise<Store> | null = null;
function store(): Promise<Store> {
  storeP ??= (async () => {
    const db = await use('db');
    if (!db) {
      notes = ["Your data can't be saved in this view. Open this page while signed in to Claude to keep changes."];
      return Store.open(new MemoryPersist());
    }
    try {
      return await Store.open(new ClaudeStorage(db));
    } catch {
      storeP = null;
      throw new ApiError(503, "Couldn't reach your saved data yet. Check your connection, then reload the page.");
    }
  })();
  return storeP;
}

// ---- asking Claude ---------------------------------------------------------------
function sampleError(e: any): string {
  switch (e?.code) {
    case 'not_granted': return 'This page isn\'t allowed to use Claude. Reload it and choose Allow when asked to turn the AI on.';
    case 'rate_limited': return e?.reason === 'usage_limit' ? 'You\'ve hit your Claude usage limit for now. Try again later.' : 'Too many requests at once. Wait a moment and try again.';
    case 'sampling_disabled': return 'Claude isn\'t available for this account.';
    case 'session_expired': return 'Sign in to Claude again, then retry.';
    case 'refused': return 'Claude declined that request. Try rewording it.';
    case 'invalid_json': return 'Claude\'s answer came back in the wrong format. Try again.';
    case 'cancelled': return 'Stopped.';
    default: return 'Claude couldn\'t be reached just now. Try again.';
  }
}

let claudeP: Promise<Claude | null> | null = null;
function claude(): Promise<Claude | null> {
  claudeP ??= (async () => {
    const sample = await use('sample');
    if (!sample) return null;
    const limits = await sample.limits().catch(() => null);
    return {
      canUseTools: Boolean(limits?.tools),
      withTools: async (turns: ChatTurnInput[], tools) => {
        const r = await sample(turns, {
          modelTier: 'quick',
          tools: tools.map((t) => ({ name: t.name, description: t.description, inputSchema: t.inputSchema,
            execute: (input: Record<string, unknown>) => t.execute(input) })),
        });
        return r.text as string;
      },
      json: (prompt: string | ChatTurnInput[]) => sample.json(prompt, { modelTier: 'default', cache: false }),
    } satisfies Claude;
  })();
  return claudeP;
}

// ---- the daily brief's AI part ------------------------------------------------
const briefJobs = new Map<string, Promise<void>>();
const briefErrors = new Map<string, string>();

function writeBrief(s: Store, day: string, payload: object): Promise<void> {
  if (briefJobs.has(day)) return briefJobs.get(day)!;
  const job = (async () => {
    const c = await claude();
    if (!c) { briefErrors.set(day, 'Claude isn\'t available in this view.'); return; }
    try {
      const ai = await c.json(`${BRIEF_INSTRUCTIONS}\n\nToday's data:\n${JSON.stringify(payload)}`);
      if (!ai || typeof ai !== 'object') throw { code: 'invalid_json' };
      s.s.briefs[day] = { hash: s.profileHash(day), ai };
      briefErrors.delete(day);
      await s.commit();
    } catch (e) {
      briefErrors.set(day, sampleError(e));
    } finally {
      briefJobs.delete(day);
      window.dispatchEvent(new Event('sb:data-changed'));
    }
  })();
  briefJobs.set(day, job);
  return job;
}

async function dashboard(date?: string): Promise<Dashboard> {
  const s = await store();
  const today = localToday();
  const d = date ?? today;
  const { brief, money, payload } = buildBrief(s, d);
  // Write today's brief automatically the first time it's opened; any other day (or a refresh) is a button press.
  if (!s.s.briefs[d] && d === today && !briefErrors.has(d) && !briefJobs.has(d)) writeBrief(s, d, payload);
  if (briefJobs.has(d)) brief.ai_status = 'Claude is writing your meals and priorities...';
  else if (!s.s.briefs[d] && d !== today) brief.ai_status = 'Tap Regenerate brief to have Claude write meals and priorities for this day.';
  if (briefErrors.has(d)) brief.ai_error = briefErrors.get(d)!;
  if (notes.length) brief.ai_status = [notes.join(' '), brief.ai_status].filter(Boolean).join(' ');
  const p = Profile.fromFacts(s.facts());
  return {
    date: d, today, prev: addDays(d, -1), next: addDays(d, 1), provider: 'Claude (your plan)',
    brief, kpi: kpis(money, planWeekWorkouts(p, d)), week: weekSchedule(p, d), spend: dailySpending(p, d, money.weekly_allowance),
    last: s.s.messages[0] ?? null,
  };
}

// ---- assistant + quick input -------------------------------------------------
async function needClaude(): Promise<Claude> {
  const c = await claude();
  if (!c) throw new ApiError(503, 'Claude isn\'t available in this view. Open the page in Claude while signed in.');
  return c;
}

async function tell(text: string): Promise<TellResult> {
  const s = await store();
  const m = s.addMessage(text);
  let reply: string, changes: ChatChange[] = [];
  try {
    ({ reply, changes } = await runAssistant(s, await needClaude(), [], text, localToday(), askConfirm, { tell: true, sourceMessageId: m.id }));
  } catch (e) {
    reply = `Saved your message, but couldn't analyze it: ${e instanceof ApiError ? e.message : sampleError(e)}`;
  }
  const result: TellResult = {
    message_id: m.id, reply, follow_up: null, rejected: [],
    added: changes.filter((c) => c.action !== 'removed').map((c) => ({ id: c.id ?? 0, category: c.category, summary: c.summary })),
    removed: changes.filter((c) => c.action === 'removed').map((c) => ({ id: c.id ?? 0, category: c.category, summary: c.summary })),
  };
  Object.assign(m, { reply, result });
  await s.commit();
  return result;
}

async function chat(text: string): Promise<{ reply: string; changes: ChatChange[] }> {
  const s = await store();
  const history = s.chatHistory(40);
  s.addChat('user', text);
  let out: { reply: string; changes: ChatChange[] };
  try {
    out = await runAssistant(s, await needClaude(), history, text, localToday(), askConfirm);
  } catch (e) {
    out = { reply: `I couldn't do that: ${e instanceof ApiError ? e.message : sampleError(e)}`, changes: [] };
  }
  s.addChat('assistant', out.reply, out.changes);
  await s.commit();
  return out;
}

// ---- the same surface as src/api.ts -------------------------------------------
const withSummary = (f: State['facts'][number]): Fact => ({ ...f, origin: f.origin as Fact['origin'], data: f.data as Fact['data'], summary: summarizeFact(f.category, f.data) });

export const api = {
  mode: 'artifact' as const,
  session: async () => ({ has_password: true, authenticated: true }),
  setup: async (_p: string, _c: string): Promise<{ ok: true }> => ({ ok: true }),
  login: async (_p: string): Promise<{ ok: true }> => ({ ok: true }),
  logout: async (): Promise<{ ok: true }> => ({ ok: true }),
  changePassword: async (_c: string, _p: string, _n: string): Promise<{ ok: true }> => {
    throw new ApiError(400, 'Your Claude account protects this page - there\'s no separate password.');
  },

  dashboard,
  regenerate: async (date: string) => {
    const s = await store();
    briefErrors.delete(date);
    await writeBrief(s, date, buildBrief(s, date).payload);
    return dashboard(date);
  },
  tell,

  facts: async () => ({ categories: CATEGORIES, facts: (await store()).facts().map(withSummary) }),
  editFact: async (id: number, data: Record<string, FactValue>): Promise<Fact> => {
    const s = await store();
    const f = s.getFact(id);
    if (!f) throw new ApiError(404, 'That fact no longer exists.');
    const merged = { ...f.data, ...Object.fromEntries(Object.entries(data).filter(([k]) => k in f.data)) };
    try {
      s.updateFact(id, normalizeFact(f.category, merged, localToday()), 'user');
    } catch (e) {
      throw new ApiError(400, `Not saved: ${(e as Error).message}`);
    }
    await s.commit();
    return withSummary(s.getFact(id)!);
  },
  deleteFact: async (id: number): Promise<{ ok: true }> => { const s = await store(); s.deleteFact(id); await s.commit(); return { ok: true }; },

  messages: async (): Promise<{ messages: Message[] }> => ({ messages: (await store()).s.messages }),
  deleteMessage: async (id: number, withFacts: boolean): Promise<{ ok: true }> => {
    const s = await store(); s.deleteMessage(id, withFacts); await s.commit(); return { ok: true };
  },

  chatHistory: async (): Promise<{ history: ChatTurn[] }> => ({ history: (await store()).chatHistory() }),
  chat,
  clearChat: async (): Promise<{ ok: true }> => { const s = await store(); s.s.chat = []; await s.commit(); return { ok: true }; },

  exportData: async () => (await store()).export(),
  wipe: async (reseed: boolean): Promise<{ ok: true }> => {
    const s = await store();
    s.wipe();
    if (reseed) seed(s);
    await s.commit();
    return { ok: true };
  },
};

export { money } from '../moneyfmt';
