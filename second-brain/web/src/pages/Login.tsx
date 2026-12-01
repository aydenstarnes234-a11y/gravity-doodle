import { motion } from 'framer-motion';
import { Lock } from 'lucide-react';
import { useState } from 'react';
import { api } from '../api';

/** First visit: create a password. After that: unlock. */
export default function Login({ mode, onDone }: { mode: 'setup' | 'login'; onDone: () => void }) {
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      if (mode === 'setup') await api.setup(password, confirm);
      else await api.login(password);
      onDone();
    } catch (e) {
      setError((e as Error).message);
      setPassword('');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen grid place-items-center p-4">
      <motion.form
        initial={{ opacity: 0, y: 16, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ type: 'spring', stiffness: 200, damping: 20 }}
        className="glass-card rounded-2xl p-7 w-full max-w-sm"
        onSubmit={(e) => { e.preventDefault(); submit(); }}
      >
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 shadow-lg"><Lock size={20} /></div>
          <h1 className="text-lg font-semibold">Second Brain</h1>
        </div>
        <p className="text-sm text-white/60 mt-3">
          {mode === 'setup'
            ? "Create a password to protect your dashboard. It's stored only as a secure hash on this computer."
            : 'Enter your password to unlock your dashboard.'}
        </p>
        {error && (
          <motion.p key={error} initial={{ x: -6 }} animate={{ x: [6, -4, 2, 0] }} className="mt-3 text-sm text-[var(--critical)]" role="alert">
            {error}
          </motion.p>
        )}
        <label className="block mt-4 text-sm text-white/60">
          {mode === 'setup' ? 'New password (8+ characters)' : 'Password'}
          <input type="password" className="field mt-1" value={password} onChange={(e) => setPassword(e.target.value)}
            autoFocus required autoComplete={mode === 'setup' ? 'new-password' : 'current-password'} />
        </label>
        {mode === 'setup' && (
          <label className="block mt-3 text-sm text-white/60">
            Confirm password
            <input type="password" className="field mt-1" value={confirm} onChange={(e) => setConfirm(e.target.value)} required autoComplete="new-password" />
          </label>
        )}
        <motion.button whileTap={{ scale: 0.97 }} className="btn w-full mt-5" disabled={busy}>
          {mode === 'setup' ? 'Set password' : 'Unlock'}
        </motion.button>
        {mode === 'login' && (
          <p className="mt-4 text-xs text-white/50">Forgot it? Run <code>python -m secondbrain reset-password</code> - your data is kept.</p>
        )}
      </motion.form>
    </div>
  );
}
