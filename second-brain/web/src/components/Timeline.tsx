import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown } from 'lucide-react';
import { useState } from 'react';
import { money } from '../api';
import type { PlanItem } from '../types';

const kindColor: Record<string, string> = {
  school: 'var(--s-school)',
  work: 'var(--s-work)',
  workout: 'var(--s-workout)',
  commitment: 'var(--s-other)',
  other: 'var(--s-other)',
  commute: 'var(--s-commute)',
};

function Row({ item, index }: { item: PlanItem; index: number }) {
  const [open, setOpen] = useState(false);
  return (
    <motion.li
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.03 }}
      className="flex gap-3 py-2.5 border-t border-white/10 first:border-t-0"
    >
      <span className="w-1 rounded-full shrink-0" style={{ background: kindColor[item.kind] ?? 'rgba(255,255,255,0.15)' }} />
      <span className="w-[104px] shrink-0 text-sm text-white/60 tabular-nums">{item.start}-{item.end}</span>
      <div className="min-w-0">
        <div>{item.label}</div>
        {item.meal && (
          <div className="mt-0.5">
            <button onClick={() => setOpen(!open)} className="flex flex-wrap items-center gap-x-1.5 text-left" aria-expanded={open}>
              <b>{item.meal.name}</b>
              <span className="text-sm text-white/60">{item.meal.minutes} min · ~{money(item.meal.est_cost)}</span>
              <motion.span animate={{ rotate: open ? 180 : 0 }}><ChevronDown size={16} className="text-sky-300" /></motion.span>
            </button>
            <AnimatePresence initial={false}>
              {open && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  className="overflow-hidden text-sm"
                >
                  <p className="mt-1 text-white/80">Ingredients: {item.meal.ingredients.join(', ')}</p>
                  <ol className="list-decimal pl-5 mt-1 text-white/80">
                    {item.meal.steps.map((s, i) => <li key={i}>{s}</li>)}
                  </ol>
                  <p className="mt-1 text-white/60">{item.meal.why}</p>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}
        {item.reason && <p className="text-sm text-white/60">{item.reason}</p>}
      </div>
    </motion.li>
  );
}

export default function Timeline({ items }: { items: PlanItem[] }) {
  return (
    <ul className="list-none p-0 m-0">
      {items.map((item, i) => <Row key={`${item.start}-${item.label}`} item={item} index={i} />)}
    </ul>
  );
}
