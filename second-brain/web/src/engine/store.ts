// The app's data, as one JSON document (port of secondbrain/db.py's tables).
// Persisted through a small adapter: Claude storage in the artifact, memory in tests.
import type { ChatChange, ChatTurn, Message } from '../types';
import { summarizeFact } from './models';
import type { FactRow } from './profile';
import { addDays } from './schedule';

export interface State {
  version: 1;
  nextId: number;
  facts: FactRow[];
  messages: Message[];
  chat: ChatTurn[];
  briefs: Record<string, { hash: string; ai: any }>;
}

export const emptyState = (): State => ({ version: 1, nextId: 1, facts: [], messages: [], chat: [], briefs: {} });

// Claude storage documents are capped at 256 KiB: keep the growing lists bounded.
const MAX_MESSAGES = 150, MAX_CHAT = 80, MAX_BRIEFS = 14;

const now = () => new Date().toISOString().slice(0, 19);

export interface Persist {
  load(): Promise<State | null>;
  save(s: State): Promise<void>;
}

export class MemoryPersist implements Persist {
  state: State | null;
  constructor(s: State | null = null) { this.state = s; }
  async load() { return this.state ? structuredClone(this.state) : null; }
  async save(s: State) { this.state = structuredClone(s); }
}

/** In-memory state with a write-behind queue: at most one save in flight, the latest state wins. */
export class Store {
  s: State;
  private saving: Promise<void> | null = null;
  private dirty = false;
  constructor(private persist: Persist, initial: State) { this.s = initial; }

  static async open(persist: Persist): Promise<Store> {
    const loaded = await persist.load();
    return new Store(persist, loaded && loaded.version === 1 ? loaded : emptyState());
  }

  /** Save after a change; resolves when the latest state is stored. */
  commit(): Promise<void> {
    this.dirty = true;
    if (!this.saving) {
      this.saving = (async () => {
        try {
          while (this.dirty) {
            this.dirty = false;
            this.trim();
            await this.persist.save(this.s);
          }
        } finally {
          this.saving = null;
        }
      })();
    }
    return this.saving;
  }

  private trim() {
    this.s.messages = this.s.messages.slice(0, MAX_MESSAGES);   // newest first
    this.s.chat = this.s.chat.slice(-MAX_CHAT);
    const days = Object.keys(this.s.briefs).sort().slice(0, -MAX_BRIEFS);
    for (const d of days) delete this.s.briefs[d];
  }

  // ---- facts
  facts(category?: string) {
    return this.s.facts.filter((f) => !category || f.category === category);
  }
  getFact(id: number) { return this.s.facts.find((f) => f.id === id) ?? null; }
  addFact(category: string, data: Record<string, any>, origin = 'user', sourceMessageId: number | null = null): number {
    const id = this.s.nextId++;
    this.s.facts.push({ id, category, data, origin, source_message_id: sourceMessageId, created_at: now(), updated_at: now() });
    return id;
  }
  updateFact(id: number, data: Record<string, any>, origin = 'user') {
    const f = this.getFact(id);
    if (f) Object.assign(f, { data, origin, updated_at: now() });
  }
  deleteFact(id: number) { this.s.facts = this.s.facts.filter((f) => f.id !== id); }

  // ---- messages typed into the dashboard box
  addMessage(text: string): Message {
    const m: Message = { id: this.s.nextId++, text, created_at: now(), reply: null, follow_up: null, result: {} };
    this.s.messages.unshift(m);
    return m;
  }
  deleteMessage(id: number, withFacts: boolean) {
    if (withFacts) this.s.facts = this.s.facts.filter((f) => f.source_message_id !== id);
    this.s.messages = this.s.messages.filter((m) => m.id !== id);
  }

  // ---- assistant chat
  addChat(role: 'user' | 'assistant', text: string, changes: ChatChange[] = []) { this.s.chat.push({ role, text, changes }); }
  chatHistory(limit = 200): ChatTurn[] {
    const out = this.s.chat.slice(-limit);
    while (out.length && out[0].role !== 'user') out.shift();
    return out;
  }

  // ---- briefs (the AI part only, cached per day + profile version)
  profileHash(today: string): string {
    const since = addDays(today, -7);
    const text = this.s.facts
      .filter((f) => f.category !== 'log' || (f.data.date ?? '') >= since)
      .map((f) => `${f.id}|${f.category}|${JSON.stringify(sortKeys(f.data))}`).join('\n');
    let h = 2166136261;
    for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619) >>> 0;
    return h.toString(16);
  }
  clearBriefs() { this.s.briefs = {}; }

  wipe() { this.s = { ...emptyState(), nextId: this.s.nextId }; }
  export() {
    return { exported_at: now(), facts: this.s.facts, messages: this.s.messages, assistant_chat: this.s.chat };
  }
  summary(id: number) {
    const f = this.getFact(id);
    return f ? summarizeFact(f.category, f.data) : '';
  }
}

function sortKeys(o: Record<string, any>) {
  return Object.fromEntries(Object.keys(o).sort().map((k) => [k, o[k]]));
}
