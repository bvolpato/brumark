import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import type { ModelRanking, SharedQuestionComparison } from '../api';
import { SuiteContext } from '../useSuite';
import type { BenchmarkSuiteId } from '../suiteSelection';
import RankingPage from './RankingPage';

function model(name: string): ModelRanking {
  return {
    model_name: name, reasoning_effort: 'max',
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

const models = [
  model('openai/gpt-6.1-sol:max'),
  model('openai/gpt-6-luna:max'),
  model('anthropic/opus-5.5:max'),
];

function renderRanking(filter: string, suite: BenchmarkSuiteId = 'v1', rows = models, shared?: SharedQuestionComparison) {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity } } });
  client.setQueryData(['ranking', suite], rows);
  const params = new URLSearchParams({ suite, filter });
  if (shared) {
    client.setQueryData(['shared-completed-questions', suite, rows.map(row => row.latest_run_id).sort((a, b) => a - b)], shared);
    params.set('shared_completed', '1');
  }
  try {
    return renderToStaticMarkup(
      <QueryClientProvider client={client}>
        <MemoryRouter initialEntries={[`/?${params}`]}>
          <SuiteContext.Provider value={{ suite, suites: [], setSuite: () => {} }}>
            <RankingPage />
          </SuiteContext.Provider>
        </MemoryRouter>
      </QueryClientProvider>,
    );
  } finally {
    client.clear();
  }
}

