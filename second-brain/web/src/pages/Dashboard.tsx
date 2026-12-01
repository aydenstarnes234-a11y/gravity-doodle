import { motion } from 'framer-motion';
import { Activity, AlertTriangle, ChevronLeft, ChevronRight, DollarSign, RefreshCw, ShoppingBag, Wallet } from 'lucide-react';
import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { api, money } from '../api';
import SpendChart from '../components/SpendChart';
import StatsCard, { Meter } from '../components/StatsCard';
import TellBox from '../components/TellBox';
import Timeline from '../components/Timeline';
import WeekChart from '../components/WeekChart';
import type { Dashboard as Data } from '../types';

function Card({ title, children, className = '', delay = 0 }: { title?: ReactNode; children: ReactNode; className?: string; delay?: number }) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.35 }}
      className={`glass-card rounded-2xl p-5 ${className}`}
    >
      {title && <h2 className="text-base font-semibold mb-3">{title}</h2>}
      {children}
    </motion.section>
  );
}

const fmtDay = (iso: string) =>
  new Date(`${iso}T12:00:00`).toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' });

export default function Dashboard() {
  const [date, setDate] = useState<string | undefined>();
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      setData(await api.dashboard(date));
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [date]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    window.addEventListener('sb:data-changed', load);
    return () => window.removeEventListener('sb:data-changed', load);
  }, [load]);

  async function regenerate() {
    if (!data) return;
    setBusy(true);
    try { setData(await api.regenerate(data.date)); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  }

  if (error && !data) return <p className="text-[var(--critical)]">{error}</p>;
  if (!data) return <p className="text-white/60">Loading your day...</p>;
  const { brief, kpi: k } = data;

  return (
    <div className="grid grid-cols-12 gap-4">
      <div className="col-span-12"><TellBox provider={data.provider} last={data.last} onDone={load} /></div>

      <div className="col-span-12 flex items-center justify-between gap-3">
        <button className="btn-ghost" onClick={() => setDate(data.prev)} aria-label="Previous day"><ChevronLeft size={18} /></button>
        <div className="text-center">
          <motion.h1 key={data.date} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="text-xl font-semibold">
            {fmtDay(data.date)}
            {data.date !== data.today && (
              <button className="ml-2 text-sm text-sky-300 underline" onClick={() => setDate(undefined)}>back to today</button>
            )}
          </motion.h1>
          {brief.headline && <p className="text-white/60">{brief.headline}</p>}
        </div>
        <button className="btn-ghost" onClick={() => setDate(data.next)} aria-label="Next day"><ChevronRight size={18} /></button>
      </div>

      {(brief.ai_error || brief.ai_status || brief.missing.length > 0) && (
        <div className="col-span-12 space-y-2 text-sm">
          {brief.ai_error && (
            <p className="rounded-xl border border-amber-400/30 bg-amber-400/10 px-4 py-2 text-amber-300">
              AI part unavailable: {brief.ai_error} Showing the rule-based plan.
            </p>
          )}
          {brief.ai_status && (
            <p className="rounded-xl border border-violet-400/30 bg-violet-400/10 px-4 py-2">{brief.ai_status}</p>
          )}
          {brief.missing.length > 0 && (
            <p className="rounded-xl border border-sky-400/30 bg-sky-400/10 px-4 py-2">To plan better, tell me: {brief.missing.join('; ')}.</p>
          )}
        </div>
      )}

      {/* Stats cards */}
      <div className="col-span-12 sm:col-span-6 xl:col-span-3">
        <StatsCard
          title="Spent this week"
          value={<>{money(k.spent)} <span className="text-sm font-normal text-white/60">/ {money(k.allowance)}</span></>}
          change={k.spend_level === 'critical' ? 'Over budget' : k.spend_level === 'warning' ? 'Ahead of pace' : `${money(brief.money.week_remaining)} left`}
          tone={k.spend_level === 'critical' ? 'down' : k.spend_level === 'warning' ? 'warn' : 'ok'}
          icon={ShoppingBag}
          gradient="from-amber-500 to-orange-600"
        >
          <Meter pct={k.spent_pct} level={k.spend_level === 'ok' ? 'ok' : k.spend_level} label="Weekly spending used" />
        </StatsCard>
      </div>
      <div className="col-span-12 sm:col-span-6 xl:col-span-3">
        <StatsCard
          title="Workouts this week"
          value={<>{k.workouts_done} <span className="text-sm font-normal text-white/60">/ {k.workouts_target}</span></>}
          change={`${Math.round(k.workouts_pct)}% · ${k.workouts_left} planned`}
          tone={k.workouts_done ? 'up' : 'flat'}
          icon={Activity}
          gradient="from-blue-500 to-indigo-600"
        >
          <Meter pct={k.workouts_pct} label="Workouts done" />
        </StatsCard>
      </div>
      <div className="col-span-12 sm:col-span-6 xl:col-span-3">
        <StatsCard
          title="Free cash / month"
          value={money(k.free_month)}
          change={k.free_month < 0 ? "Plan doesn't balance" : 'after bills & savings'}
          tone={k.free_month < 0 ? 'down' : 'up'}
          icon={DollarSign}
          gradient="from-emerald-500 to-teal-600"
        />
      </div>
      <div className="col-span-12 sm:col-span-6 xl:col-span-3">
        <StatsCard
          title="Saving / month"
          value={money(k.savings_month)}
          change={k.savings_month > 0 ? `${k.savings_rate}% of income` : 'Set a savings goal'}
          tone={k.savings_month > 0 ? 'up' : 'warn'}
          icon={Wallet}
          gradient="from-violet-500 to-fuchsia-600"
        />
      </div>

      <Card title="This week" className="col-span-12 lg:col-span-8" delay={0.1}>
        <WeekChart week={data.week} />
      </Card>

      <Card title="Today's priorities" className="col-span-12 lg:col-span-4" delay={0.15}>
        <ol className="list-decimal pl-5 space-y-1">
          {brief.priorities.map((p, i) => (
            <motion.li key={p} initial={{ opacity: 0, x: 8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.2 + i * 0.08 }}>{p}</motion.li>
          ))}
        </ol>
        <p className="eyebrow mt-4">Money move</p>
        <p className="mt-1">{brief.money_move}</p>
        {[...brief.today_conflicts, ...brief.money.flags].map((f) => (
          <p key={f} className="mt-2 flex items-start gap-1.5 text-sm text-amber-400"><AlertTriangle size={15} className="mt-0.5 shrink-0" />{f}</p>
        ))}
        <button className="btn-ghost mt-4 flex items-center gap-2 text-sm" onClick={regenerate} disabled={busy}>
          <RefreshCw size={14} className={busy ? 'animate-spin' : ''} /> Regenerate brief
        </button>
      </Card>

      <Card
        title={<>Today's plan <span className="text-sm font-normal text-white/60">wake {brief.plan.wake} · bed {brief.plan.bed}</span></>}
        className="col-span-12 lg:col-span-7"
        delay={0.2}
      >
        <Timeline items={brief.plan.items} />
        {brief.meal_warnings.length > 0 && <p className="text-sm text-amber-400">{brief.meal_warnings.join(' ')}</p>}
        {!brief.ai && <p className="mt-2 text-sm text-white/60">Meal suggestions with recipes appear here once the AI is connected.</p>}
        <p className="eyebrow mt-4">Open time</p>
        <div className="mt-1 flex flex-wrap gap-2">
          {brief.plan.open_gaps.length
            ? brief.plan.open_gaps.map(([a, b]) => (
                <span key={a} className="rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-xs text-white/70">{a}-{b}</span>
              ))
            : <span className="text-sm text-white/60">None - packed day.</span>}
        </div>
      </Card>

      <Card title="Spending this week" className="col-span-12 lg:col-span-5" delay={0.25}>
        <SpendChart spend={data.spend} />
        <p className="eyebrow mt-4">Recent</p>
        <ul className="mt-1 text-sm list-disc pl-5">
          {brief.progress.today.map((l, i) => (
            <li key={`t${i}`}>Today - {l.type.replace('_', ' ')}: {l.description}{l.amount != null ? ` (${money(l.amount)})` : ''}</li>
          ))}
          {brief.progress.yesterday.map((l, i) => (
            <li key={`y${i}`}>Yesterday - {l.type.replace('_', ' ')}: {l.description}{l.amount != null ? ` (${money(l.amount)})` : ''}</li>
          ))}
          {!brief.progress.today.length && !brief.progress.yesterday.length && (
            <li className="text-white/60">Nothing logged yet today. Just tell me what you did.</li>
          )}
        </ul>
        {brief.conflicts.length > 0 && (
          <>
            <p className="eyebrow mt-4">Schedule conflicts</p>
            {brief.conflicts.map((c) => <p key={c} className="text-sm text-[var(--critical)]">{c}</p>)}
          </>
        )}
      </Card>
    </div>
  );
}
