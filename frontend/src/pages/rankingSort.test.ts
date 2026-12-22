import { describe, expect, it } from 'vitest';
import type { ModelRanking } from '../api';
import { costAdjustedScore } from './rankingValue';
import { sortRanking } from './rankingSort';

function model(
  name: string,
  score: number,
  cost: number,
  extra: Partial<ModelRanking> = {},
): ModelRanking {
  return {
    model_name: name,
    reasoning_effort: null,
    passed_count: 0,
    question_count: 306,
    avg_score: score,
    max_score: score,
    min_score: score,
    avg_cost: cost,
    total_cost: cost,
    total_input_tokens: 0,
    total_cached_input_tokens: 0,
    total_output_tokens: 0,
    total_reasoning_tokens: 0,
    total_tokens: 0,
    token_details_available: false,
    token_details_complete: false,
    latest_run: '2026-07-05 00:00:00',
    latest_run_id: 1,
    latest_run_slug: name.replace('/', '-'),
    error_rate: 0,
    avg_execution_time: 0,
    tokens_per_second: 0,
    avg_total_problems: 306,
    benchmark_version: 'v10',
    current_benchmark_version: 'v10',
    is_stale: false,
    expected_problem_count: 306,
    retryable_problem_count: 0,
    incomplete_problem_count: 0,
    output_limited_problem_count: 0,
    is_complete: true,
    ...extra,
  };
}

describe('costAdjustedScore', () => {
  it('lets intelligence dominate while applying a log cost penalty', () => {
    expect(costAdjustedScore(model('ten-dollar', 80, 10))).toBeCloseTo(80);
    expect(costAdjustedScore(model('hundred-dollar', 80, 100))).toBeCloseTo(70);
    expect(costAdjustedScore(model('one-dollar', 80, 1))).toBeCloseTo(90);
  });

  it('treats zero cost as unknown instead of best value', () => {
    expect(costAdjustedScore(model('unknown-cost', 80, 0))).toBeNull();
  });
});

describe('sortRanking', () => {
  it('sorts model names by the displayed aliases', () => {
    const renamed = [
      model('codex/gpt-5.4:high', 90, 1),
      model('openai/gpt-6.2-astra:max', 99, 1),
      model('google/gemini-3.5-flash', 80, 1),
      model('openai/gpt-5.6-sol:max', 95, 1),
    ];
    expect(sortRanking(renamed, { key: 'model', direction: 'asc' }, new Map()).map(row => row.model_name))
      .toEqual([renamed[2].model_name, renamed[0].model_name, renamed[3].model_name, renamed[1].model_name]);
  });

  const models = [
    model('expensive-high-score', 86, 100),
    model('cheap-close-score', 84, 10),
    model('unknown-cost', 90, 0),
  ];
  const scoreRanks = new Map(models.map((row, index) => [row.model_name, index + 1]));

  it('sorts by adjusted score with unknown costs last', () => {
    expect(
      sortRanking(models, { key: 'value', direction: 'desc' }, scoreRanks).map(
        row => row.model_name,
      ),
    ).toEqual(['cheap-close-score', 'expensive-high-score', 'unknown-cost']);
  });

  it('keeps stale rows below current rows while sorting', () => {
    const stale = model('stale-cheap', 99, 1, { is_stale: true });
    expect(
      sortRanking(
        [stale, ...models],
        { key: 'value', direction: 'desc' },
        scoreRanks,
      ).at(-1)?.model_name,
    ).toBe('stale-cheap');
  });
});

it('sorts decision speed by answer rate rather than provider output-token counts', () => {
  const slower = model('large-output-counter', 80, 1, { tokens_per_second: 200, decisions_per_second: 2 });
  const faster = model('one-token-decision', 80, 1, { tokens_per_second: 3, decisions_per_second: 3 });
  expect(sortRanking([slower, faster], {key: 'speed', direction: 'desc'}, new Map()).map(row => row.model_name))
    .toEqual(['one-token-decision', 'large-output-counter']);
});
