import { describe, expect, it } from 'vitest';
import names from './problemNames.json';
import { displayProblemName } from './problemNames';

describe('problem display names', () => {
  it('gives every frozen decision a distinct readable name without its internal ID', () => {
    const labels = Object.entries(names).map(([stored, expected]) => {
      expect(displayProblemName(stored)).toBe(expected);
      return expected;
    });
    expect(labels).toHaveLength(100);
    expect(new Set(labels).size).toBe(100);
    expect(labels.every(label => !/^d\d{3}:/.test(label))).toBe(true);
  });

  it('preserves other problem names and hides IDs on unmapped decision names', () => {
    expect(displayProblemName('Counting')).toBe('Counting');
    expect(displayProblemName('d101: Cache Boundary')).toBe('Cache Boundary');
  });
});
