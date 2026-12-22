export type BenchmarkSuiteId = 'v1' | 'v2' | 'decisions_v1';

export interface BenchmarkSuite {
  id: BenchmarkSuiteId;
  name: string;
  problem_count: number;
  corpus_revision?: string;
}

export function parseSuite(value: string | null): BenchmarkSuiteId | null {
  return value === 'v1' || value === 'v2' || value === 'decisions_v1' ? value : null;
}

export function selectSuite(
  requested: string | null,
  stored: string | null,
  suites: BenchmarkSuite[],
  legacyDetail = false,
): BenchmarkSuiteId {
  const active = (value: string | null) => {
    const parsed = parseSuite(value);
    return parsed !== 'v2' && suites.some(suite => suite.id === parsed) ? parsed : null;
  };
  return active(requested) ?? (legacyDetail ? 'v1' : active(stored)) ?? 'v1';
}

export function suitePath(path: string, suite: BenchmarkSuiteId): string {
  const url = new URL(path, 'http://brumark.local');
  url.searchParams.set('suite', suite);
  return `${url.pathname}${url.search}${url.hash}`;
}

export function sameSuite(
  first: { benchmark_suite?: BenchmarkSuiteId },
  second: { benchmark_suite?: BenchmarkSuiteId },
): boolean {
  return (first.benchmark_suite ?? 'v1') === (second.benchmark_suite ?? 'v1');
}
