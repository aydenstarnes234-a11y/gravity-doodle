import { AnimatePresence, motion } from 'framer-motion';
import { useEffect, useState } from 'react';
import { api } from '../api';
import { askConfirm } from '../confirm';
import type { Message } from '../types';

export default function History() {
  const [messages, setMessages] = useState<Message[] | null>(null);
  const load = () => api.messages().then((r) => setMessages(r.messages));
  useEffect(() => {
    load();
    window.addEventListener('sb:data-changed', load);
    return () => window.removeEventListener('sb:data-changed', load);
  }, []);

  async function remove(id: number, withFacts: boolean) {
    if (withFacts && !(await askConfirm('Also delete facts learned from this message?'))) return;
    await api.deleteMessage(id, withFacts);
    load();
  }

  if (!messages) return <p className="text-white/60">Loading...</p>;
  return (
    <div className="space-y-4">
      <section className="glass-card rounded-2xl p-5">
        <h1 className="text-lg font-semibold">Message history</h1>
        <p className="text-sm text-white/60 mt-1">
          Every message you've sent and exactly what was learned from it. Deleting a message keeps the facts unless you choose "with facts".
        </p>
      </section>
      <AnimatePresence>
        {messages.map((m, i) => (
          <motion.section
            key={m.id}
            layout
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ delay: Math.min(i, 10) * 0.03 }}
            className="glass-card rounded-2xl p-5"
          >
            <p className="text-xs text-white/50">#{m.id} · {m.created_at.replace('T', ' ')}</p>
            <p className="mt-1 whitespace-pre-wrap">{m.text}</p>
            <div className="mt-2 border-l-2 border-[var(--accent)] pl-3 text-sm">
              {m.reply}
              {m.follow_up && <span className="text-amber-400"> Asked: {m.follow_up}</span>}
              {m.result.added?.map((a) => <p key={`a${a.id}`} className="text-emerald-400">+ #{a.id} {a.category}: {a.summary}</p>)}
              {m.result.removed?.map((a) => <p key={`r${a.id}`} className="text-white/50">- #{a.id} {a.category}: {a.summary}</p>)}
              {m.result.unchanged?.map((a, j) => <p key={`u${j}`} className="text-white/50">= {a.category}: {a.summary} (already known)</p>)}
              {m.result.rejected?.map((a, j) => <p key={`x${j}`} className="text-[var(--critical)]">x {a.category}: {a.error}</p>)}
              {m.result.error && <p className="text-[var(--critical)]">AI error: {m.result.error}</p>}
            </div>
            <div className="flex gap-2 mt-3">
              <button className="btn-ghost text-sm" onClick={() => remove(m.id, false)}>Delete message</button>
              <button className="btn-danger text-sm" onClick={() => remove(m.id, true)}>Delete with facts</button>
            </div>
          </motion.section>
        ))}
      </AnimatePresence>
      {!messages.length && <p className="glass-card rounded-2xl p-5 text-white/60">No messages yet.</p>}
    </div>
  );
}
