import { AnimatePresence, motion } from 'framer-motion';
import { Loader2, Send } from 'lucide-react';
import { useState } from 'react';
import { api } from '../api';
import type { Message, TellResult } from '../types';

interface Props {
  provider: string;
  last: Message | null;
  onDone: () => void;
}

/** The free-form input: type anything, see what was understood. */
export default function TellBox({ provider, last, onDone }: Props) {
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<(TellResult & { text: string }) | null>(null);

  async function submit() {
    const t = text.trim();
    if (!t || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await api.tell(t);
      setResult({ ...r, text: t });
      setText('');
      onDone();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const shown = result ?? (last ? { ...(last.result as TellResult), text: last.text, reply: last.reply ?? '', follow_up: last.follow_up } : null);

  return (
    <div className="glass-card rounded-2xl p-5">
      <form className="flex gap-3 items-stretch" onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <textarea
          className="field min-h-[72px] resize-y flex-1"
          placeholder='Tell me anything: "I got a Monday shift", "spent $12 on lunch", "skipped the gym"...'
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) submit(); }}
          aria-label="Tell the app something"
        />
        <div className="flex flex-col justify-between items-end gap-2">
          <motion.button whileTap={{ scale: 0.95 }} className="btn flex items-center gap-2" disabled={busy || !text.trim()}>
            {busy ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />} Tell it
          </motion.button>
          <span className="text-xs text-white/50">AI: {provider}</span>
        </div>
      </form>
      {error && <p className="mt-2 text-sm text-[var(--critical)]">{error}</p>}
      <AnimatePresence mode="wait">
        {shown && (
          <motion.div
            key={shown.text}
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="mt-3 border-l-2 border-[var(--accent)] pl-3 text-sm"
          >
            <span className="text-white/50">You: "{shown.text.slice(0, 120)}{shown.text.length > 120 ? '...' : ''}"</span> - {shown.reply}
            {shown.follow_up && <p className="text-amber-400"><b>Quick question:</b> {shown.follow_up}</p>}
            {shown.added?.map((a) => <p key={`a${a.id}`} className="text-emerald-400">+ {a.category}: {a.summary}</p>)}
            {shown.removed?.map((a) => <p key={`r${a.id}`} className="text-white/50">- {a.category}: {a.summary}</p>)}
            {shown.rejected?.map((a, i) => <p key={`x${i}`} className="text-[var(--critical)]">x {a.category}: {a.error}</p>)}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
