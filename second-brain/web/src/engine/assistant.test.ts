import { runAssistant, type Claude } from './assistant';
import { buildBrief } from './brief';
import { seed } from './seed';
import { MemoryPersist, Store } from './store';

const TODAY = '2026-12-01';
const seeded = async () => { const s = await Store.open(new MemoryPersist()); seed(s); return s; };
const sundayId = (s: Store) => s.facts('schedule').find((f) => JSON.stringify(f.data.days) === '["sun"]')!.id;

function toolClaude(script: (tools: Record<string, (i: any) => Promise<unknown>>) => Promise<string>): Claude & { prompts: string[] } {
  const prompts: string[] = [];
  return {
    prompts,
    canUseTools: true,
    withTools: async (turns, tools) => {
      prompts.push(turns[turns.length - 1].content);
      return script(Object.fromEntries(tools.map((t) => [t.name, t.execute])));
    },
    json: async () => { throw new Error('not used'); },
  };
}

test('tools change the data with the same validation as the Python app', async () => {
  const s = await seeded();
  const id = sundayId(s);
  const claude = toolClaude(async (t) => {
    await t.update_fact({ id, changes: { start: '4pm' } });
    await expect(t.update_fact({ id, changes: { end: '09:00' } })).rejects.toThrow(/before start/);
    await t.add_fact({ category: 'savings_goal', data: { amount: '100', period: 'week' } });
    return 'Done.';
  });
  const out = await runAssistant(s, claude, [], 'move sunday to 4pm and save $100/week', TODAY, async () => true);
  expect(s.getFact(id)!.data.start).toBe('16:00');
  expect(s.getFact(id)!.data.end).toBe('22:45');
  expect(s.facts('savings_goal')[0].data).toEqual({ amount: 100, period: 'week' });
  expect(out.changes.map((c) => c.action)).toEqual(['updated', 'added']);
  expect(claude.prompts[0]).toContain('Today is 2026-12-01');
  expect(claude.prompts[0]).toContain(`"id":${id}`);
  expect(buildBrief(s, '2026-12-06').brief.plan.items.find((i) => i.kind === 'work')!.start).toBe('16:00');
});

test('big deletions and resets need an on-screen yes', async () => {
  const s = await seeded();
  const notes = s.facts('note').map((f) => f.id);
  const claude = toolClaude(async (t) => {
    await expect(t.delete_facts({ ids: notes })).rejects.toThrow(/declined/);
    await expect(t.reset_everything({ reseed: false })).rejects.toThrow(/declined/);
    return 'You said no.';
  });
  await runAssistant(s, claude, [], 'delete all notes and reset', TODAY, async () => false);
  expect(s.facts('note').length).toBe(notes.length);
});

test('falls back to a JSON list of operations when this view cannot run tools', async () => {
  const s = await seeded();
  const id = sundayId(s);
  const claude: Claude = {
    canUseTools: false,
    withTools: async () => { throw new Error('not used'); },
    json: async (turns) => {
      expect((turns as { content: string }[]).at(-1)!.content).toContain('"operations"');
      return { reply: 'Moved it.', operations: [{ tool: 'update_fact', input: { id, changes: { start: '16:00' } } }, { tool: 'update_fact', input: { id: 99999, changes: {} } }] };
    },
  };
  const out = await runAssistant(s, claude, [], 'move sunday to 4pm', TODAY, async () => true);
  expect(s.getFact(id)!.data.start).toBe('16:00');
  expect(out.reply).toContain("Couldn't do part of it: no fact with id 99999");
});

test('quick-input box tags facts with the message they came from', async () => {
  const s = await seeded();
  const m = s.addMessage('spent $14 on lunch');
  const claude = toolClaude(async (t) => {
    await t.add_fact({ category: 'log', data: { type: 'spend', description: 'Lunch', amount: 14, category: 'food' } });
    return 'Logged $14 lunch.';
  });
  await runAssistant(s, claude, [], m.text, TODAY, async () => true, { tell: true, sourceMessageId: m.id });
  const log = s.facts('log')[0];
  expect(log.source_message_id).toBe(m.id);
  expect(log.origin).toBe('ai');
  expect(log.data.date).toBe(TODAY);
  s.deleteMessage(m.id, true);
  expect(s.facts('log')).toEqual([]);
});

test('store saves one write at a time and keeps the latest state', async () => {
  const saves: number[] = [];
  const persist = new MemoryPersist();
  const slow = { load: () => persist.load(), save: async (st: any) => { await new Promise((r) => setTimeout(r, 5)); saves.push(st.facts.length); await persist.save(st); } };
  const s = await Store.open(slow);
  s.addFact('note', { text: 'a' }); const p1 = s.commit();
  s.addFact('note', { text: 'b' }); const p2 = s.commit();
  s.addFact('note', { text: 'c' }); await Promise.all([p1, p2, s.commit()]);
  expect(saves[saves.length - 1]).toBe(3);
  expect(saves.length).toBeLessThanOrEqual(2);
  expect((await persist.load())!.facts.length).toBe(3);
});
