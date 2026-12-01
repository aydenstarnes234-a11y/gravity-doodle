// In-page confirm dialog (the browser's confirm() is blocked inside Claude pages).
import { AnimatePresence, motion } from 'framer-motion';
import { useEffect, useRef, useState } from 'react';

type Pending = { message: string; resolve: (ok: boolean) => void };
let show: ((p: Pending) => void) | null = null;

/** Ask the person to confirm; resolves true/false. Falls back to window.confirm if no host is mounted. */
export function askConfirm(message: string): Promise<boolean> {
  if (!show) return Promise.resolve(typeof window.confirm === 'function' ? window.confirm(message) : false);
  return new Promise((resolve) => show!({ message, resolve }));
}

export function ConfirmHost() {
  const [queue, setQueue] = useState<Pending[]>([]);
  const okRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    show = (p) => setQueue((q) => [...q, p]);
    return () => { show = null; };
  }, []);
  const current = queue[0];
  useEffect(() => { if (current) okRef.current?.focus(); }, [current]);
  const answer = (ok: boolean) => {
    current?.resolve(ok);
    setQueue((q) => q.slice(1));
  };
  return (
    <AnimatePresence>
      {current && (
        <motion.div className="fixed inset-0 z-[60] grid place-items-center bg-black/50 p-4" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          onKeyDown={(e) => { if (e.key === 'Escape') answer(false); }}>
          <motion.div role="alertdialog" aria-modal="true" aria-label="Confirm"
            initial={{ scale: 0.95, y: 8 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.95, y: 8 }}
            className="w-full max-w-sm rounded-2xl border border-white/10 bg-[var(--surface)] p-5 shadow-2xl">
            <p className="text-[15px]">{current.message}</p>
            <div className="mt-5 flex justify-end gap-2">
              <button className="btn-ghost" onClick={() => answer(false)}>Cancel</button>
              <button ref={okRef} className="btn" onClick={() => answer(true)}>Yes, go ahead</button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
