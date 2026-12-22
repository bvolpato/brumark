import { describe, expect, it } from 'vitest';
import {
  normalizedScoreTone,
  scoreTone,
} from './scoreTone';

describe('scoreTone', () => {
  it.each([
    [49.99, 'red'],
    [50, 'yellow'],
    [69.99, 'yellow'],
    [70, 'green'],
  ] as const)('maps %s to %s', (score, expected) => {
    expect(scoreTone(score)).toBe(expected);
  });
});

describe('normalizedScoreTone', () => {
  it.each([
    [0.4999, 'red'],
    [0.5, 'yellow'],
    [0.6999, 'yellow'],
    [0.7, 'green'],
  ] as const)('maps %s to %s', (score, expected) => {
    expect(normalizedScoreTone(score)).toBe(expected);
  });
});
