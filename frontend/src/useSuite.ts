import { createContext, useContext } from 'react';
import type { BenchmarkSuite, BenchmarkSuiteId } from './suiteSelection';

export const SuiteContext = createContext<{
  suite: BenchmarkSuiteId;
  suites: BenchmarkSuite[];
  setSuite: (suite: BenchmarkSuiteId) => void;
} | null>(null);

export function useSuite() {
  const value = useContext(SuiteContext);
  if (!value) throw new Error('SuiteProvider is required');
  return value;
}
