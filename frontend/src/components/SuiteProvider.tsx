import { useEffect, useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { selectSuite, suitePath, type BenchmarkSuiteId } from '../suiteSelection';
import { SuiteContext } from '../useSuite';

export function SuiteProvider({ children }: { children: ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [stored, setStored] = useState(() => localStorage.getItem('brumark-suite'));
  const { data: suites = [], isPending, error } = useQuery({
    queryKey: ['suites'],
    queryFn: api.getSuites,
    staleTime: Infinity,
    refetchInterval: false,
    refetchOnWindowFocus: false,
  });
  const requested = new URLSearchParams(location.search).get('suite');
  const suite = selectSuite(requested, stored, suites, /^\/runs\/.+/.test(location.pathname));

  useEffect(() => {
    if (!isPending) localStorage.setItem('brumark-suite', suite);
  }, [suite, isPending]);

  const setSuite = (next: BenchmarkSuiteId) => {
    localStorage.setItem('brumark-suite', next);
    setStored(next);
    const path = /^\/runs\/.+/.test(location.pathname)
      ? '/runs'
      : `${location.pathname}${location.search}${location.hash}`;
    navigate(suitePath(path, next));
  };

  if (isPending) return <div className="p-8 text-surface-400">Loading benchmark suites...</div>;
  if (error) return <div className="p-8 text-rose-400">Failed to load benchmark suites. Check API availability.</div>;

  return <SuiteContext.Provider value={{ suite, suites, setSuite }}>{children}</SuiteContext.Provider>;
}
