import { describe, expect, it } from 'vitest';
import { sameSuite, selectSuite, suitePath, type BenchmarkSuite } from './suiteSelection';

const suites: BenchmarkSuite[] = [
  { id: 'v1', name: 'Original suite', problem_count: 306, corpus_revision: 'v10' },
  { id: 'decisions_v1', name: 'Decisions V1', problem_count: 100, corpus_revision: 'decisions-v1.1' },
];

describe('benchmark suite selection', () => {
  it('defaults to V1 and accepts the active decisions suite', () => {
    expect(selectSuite(null, null, suites)).toBe('v1');
    expect(selectSuite(null, 'decisions_v1', suites)).toBe('decisions_v1');
    expect(selectSuite('v1', 'decisions_v1', suites)).toBe('v1');
    expect(selectSuite('decisions_v1', 'v1', suites)).toBe('decisions_v1');
  });

  it('drops retired preferences and unavailable suites', () => {
    expect(selectSuite('v2', 'v2', suites)).toBe('v1');
    expect(selectSuite(null, 'v2', suites)).toBe('v1');
    expect(selectSuite('decisions_v1', null, [suites[0]])).toBe('v1');
  });

  it('opens old unqualified detail links in V1 despite a saved decisions preference', () => {
    expect(selectSuite(null, 'decisions_v1', suites, true)).toBe('v1');
    expect(selectSuite('decisions_v1', 'v1', suites, true)).toBe('decisions_v1');
  });

  it('preserves selected suite on drilldowns and comparison URLs', () => {
    expect(suitePath('/runs/model-run/results/question?view=raw#answer', 'decisions_v1'))
      .toBe('/runs/model-run/results/question?view=raw&suite=decisions_v1#answer');
    expect(suitePath('/compare?base=a&compare=b&suite=v1', 'decisions_v1'))
      .toBe('/compare?base=a&compare=b&suite=decisions_v1');
  });

  it('rejects cross-suite comparisons and treats legacy runs as V1', () => {
    expect(sameSuite({}, { benchmark_suite: 'v1' })).toBe(true);
    expect(sameSuite({}, { benchmark_suite: 'v2' })).toBe(false);
    expect(sameSuite({}, { benchmark_suite: 'decisions_v1' })).toBe(false);
    expect(sameSuite({ benchmark_suite: 'v2' }, { benchmark_suite: 'v2' })).toBe(true);
  });
});
