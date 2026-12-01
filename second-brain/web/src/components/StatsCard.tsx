import { motion } from 'framer-motion';
import { AlertTriangle, ArrowDownRight, ArrowUpRight, Check, type LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';

export type Tone = 'up' | 'down' | 'warn' | 'flat' | 'ok';

const toneClass: Record<Tone, string> = {
  up: 'text-emerald-400',
  ok: 'text-emerald-400',
  down: 'text-[var(--critical)]',
  warn: 'text-amber-400',
  flat: 'text-white/60',
};
const toneIcon: Record<Tone, LucideIcon> = {
  up: ArrowUpRight,
  ok: Check,
  down: ArrowDownRight,
  warn: AlertTriangle,
  flat: ArrowUpRight,
};

interface Props {
  title: string;
  value: ReactNode;
  change: string;
  tone?: Tone;
  icon: LucideIcon;
  gradient: string; // tailwind gradient stops, e.g. "from-emerald-500 to-teal-600"
  children?: ReactNode; // e.g. a meter under the numbers
}

/** Headline number card: title, value, a status line with an icon, and a gradient icon badge. */
export default function StatsCard({ title, value, change, tone = 'up', icon: Icon, gradient, children }: Props) {
  const ToneIcon = toneIcon[tone];
  return (
    <motion.div
      whileHover={{ y: -5 }}
      transition={{ type: 'spring', stiffness: 300, damping: 20 }}
      className="glass-card p-6 rounded-2xl"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm text-white/60">{title}</p>
          <h2 className="text-2xl font-bold text-white">{value}</h2>
          <p className={`flex items-center gap-1 text-sm ${toneClass[tone]}`}>
            <ToneIcon size={16} aria-hidden /> {change}
          </p>
        </div>
        <div className={`shrink-0 p-3 rounded-xl bg-gradient-to-br ${gradient} shadow-lg`}>
          <Icon size={24} className="text-white" aria-hidden />
        </div>
      </div>
      {children}
    </motion.div>
  );
}

export function Meter({ pct, level = 'ok', label }: { pct: number; level?: 'ok' | 'warning' | 'critical'; label: string }) {
  const fill = level === 'critical' ? 'bg-[var(--critical)]' : level === 'warning' ? 'bg-amber-400' : 'bg-[var(--accent)]';
  return (
    <div
      className="mt-4 h-1.5 rounded-full bg-[rgba(51,140,237,0.22)] overflow-hidden"
      role="meter"
      aria-label={label}
      aria-valuenow={pct}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <motion.div
        className={`h-full rounded-full ${fill}`}
        initial={{ width: 0 }}
        animate={{ width: `${pct}%` }}
        transition={{ duration: 0.8, ease: 'easeOut' }}
      />
    </div>
  );
}
