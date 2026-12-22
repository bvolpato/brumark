import { BrowserRouter, Routes, Route, NavLink, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BarChart3, GitCompare, History, Zap, Target, Sun, Moon } from 'lucide-react';
import { Suspense, lazy, useState, useEffect } from 'react';
import RankingPage from './pages/RankingPage';
import { SuiteProvider } from './components/SuiteProvider';
import { SuiteSelector } from './components/SuiteSelector';
import { useSuite } from './useSuite';
import { suitePath } from './suiteSelection';

const RunsPage = lazy(() => import('./pages/RunsPage'));
const RunDetailPage = lazy(() => import('./pages/RunDetailPage'));
const ComparePage = lazy(() => import('./pages/ComparePage'));
const ResultDetailPage = lazy(() => import('./pages/ResultDetailPage'));
const ProblemsPage = lazy(() => import('./pages/ProblemsPage'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10000,
      refetchInterval: 15000,
      refetchIntervalInBackground: false,
      refetchOnWindowFocus: true,
    },
  },
});

function useTheme() {
  const [isDark, setIsDark] = useState(() => {
    const stored = localStorage.getItem('brumark-theme');
    if (stored) return stored === 'dark';
    return !window.matchMedia('(prefers-color-scheme: light)').matches;
  });

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.remove('light');
    } else {
      root.classList.add('light');
    }
    localStorage.setItem('brumark-theme', isDark ? 'dark' : 'light');
  }, [isDark]);

  return { isDark, toggle: () => setIsDark(prev => !prev) };
}

function AnimatedNavLink({ to, end, children }: { to: string; end?: boolean; children: React.ReactNode }) {
  const location = useLocation();
  const { suite } = useSuite();
  const isActive = end ? location.pathname === to : location.pathname.startsWith(to);

  return (
    <NavLink
      to={suitePath(to, suite)}
      end={end}
      className={`relative flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors duration-150 sm:px-3.5 ${
        isActive
          ? 'bg-brand-500/15 text-brand-400 shadow-sm shadow-brand-500/10'
          : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800/30'
      }`}
    >
      <span className="relative z-10 flex items-center gap-2">{children}</span>
    </NavLink>
  );
}

function Navigation({ isDark, onToggle }: { isDark: boolean; onToggle: () => void }) {
  const { suite } = useSuite();
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 border-b border-surface-700/40" style={{
      background: isDark
        ? 'rgba(2, 6, 23, 0.92)'
        : 'rgba(255, 255, 255, 0.92)',
      backdropFilter: 'blur(8px)',
      WebkitBackdropFilter: 'blur(8px)',
    }}>
      <div className="mx-auto max-w-[1800px] px-3 sm:px-4">
        <div className="flex h-16 items-center gap-2 sm:gap-6">
          <NavLink to={suitePath('/', suite)} className="group flex shrink-0 items-center gap-2">
            <Zap className="h-5 w-5 text-brand-400 transition-transform duration-200 group-hover:scale-110 sm:h-6 sm:w-6" />
            <span className="font-display text-lg font-bold tracking-tight sm:text-xl">
              <span className="text-gradient-brand">BruMark</span>
            </span>
          </NavLink>

          <div className="flex min-w-0 flex-1 items-center justify-center gap-0.5 overflow-x-auto sm:justify-start sm:gap-1">
            <AnimatedNavLink to="/" end>
              <BarChart3 className="w-4 h-4" />
              <span className="hidden md:inline">Ranking</span>
            </AnimatedNavLink>
            <AnimatedNavLink to="/runs">
              <History className="w-4 h-4" />
              <span className="hidden md:inline">Runs</span>
            </AnimatedNavLink>
            <AnimatedNavLink to="/problems">
              <Target className="w-4 h-4" />
              <span className="hidden md:inline">Problems</span>
            </AnimatedNavLink>
            <AnimatedNavLink to="/compare">
              <GitCompare className="w-4 h-4" />
              <span className="hidden md:inline">Compare</span>
            </AnimatedNavLink>
          </div>

          <button
            onClick={onToggle}
            className="group relative shrink-0 rounded-lg p-2.5 text-surface-400 transition-all duration-200 hover:bg-surface-800/50 hover:text-surface-200"
            aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            <div className="absolute inset-0 rounded-lg bg-amber-400/0 transition-colors duration-200 group-hover:bg-amber-400/10" />
            {isDark ? <Sun className="w-5 h-5 relative z-10" /> : <Moon className="w-5 h-5 relative z-10" />}
          </button>
        </div>
      </div>
    </nav>
  );
}

function SuiteDashboard({ isDark, toggle }: { isDark: boolean; toggle: () => void }) {
  const { suite } = useSuite();
  return (
    <div className="min-h-screen bg-mesh">
      <Navigation isDark={isDark} onToggle={toggle} />
      <main className="px-3 pb-12 pt-20 sm:px-4 sm:pb-16">
        <div className="max-w-[1800px] mx-auto space-y-5">
          <SuiteSelector />
          <Suspense fallback={
            <div className="flex flex-col items-center justify-center h-64 gap-4">
              <div className="w-10 h-10 rounded-full border-2 border-brand-500/30 border-t-brand-400 animate-spin" />
              <div className="text-surface-400 text-sm">Loading view...</div>
            </div>
          }>
            <Routes key={suite}>
              <Route path="/" element={<RankingPage />} />
              <Route path="/runs" element={<RunsPage />} />
              <Route path="/runs/:runId" element={<RunDetailPage />} />
              <Route path="/runs/:runId/results/:resultId" element={<ResultDetailPage />} />
              <Route path="/problems" element={<ProblemsPage />} />
              <Route path="/compare" element={<ComparePage />} />
            </Routes>
          </Suspense>
        </div>
      </main>
    </div>
  );
}

function App() {
  const { isDark, toggle } = useTheme();

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <SuiteProvider><SuiteDashboard isDark={isDark} toggle={toggle} /></SuiteProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
