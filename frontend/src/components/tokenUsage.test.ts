import { describe, expect, it } from 'vitest';
import { formatTokenBreakdown } from './tokenUsage';

describe('formatTokenBreakdown', () => {
  it('shows cached and reasoning tokens as subsets of input and output', () => {
    expect(formatTokenBreakdown({
      totalTokens: 1_145_625,
      inputTokens: 380_408,
      cachedInputTokens: 46_080,
      outputTokens: 765_217,
      reasoningTokens: 710_807,
      detailsAvailable: true,
      detailsComplete: true,
    })).toBe([
      'Total: 1,145,625 (input + output)',
      'Input: 380,408',
      'Output: 765,217',
      'Cached input: 46,080 (included in input)',
      'Reasoning output: 710,807 (included in output)',
    ].join('\n'));
  });

  it('labels incomplete detail aggregates as partial', () => {
    expect(formatTokenBreakdown({
      totalTokens: 100,
      inputTokens: 40,
      cachedInputTokens: 5,
      outputTokens: 60,
      reasoningTokens: 20,
      detailsAvailable: true,
      detailsComplete: false,
    })).toContain('Reasoning output: >=20 (partial) (included in output)');
  });

  it('does not infer cached or reasoning details when unavailable', () => {
    expect(formatTokenBreakdown({
      totalTokens: 100,
      inputTokens: 40,
      cachedInputTokens: 0,
      outputTokens: 60,
      reasoningTokens: 0,
      detailsAvailable: false,
    })).toContain('Cached input: N/A\nReasoning output: N/A');
  });
});
