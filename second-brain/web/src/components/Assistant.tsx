import { AnimatePresence, motion } from 'framer-motion';
import { Bot, Loader2, Minus, Pencil, Plus, Send, Sparkles, Trash2, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { askConfirm } from '../confirm';
import type { ChatChange, ChatTurn } from '../types';

const SUGGESTIONS = [
  'Move my Sunday shift to 4pm',
  'I want to save $100 a week',
  'I spent $14 on lunch today',
  'What does Saturday look like?',
];

const changeIcon = { added: Plus, updated: Pencil, removed: Minus } as const;
const changeColor = { added: 'text-emerald-400', updated: 'text-sky-300', removed: 'text-white/60' } as const;

function Changes({ changes }: { changes: ChatChange[] }) {
  if (!changes.length) return null;
  return (
    <ul className="mt-2 space-y-1 text-xs">
      {changes.map((c, i) => {
        const Icon = changeIcon[c.action] ?? Pencil;
        return (
          <li key={i} className={`flex items-start gap-1.5 ${changeColor[c.action] ?? ''}`}>
            <Icon size={12} className="mt-0.5 shrink-0" /> <span><b className="font-medium">{c.category}</b>: {c.summary}</span>
          </li>
        );
      })}
    </ul>
  );
}

/** Floating chat: an assistant that can read and change everything in the dashboard. */
export default function Assistant() {
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open) api.chatHistory().then((r) => setTurns(r.history)).catch(() => {});
  }, [open]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [turns, busy]);

  async function send(t: string = text) {
    const msg = t.trim();
    if (!msg || busy) return;
    setText('');
    setError(null);
    setBusy(true);
    setTurns((prev) => [...prev, { role: 'user', text: msg, changes: [] }]);
    try {
      const r = await api.chat(msg);
      setTurns((prev) => [...prev, { role: 'assistant', text: r.reply, changes: r.changes }]);
      if (r.changes.length) window.dispatchEvent(new Event('sb:data-changed'));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    if (!(await askConfirm('Clear the chat history? (Your data stays as it is.)'))) return;
    await api.clearChat();
    setTurns([]);
  }

  return (
    <>
      <AnimatePresence>
        {!open && (
          <motion.button
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0, opacity: 0 }}
            whileHover={{ scale: 1.06, y: -2 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setOpen(true)}
            className="fixed bottom-5 right-5 z-40 flex items-center gap-2 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 px-5 py-3 font-medium shadow-2xl shadow-fuchsia-900/40"
            aria-label="Open the assistant"
          >
            <Sparkles size={18} /> Ask your brain
          </motion.button>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {open && (
          <motion.aside
            initial={{ opacity: 0, y: 24, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.97 }}
            transition={{ type: 'spring', stiffness: 260, damping: 26 }}
            className="fixed bottom-4 right-4 z-50 flex h-[min(640px,calc(100vh-2rem))] w-[min(420px,calc(100vw-2rem))] flex-col rounded-2xl border border-white/10 bg-[rgba(22,27,46,0.92)] shadow-2xl backdrop-blur-xl"
            role="dialog"
            aria-label="Assistant"
          >
            <header className="flex items-center gap-2 border-b border-white/10 px-4 py-3">
              <span className="rounded-lg bg-gradient-to-br from-violet-500 to-fuchsia-600 p-1.5"><Bot size={16} /></span>
              <div className="mr-auto">
                <p className="text-sm font-semibold">Assistant</p>
                <p className="text-[11px] text-white/50">Can change anything in your dashboard</p>
              </div>
              <button className="rounded-lg p-1.5 text-white/60 hover:bg-white/10 hover:text-white" onClick={clear} aria-label="Clear chat"><Trash2 size={15} /></button>
              <button className="rounded-lg p-1.5 text-white/60 hover:bg-white/10 hover:text-white" onClick={() => setOpen(false)} aria-label="Close"><X size={16} /></button>
            </header>

            <div className="flex-1 space-y-3 overflow-y-auto px-4 py-3">
              {!turns.length && !busy && (
                <div className="text-sm text-white/60">
                  <p>Tell me what to change, add, delete or look up. For example:</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {SUGGESTIONS.map((s) => (
                      <button key={s} onClick={() => send(s)} className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-white/80 hover:bg-white/10">{s}</button>
                    ))}
                  </div>
                </div>
              )}
              {turns.map((t, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-sm ${t.role === 'user'
                    ? 'ml-auto bg-gradient-to-br from-blue-500 to-indigo-600'
                    : 'bg-white/[0.07] border border-white/10'}`}
                >
                  <p className="whitespace-pre-wrap">{t.text}</p>
                  {t.role === 'assistant' && <Changes changes={t.changes} />}
                </motion.div>
              ))}
              {busy && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2 text-sm text-white/60">
                  <Loader2 size={14} className="animate-spin" /> Working on it...
                </motion.div>
              )}
              {error && <p className="text-sm text-[var(--critical)]">{error}</p>}
              <div ref={endRef} />
            </div>

            <form className="flex gap-2 border-t border-white/10 p-3" onSubmit={(e) => { e.preventDefault(); send(); }}>
              <input
                className="field text-sm"
                placeholder="Change, add, delete or ask..."
                value={text}
                onChange={(e) => setText(e.target.value)}
                autoFocus
                aria-label="Message the assistant"
              />
              <motion.button whileTap={{ scale: 0.92 }} className="btn px-3" disabled={busy || !text.trim()} aria-label="Send">
                <Send size={16} />
              </motion.button>
            </form>
          </motion.aside>
        )}
      </AnimatePresence>
    </>
  );
}