describe('ranking URL filter', () => {
  it('ranks models by scores on the same completed questions and shows the shared denominator', () => {
    const first = {
      ...model('provider/first'), avg_score: 93, latest_run_id: 1,
      incomplete_problem_count: 2, output_limited_problem_count: 2,
    };
    const second = { ...model('provider/second'), avg_score: 88, latest_run_id: 2, is_complete: false };
    const html = renderRanking('', 'v1', [first, second], {
      question_count: 4,
      missed_questions_by_run: { 1: 2, 2: 0 },
      models: [
        { ...first, avg_score: 75, passed_count: 3, total_cost: 0.08 },
        { ...second, avg_score: 100, passed_count: 4, total_cost: 0.12 },
      ],
    });
    expect(html.indexOf('provider-second')).toBeLessThan(html.indexOf('provider-first'));
    expect(html).toContain('4 shared questions across 2 matching models');
    expect(html).toContain('3/4');
    expect(html).toContain('4/4');
    expect(html).toContain('$0.0800');
    expect(html).toContain('Exclude provider/first');
    expect(html).toContain('2 missed');
    expect(html).toContain('0 missed');
    expect(html).not.toContain('output-limited');
    expect(html).not.toContain('93.0%');
  });

  it('shows an empty comparison when none of the questions are shared', () => {
    const html = renderRanking('', 'v1', [model('provider/first')], {
      question_count: 0, models: [], missed_questions_by_run: { 1: 306 },
    });
    expect(html).toContain('No shared completed questions.');
    expect(html).toContain('Exclude provider/first');
    expect(html).toContain('306 missed');
    expect(html).not.toContain('90.0%');
  });

  it('shows retryable attempts even when every question has a recorded result', () => {
    const row = { ...model('google/gemini-4-argon:high'), retryable_problem_count: 3, incomplete_problem_count: 3, is_complete: false };
    const html = renderRanking('', 'v1', [row]);
    expect(html).toContain('306/306 questions recorded; 3 need retry');
    expect(html).toContain('3 to retry');
  });

  it('ranks output-limited attempts using their recorded scores', () => {
    const row = {
      ...model('anthropic/opus-5:max'),
      avg_score: 77.6,
      max_score: 77.6,
      retryable_problem_count: 1,
      incomplete_problem_count: 2,
      output_limited_problem_count: 2,
    };
    const lower = { ...model('provider/lower'), avg_score: 70, max_score: 70 };
    const html = renderRanking('', 'v1', [lower, row]);
    expect(html).toContain('77.6%');
    expect(html).toContain('2 responses reached the output limit and were scored');
    expect(html).toContain('2 output-limited');
    expect(html).toContain('>#1</span>');
    expect(html.indexOf('anthropic-opus-5-max')).toBeLessThan(html.indexOf('provider-lower'));
    expect(html).not.toContain('partial 306/306');
    expect(html).not.toContain('to retry');
  });

  it('shows only unresolved failures as retries in a mixed partial run', () => {
    const row = {
      ...model('anthropic/opus-5:max'),
      retryable_problem_count: 3,
      incomplete_problem_count: 3,
      output_limited_problem_count: 2,
      is_complete: false,
    };
    const html = renderRanking('', 'v1', [row]);
    expect(html).toContain('1 needs retry');
    expect(html).toContain('1 to retry');
    expect(html).toContain('2 output-limited');
    expect(html).not.toContain('3 to retry');
  });

  it('links the canonical V1 model ID', () => {
    const html = renderRanking('gpt-6.1-sol', 'v1', [model('openai/gpt-6.1-sol:max')]);
    expect(html).toContain('href="/runs/openai-gpt-6.1-sol-max?suite=v1"');
  });

  it('restores the input and matching rows from an encoded regex on reload', () => {
    const filter = '^openai/(gpt-6\\.1-sol|gpt-6-luna):max$';
    const html = renderRanking(filter);
    expect(html).toContain(`value="${filter}"`);
    expect(html).toContain('href="/runs/openai-gpt-6.1-sol-max?suite=v1"');
    expect(html).toContain('href="/runs/openai-gpt-6-luna-max?suite=v1"');
    expect(html).not.toContain('href="/runs/anthropic-opus-5.5-max?suite=v1"');
  });

  it('preserves an invalid regex from the URL and shows its error after reload', () => {
    const html = renderRanking('(');
    expect(html).toContain('value="("');
    expect(html).toContain('Invalid regex:');
    expect(html).not.toContain('href="/runs/openai-gpt-6.1-sol-max?suite=v1"');
  });

  it('shows decision score details on hover without component captions', () => {
    const row = { ...model('typesafe/jev-1.13.0'), avg_score: 71.8, max_score: 71.8,
      passed_count: 65, question_count: 100, expected_problem_count: 100,
      primary_metric: 'decision_score', brier: 0.214023, accuracy: 0.65, probability_score: 0.785977,
      tokens_per_second: 2, decisions_per_second: 2.15 };
    const html = renderRanking('', 'decisions_v1', [row]);
    expect(html).toContain('Score');
    expect(html).toContain('71.8%');
    expect(html).not.toContain('Labels 65.0%');
    expect(html).not.toContain('Probability 78.6%');
    expect(html).toContain('50% label accuracy + 50% probability quality');
    expect(html).toContain('Label accuracy: 65.0% (65/100 correct)');
    expect(html).toContain('Probability quality: 78.6%');
    expect(html).toContain('Normalized Brier loss: 0.2140');
    expect(html.replace(/title="[^"]*"/g, '')).not.toContain('Label accuracy:');
    expect(html.replace(/title="[^"]*"/g, '')).not.toContain('Probability quality:');
    expect(html).toContain('Correct labels');
    expect(html).toContain('65/100');
    expect(html).not.toContain('Adj. Score');
    expect(html).toContain('Decisions/s');
    expect(html).toContain('2.15');
    expect(html).not.toContain('Tok/s');
  });

  it('omits unavailable probability details from the score hover text', () => {
    const html = renderRanking('', 'decisions_v1', [model('typesafe/jev-1.13.0')]);
    expect(html).toContain('50% label accuracy + 50% probability quality');
    expect(html).not.toContain('Label accuracy:');
    expect(html).not.toContain('Probability quality:');
    expect(html).not.toContain('Normalized Brier loss:');
    expect(html).not.toContain('NaN');
  });

  it.each(['clef:nf4', 'clef:bf16', 'clef-flash:nf4', 'clef-flash:bf16'])(
    'shows local %s inference cost as unmeasured', (name) => {
      const row = { ...model(`cloudflare/${name}`), avg_cost: 0, total_cost: 0,
        pricing_available: false };
      const html = renderRanking('', 'decisions_v1', [row]);
      expect(html).toContain('Local inference cost is unmeasured.');
      expect(html).toContain('Unmeasured');
      expect(html).not.toContain('$0.0000');
    },
  );

  it.each([['clef', 0.0577872, '$0.0578'], ['clef-flash', 0.00914964, '$0.0091']] as const)(
    'shows the estimated hosted %s cost', (name, cost, display) => {
      const row = { ...model(`cloudflare/${name}`), avg_cost: cost, total_cost: cost,
        pricing_available: true };
      const html = renderRanking('', 'decisions_v1', [row]);
      expect(html).toContain(display);
      expect(html).not.toContain('Unmeasured');
    },
  );
});
