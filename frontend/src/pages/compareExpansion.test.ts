import { describe, expect, it } from 'vitest';
import {
  areAllProblemsExpanded,
  toggleAllProblemsExpanded,
} from './compareExpansion';

const divergences = ['Improved problem', 'Regressed problem'];

describe('compare expansion', () => {
  it('expands every divergence while preserving other expanded rows', () => {
    const expanded = toggleAllProblemsExpanded(
      divergences,
      new Set(['Matching problem']),
    );

    expect([...expanded]).toEqual([
      'Matching problem',
      'Improved problem',
      'Regressed problem',
    ]);
    expect(areAllProblemsExpanded(divergences, expanded)).toBe(true);
  });

  it('collapses every divergence once all are expanded', () => {
    const expanded = toggleAllProblemsExpanded(
      divergences,
      new Set([...divergences, 'Matching problem']),
    );

    expect([...expanded]).toEqual(['Matching problem']);
    expect(areAllProblemsExpanded(divergences, expanded)).toBe(false);
  });
});
