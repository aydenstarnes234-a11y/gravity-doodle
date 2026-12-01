import { AnimatePresence, motion } from 'framer-motion';
import { Brain, History as HistoryIcon, LayoutDashboard, Lock, UserRound } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { api } from './api';
import Assistant from './components/Assistant';
import { ConfirmHost } from './confirm';
import { TooltipProvider } from './components/Tooltip';
import Dashboard from './pages/Dashboard';
import History from './pages/History';
import Login from './pages/Login';
import Profile from './pages/Profile';

type Page = 'dashboard' | 'profile' | 'history';
const pages: { id: Page; label: string; icon: typeof Brain }[] = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'profile', label: 'What I know', icon: UserRound },
  { id: 'history', label: 'History', icon: HistoryIcon },
];

export default function App() {
  const [auth, setAuth] = useState<'loading' | 'setup' | 'login' | 'in'>('loading');
  const [page, setPage] = useState<Page>('dashboard');

  const check = useCallback(async () => {
    try {
      const s = await api.session();
      setAuth(s.authenticated ? 'in' : s.has_password ? 'login' : 'setup');
    } catch {
      setAuth('login');
    }
  }, []);

  useEffect(() => {
    check();
    const onUnauthorized = () => check();
    window.addEventListener('sb:unauthorized', onUnauthorized);
    return () => window.removeEventListener('sb:unauthorized', onUnauthorized);
  }, [check]);

  async function lock() {
    await api.logout();
    setAuth('login');
  }

  if (auth === 'loading') return null;
  if (auth !== 'in') return <Login mode={auth} onDone={() => setAuth('in')} />;

  return (
    <TooltipProvider>
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[rgba(11,16,32,0.7)] backdrop-blur-xl">
        <nav className="mx-auto max-w-[1240px] flex flex-wrap items-center gap-1 px-4 py-3">
          <div className="flex items-center gap-2 mr-auto font-semibold">
            <span className="p-1.5 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600"><Brain size={18} /></span>
            Second Brain
          </div>
          {pages.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => setPage(id)}
              className={`relative flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-sm ${page === id ? 'text-white' : 'text-white/60 hover:text-white'}`}
              aria-current={page === id ? 'page' : undefined}>
              {page === id && (
                <motion.span layoutId="nav-pill" className="absolute inset-0 rounded-xl bg-white/10 border border-white/10"
                  transition={{ type: 'spring', stiffness: 400, damping: 30 }} />
              )}
              <Icon size={15} className="relative" /> <span className="relative">{label}</span>
            </button>
          ))}
          {api.mode === 'server' && (
            <button className="btn-ghost ml-2 flex items-center gap-1.5 text-sm" onClick={lock}><Lock size={14} /> Lock</button>
          )}
        </nav>
      </header>
      <main className="mx-auto max-w-[1240px] p-4 sm:p-5">
        <AnimatePresence mode="wait">
          <motion.div key={page} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}>
            {page === 'dashboard' && <Dashboard />}
            {page === 'profile' && <Profile />}
            {page === 'history' && <History />}
          </motion.div>
        </AnimatePresence>
      </main>
      <Assistant />
      <ConfirmHost />
    </TooltipProvider>
  );
}
