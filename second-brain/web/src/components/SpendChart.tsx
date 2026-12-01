import { motion, useReducedMotion } from 'framer-motion';
import { useState } from 'react';
import { money } from '../api';
import type { Spend } from '../types';
import { useTip } from './Tooltip';

/** Daily spending this week as bars against a dashed daily-budget line. One series: no legend needed. */
export default function SpendChart({ spend }: { spend: Spend }) {
  const tip = useTip();
  const reduce = useReducedMotion();
  const [table, setTable] = useState(false);
  return (
    <div>
      <div className="relative mt-5 h-40 grid grid-cols-7 gap-2 items-end border-b border-white/10" role="img"
        aria-label={`Daily spending this week; daily budget ${money(spend.daily_limit)}`}>
        {spend.daily_limit > 0 && (
          <div className="absolute inset-x-0 border-t-[1.5px] border-dashed border-white/40 pointer-events-none"
            style={{ bottom: `${spend.limit_pos}%` }}>
            <span className="absolute right-0 -top-[18px] text-[11px] text-white/60 bg-[var(--surface)] px-1 rounded">
              daily budget {money(spend.daily_limit)}
            </span>
          </div>
        )}
        {spend.days.map((d, i) => (
          <div key={d.date} className="relative h-full flex items-end justify-center outline-none focus-visible:ring-2 focus-visible:ring-white rounded"
            {...tip(d.future ? '-' : money(d.amount), `${d.day} ${d.date}${d.over ? ' - over daily budget' : ''}`)}>
            {d.amount > 0 && (
              <>
                {(d.over || d.is_today) && (
                  <span className="absolute text-[11px] whitespace-nowrap" style={{ bottom: `calc(${d.height}% + 4px)` }}>
                    {money(d.amount)}{d.over ? ' over' : ''}
                  </span>
                )}
                <motion.div
                  className="w-[min(28px,70%)] rounded-t-[4px]"
                  style={{ background: d.over ? 'var(--critical)' : 'var(--accent)' }}
                  initial={reduce ? false : { height: 0 }}
                  animate={{ height: `${d.height}%` }}
                  transition={{ delay: i * 0.05, duration: 0.5, ease: 'easeOut' }}
                />
              </>
            )}
          </div>
        ))}
      </div>
      <div className="grid grid-cols-7 gap-2 mt-1 text-xs text-center text-white/60">
        {spend.days.map((d) => (
          <span key={d.date} className={d.is_today ? 'text-white font-semibold' : ''}>{d.day}</span>
        ))}
      </div>
      <button className="mt-2 text-sm text-sky-300" onClick={() => setTable(!table)}>
        {table ? 'Hide table' : 'View as table'}
      </button>
      {table && (
        <table className="mt-2 w-full text-sm">
          <tbody>
            {spend.days.map((d) => (
              <tr key={d.date} className="border-t border-white/10">
                <td className="py-1">{d.day} {d.date}</td>
                <td className="text-right tabular-nums">{d.future ? '-' : money(d.amount)}{d.over ? ' (over)' : ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
