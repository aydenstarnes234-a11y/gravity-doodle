import { motion, useReducedMotion } from 'framer-motion';
import { Check, X } from 'lucide-react';
import { useState } from 'react';
import type { Series, Week } from '../types';
import { useTip } from './Tooltip';

export const seriesColor: Record<Series, string> = {
  school: 'var(--s-school)',
  work: 'var(--s-work)',
  workout: 'var(--s-workout)',
  other: 'var(--s-other)',
  commute: 'var(--s-commute)',
};
// label ink chosen by fill luminance (white on blue, near-black on the lighter fills)
const seriesInk: Record<Series, string> = {
  school: '#fff', work: '#191919', workout: '#191919', other: '#191919', commute: '#fff',
};

/** Week at a glance: one row per day, 6am-midnight, blocks colored by type. */
export default function WeekChart({ week }: { week: Week }) {
  const tip = useTip();
  const reduce = useReducedMotion();
  const [table, setTable] = useState(false);
  return (
    <div>
      <div className="flex flex-wrap gap-4 text-sm text-white/60 mb-3">
        {week.legend.map((l) => (
          <span key={l.series} className="flex items-center gap-1.5">
            <i className="inline-block w-3 h-3 rounded-[3px]" style={{ background: seriesColor[l.series] }} />
            {l.label}
          </span>
        ))}
        <span className="flex items-center gap-1">
          <Check size={14} className="text-emerald-400" /> done <X size={14} className="text-[var(--critical)] ml-2" /> skipped
        </span>
      </div>

      <div className="grid grid-cols-[56px_1fr] gap-y-1.5 items-center">
        {week.rows.map((r, ri) => (
          <div key={r.date} className="contents">
            <div className={`text-sm flex items-center gap-1 ${r.is_today ? 'text-white font-semibold' : 'text-white/60'}`}>
              {r.day}
              {r.workout_status === 'done' && <Check size={13} className="text-emerald-400" aria-label="workout done" />}
              {r.workout_status === 'skipped' && <X size={13} className="text-[var(--critical)]" aria-label="workout skipped" />}
            </div>
            <div
              className={`relative h-7 rounded-md bg-white/[0.04] ${r.is_today ? 'outline outline-[1.5px] outline-[var(--accent)] outline-offset-1' : ''}`}
            >
              {week.ticks.map((t) => (
                <span key={t.left} className="absolute inset-y-0 w-px bg-white/[0.07]" style={{ left: `${t.left}%` }} />
              ))}
              {r.segments.map((s, si) => (
                <motion.span
                  key={si}
                  {...tip(s.time, `${r.day} · ${s.label}`)}
                  initial={reduce ? false : { scaleX: 0, opacity: 0 }}
                  animate={{ scaleX: 1, opacity: 1 }}
                  transition={{ delay: ri * 0.04 + si * 0.03, duration: 0.4, ease: 'easeOut' }}
                  whileHover={{ y: -2 }}
                  className="absolute top-[3px] bottom-[3px] origin-left rounded-[4px] px-1.5 text-[11px] leading-[22px] whitespace-nowrap overflow-hidden text-ellipsis outline-none focus-visible:ring-2 focus-visible:ring-white cursor-default"
                  style={{
                    left: `calc(${s.left}% + 1px)`,
                    width: `calc(${s.width}% - 2px)`,
                    background: seriesColor[s.series],
                    color: seriesInk[s.series],
                  }}
                >
                  {s.width > 7 ? s.label : ''}
                </motion.span>
              ))}
            </div>
          </div>
        ))}
        <div />
        <div className="relative h-5 text-[11px] text-white/60 tabular-nums">
          {week.ticks.map((t) => (
            <span key={t.left} className="absolute -translate-x-1/2 whitespace-nowrap" style={{ left: `${t.left}%` }}>
              {t.label}
            </span>
          ))}
        </div>
      </div>
      <p className="mt-2 text-sm text-white/60">{week.note}</p>
      <button className="mt-1 text-sm text-sky-300" onClick={() => setTable(!table)}>
        {table ? 'Hide table' : 'View as table'}
      </button>
      {table && (
        <table className="mt-2 w-full text-sm">
          <thead>
            <tr className="text-left text-white/60"><th className="py-1">Day</th><th>Block</th><th>Time</th></tr>
          </thead>
          <tbody>
            {week.rows.flatMap((r) =>
              r.segments.map((s, i) => (
                <tr key={`${r.date}-${i}`} className="border-t border-white/10">
                  <td className="py-1">{r.day}</td><td>{s.label}</td><td>{s.time}</td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      )}
    </div>
  );
}
