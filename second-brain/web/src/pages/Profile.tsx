import { AnimatePresence, motion } from 'framer-motion';
import { Copy, Pencil, Trash2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../api';
import { askConfirm } from '../confirm';
import type { Fact, FactValue } from '../types';

const toText = (v: FactValue) => (Array.isArray(v) ? v.join(', ') : v == null ? '' : String(v));
const fromText = (orig: FactValue, raw: string): FactValue =>
  Array.isArray(orig) ? raw.split(',').map((s) => s.trim()).filter(Boolean) : raw.trim() === '' ? null : raw.trim();

function FactRow({ fact, onChange }: { fact: Fact; onChange: () => void }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  function start() {
    setForm(Object.fromEntries(Object.entries(fact.data).map(([k, v]) => [k, toText(v)])));
    setError(null);
    setEditing(true);
  }
  async function save() {
    const data = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, fromText(fact.data[k], v)]));
    try {
      await api.editFact(fact.id, data);
      setEditing(false);
      onChange();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  async function remove() {
    if (!(await askConfirm(`Delete "${fact.summary}"?`))) return;
    await api.deleteFact(fact.id);
    onChange();
  }

  return (
    <motion.li layout initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0, height: 0 }} className="border-t border-white/10 py-2.5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          {fact.summary}
          <span className="ml-2 rounded-full border border-white/10 bg-white/5 px-2 text-[11px] text-white/60">{fact.origin}</span>
          {fact.source_message_id && (
            <span className="ml-1 rounded-full border border-white/10 bg-white/5 px-2 text-[11px] text-white/60">from message #{fact.source_message_id}</span>
          )}
        </div>
        <div className="flex gap-2 shrink-0">
          <button className="btn-ghost text-sm flex items-center gap-1" onClick={editing ? () => setEditing(false) : start}>
            <Pencil size={13} /> {editing ? 'Cancel' : 'Edit'}
          </button>
          <button className="btn-danger text-sm flex items-center gap-1" onClick={remove}><Trash2 size={13} /> Delete</button>
        </div>
      </div>
      <AnimatePresence>
        {editing && (
          <motion.form
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
            onSubmit={(e) => { e.preventDefault(); save(); }}
          >
            <div className="grid grid-cols-[repeat(auto-fit,minmax(160px,1fr))] gap-2 mt-3">
              {Object.keys(form).map((k) => (
                <label key={k} className="text-xs text-white/60">
                  {k}
                  <input className="field mt-1 text-sm" value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
                </label>
              ))}
              <div className="self-end"><button className="btn text-sm">Save</button></div>
            </div>
            {error && <p className="mt-2 text-sm text-[var(--critical)]">{error}</p>}
          </motion.form>
        )}
      </AnimatePresence>
    </motion.li>
  );
}

function PasswordForm() {
  const [f, setF] = useState({ current: '', password: '', confirm: '' });
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  async function submit() {
    try {
      await api.changePassword(f.current, f.password, f.confirm);
      setMsg({ ok: true, text: 'Password changed. Other signed-in browsers were signed out.' });
      setF({ current: '', password: '', confirm: '' });
    } catch (e) {
      setMsg({ ok: false, text: (e as Error).message });
    }
  }
  return (
    <form className="grid sm:grid-cols-4 gap-2 items-end mt-3" onSubmit={(e) => { e.preventDefault(); submit(); }}>
      {(['current', 'password', 'confirm'] as const).map((k) => (
        <label key={k} className="text-xs text-white/60">
          {k === 'current' ? 'Current password' : k === 'password' ? 'New password' : 'Confirm new password'}
          <input type="password" className="field mt-1" value={f[k]} required
            autoComplete={k === 'current' ? 'current-password' : 'new-password'}
            onChange={(e) => setF({ ...f, [k]: e.target.value })} />
        </label>
      ))}
      <button className="btn">Change</button>
      {msg && <p className={`sm:col-span-4 text-sm ${msg.ok ? 'text-emerald-400' : 'text-[var(--critical)]'}`}>{msg.text}</p>}
    </form>
  );
}

export default function Profile() {
  const [data, setData] = useState<{ categories: Record<string, string>; facts: Fact[] } | null>(null);
  const [showPw, setShowPw] = useState(false);
  const [copied, setCopied] = useState<string | null>(null);
  async function copyData() {
    try {
      await navigator.clipboard.writeText(JSON.stringify(await api.exportData(), null, 1));
      setCopied('Copied all your data as JSON.');
    } catch {
      setCopied("Couldn't copy - your browser blocked the clipboard.");
    }
  }
  const load = () => api.facts().then(setData);
  useEffect(() => {
    load();
    window.addEventListener('sb:data-changed', load);
    return () => window.removeEventListener('sb:data-changed', load);
  }, []);

  async function wipe(reseed: boolean) {
    const q = reseed ? 'Replace everything with the seed profile?' : 'Delete ALL facts and messages?';
    if (!(await askConfirm(q))) return;
    await api.wipe(reseed);
    load();
  }

  if (!data) return <p className="text-white/60">Loading...</p>;
  return (
    <div className="space-y-4">
      <section className="glass-card rounded-2xl p-5">
        <h1 className="text-lg font-semibold">What I know about you</h1>
        <p className="text-sm text-white/60 mt-1">
          Everything stored or inferred{api.mode === 'server' ? ', kept locally in SQLite' : ', saved privately in your Claude account'}. Edit any field or delete it. Tags show where a fact came from:
          ai (inferred from a message), user (edited by you), seed (seed profile).
        </p>
        <div className="flex flex-wrap gap-2 mt-3">
          <button className="btn-ghost flex items-center gap-1 text-sm" onClick={copyData}><Copy size={14} /> Copy all data</button>
          <button className="btn-danger text-sm" onClick={() => wipe(false)}>Delete everything</button>
          <button className="btn-ghost text-sm" onClick={() => wipe(true)}>Reset to seed profile</button>
          {api.mode === 'server' && <button className="btn-ghost text-sm" onClick={() => setShowPw(!showPw)}>Change password</button>}
        </div>
        {copied && <p className="mt-2 text-sm text-white/70">{copied}</p>}
        {showPw && <PasswordForm />}
      </section>
      {Object.entries(data.categories).map(([cat, desc]) => {
        const facts = data.facts.filter((f) => f.category === cat);
        return (
          <section key={cat} className="glass-card rounded-2xl p-5">
            <h2 className="font-semibold capitalize">{cat.replace('_', ' ')} <span className="text-sm font-normal text-white/60 normal-case">{desc}</span></h2>
            <ul className="list-none p-0 m-0 mt-2">
              <AnimatePresence>
                {facts.map((f) => <FactRow key={f.id} fact={f} onChange={load} />)}
              </AnimatePresence>
            </ul>
            {!facts.length && <p className="text-sm text-white/50 mt-1">Nothing yet - just mention it in a message.</p>}
          </section>
        );
      })}
    </div>
  );
}
