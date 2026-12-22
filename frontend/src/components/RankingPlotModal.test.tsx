import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import type { ModelRanking } from '../api';
import { RankingPlotModal } from './RankingPlotModal';

function model(name: string): ModelRanking {
  return {
    model_name: name, reasoning_effort: 'high',
    passed_count: 306, question_count: 306, avg_total_problems: 306,
    avg_score: 90, max_score: 90, min_score: 90,
    avg_cost: 1, total_cost: 1,
    total_input_tokens: 0, total_cached_input_tokens: 0,
    total_output_tokens: 0, total_reasoning_tokens: 0, total_tokens: 0,
    token_details_available: false, token_details_complete: false,
    latest_run: '2026-09-17', latest_run_id: 1,
    latest_run_slug: name.replace(/[/:]/g, '-'),
    error_rate: 0, avg_execution_time: 0, tokens_per_second: 0,
    benchmark_version: 'v10', current_benchmark_version: 'v10',
    is_stale: false, expected_problem_count: 306, retryable_problem_count: 0,
    incomplete_problem_count: 0, output_limited_problem_count: 0, is_complete: true,
  };
}

describe('ranking comparison', () => {
  it('uses distinct colors for two effort variants of the same model', () => {
    const models = [
      model('provider-a/example:high'),
      model('provider-a/example:low'),
    ];
    const html = renderToStaticMarkup(<RankingPlotModal models={models} onClose={() => {}} />);
    const colors = [...html.matchAll(/style="height:[^;"]+;background-color:([^"]+)" title=/g)]
      .map(match => match[1]);
    expect(colors).toHaveLength(2);
    expect(colors[0]).not.toBe(colors[1]);
  });

  it('shares colors across effort variants without conflating different providers', () => {
    const models = [
      model('provider-a/example:high'),
      model('provider-a/example:low'),
      model('provider-b/example:high'),
    ];
    const html = renderToStaticMarkup(<RankingPlotModal models={models} onClose={() => {}} />);
    const colors = [...html.matchAll(/style="height:[^;"]+;background-color:([^"]+)" title=/g)]
      .map(match => match[1]);
    expect(colors).toHaveLength(3);
    expect(colors[0]).toBe(colors[1]);
    expect(colors[0]).not.toBe(colors[2]);
  });
});
