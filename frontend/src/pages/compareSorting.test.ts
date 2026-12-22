import { describe, expect, it } from 'vitest';
import { sortByDelta } from './compareSorting';

const comparisons = [
  { problem_name: 'unchanged', delta: 0 },
  { problem_name: 'improved', delta: 0.5 },
  { problem_name: 'regressed', delta: -0.25 },
];

describe('sortByDelta', () => {
  it('sorts descending without mutating input', () => {
    const sorted = sortByDelta(comparisons, 'desc');

    expect(sorted.map(problem => problem.problem_name)).toEqual([
      'improved',
      'unchanged',
      'regressed',
    ]);
    expect(comparisons.map(problem => problem.problem_name)).toEqual([
      'unchanged',
      'improved',
      'regressed',
    ]);
  });

  it('sorts ascending', () => {
    expect(
      sortByDelta(comparisons, 'asc').map(problem => problem.problem_name),
    ).toEqual(['regressed', 'unchanged', 'improved']);
  });
});
