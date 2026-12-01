import { AnimatePresence, motion } from 'framer-motion';
import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';

interface Tip {
  x: number;
  y: number;
  value: string;
  label: string;
}

const Ctx = createContext<{ show: (t: Tip) => void; hide: () => void }>({ show: () => {}, hide: () => {} });

/** One floating tooltip for all charts. Text is rendered by React, so labels are always escaped. */
export function TooltipProvider({ children }: { children: ReactNode }) {
  const [tip, setTip] = useState<Tip | null>(null);
  const show = useCallback((t: Tip) => setTip(t), []);
  const hide = useCallback(() => setTip(null), []);
  return (
    <Ctx.Provider value={{ show, hide }}>
      {children}
      <AnimatePresence>
        {tip && (
          <motion.div
            role="tooltip"
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.12 }}
            className="fixed z-50 pointer-events-none rounded-lg border border-white/10 bg-[var(--surface)] px-3 py-2 text-xs shadow-xl"
            style={{ left: Math.min(tip.x + 12, window.innerWidth - 220), top: Math.max(tip.y - 56, 8) }}
          >
            <b className="block text-sm text-white">{tip.value}</b>
            <span className="text-white/70">{tip.label}</span>
          </motion.div>
        )}
      </AnimatePresence>
    </Ctx.Provider>
  );
}

/** Returns tip(value, label): props to spread on any element so it shows a tooltip on hover and keyboard focus. */
export function useTip() {
  const { show, hide } = useContext(Ctx);
  return (value: string, label: string) => ({
    tabIndex: 0,
    'aria-label': `${label}: ${value}`,
    onPointerMove: (e: React.PointerEvent) => show({ x: e.clientX, y: e.clientY, value, label }),
    onPointerLeave: hide,
    onFocus: (e: React.FocusEvent) => {
      const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
      show({ x: r.left + r.width / 2, y: r.top, value, label });
    },
    onBlur: hide,
  });
}
