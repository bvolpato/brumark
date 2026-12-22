import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import ResultDetailPage from './ResultDetailPage';
import { SuiteContext } from '../useSuite';
import type { BenchmarkSuiteId } from '../suiteSelection';

const expandedChecks = vi.hoisted(() => ({ value: false }));
vi.mock('react', async importOriginal => {
  const react = await importOriginal<typeof import('react')>();
  return {
    ...react,
    useState: (initialState: unknown) => react.useState(
      expandedChecks.value && initialState === false ? true : initialState,
    ),
  };
});

const errorMessage = "Incomplete response: OpenAI provider failed: server_error: request ID wfr_regression\nPassed 0/3 test cases.\nTest 1: expected '42', got ''";
const rawPrompt = '=== SYSTEM PROMPT ===\nAnswer all questions.\n\n=== USER PROMPT ===\n1. Original input\n---\n2. Another input';

function renderResult(savedPrompt: string | null = rawPrompt, suite: BenchmarkSuiteId = 'v1', testCases?: unknown[], overrides: Record<string, unknown> = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } });
  client.setQueryData(['run', 'run', suite], { model_name: 'openai/gpt-6.2-astra:high', benchmark_suite: suite, benchmark_version: suite === 'v2' ? 'v11' : 'v10', current_benchmark_version: suite === 'v2' ? 'v11' : 'v10', is_stale: false });
  client.setQueryData(['result', 'run', 'result', suite], {
    problem_name: 'Counting',
    problem_type: 'qa',
    category: 'math',
    passed: false,
    score: 0,
    cost: 0,
    total_tokens: 0,
    input_tokens: 0,
    cached_input_tokens: 0,
    output_tokens: 0,
    reasoning_tokens: 0,
    token_details_available: false,
    execution_time: 3600,
    prompt: 'Display-only problem',
    response: '',
    error_message: errorMessage,
    metadata: JSON.stringify({
      raw_prompt: savedPrompt,
      raw_response: '',
      incomplete_reason: errorMessage.split('\n')[0].replace('Incomplete response: ', ''),
      test_case_details_list: testCases ?? [{ name: 'Test 1', input: 'input', expected: '42', actual: '', passed: false }],
    }),
    ...overrides,
  });
  try {
    return renderToStaticMarkup(
      <QueryClientProvider client={client}>
        <MemoryRouter initialEntries={['/runs/run/results/result']}>
          <SuiteContext.Provider value={{ suite, suites: [], setSuite: () => {} }}>
          <Routes>
            <Route path="/runs/:runId/results/:resultId" element={<ResultDetailPage />} />
          </Routes>
          </SuiteContext.Provider>
        </MemoryRouter>
      </QueryClientProvider>,
    );
  } finally {
    client.clear();
  }
}

function copyButton(html: string) {
  return html.match(/<button\b[^>]*>.*?<\/button>/gs)?.find(button => button.includes('Copy full prompt'));
}

describe('result details', () => {
  it('uses the structured decision view and keeps the exact saved prompt available to copy', () => {
    const prompt = JSON.stringify({
      question: { type: 'score', instructions: 'Count verified gates.', levels: [{ label: '0 gates', description: 'None.' }, { label: '1 gate', description: 'One.' }] },
      state: { release_head_sha: 'abc' },
    });
    const html = renderResult(null, 'decisions_v1', undefined, {
      problem_type: 'decision', prompt, response: '{"model":"gpt-6-luna"}', expected: '1',
      metadata: JSON.stringify({ decision_metrics: { predicted: 0, expected: 1, value: 0.4, confidence: 0.7, probabilities: { 0: 0.6, 1: 0.4 } }, rationale: 'One gate passes.' }),
    });
    expect(html).toContain('Decision result');
    expect(html).toContain('Most likely level');
    expect(html).toContain('Supplied evidence');
    expect(html).toContain('Raw Model Response');
    expect(html).toContain('One gate passes.');
    expect(copyButton(html)).not.toContain('disabled=""');
    expect(html).not.toContain('Full Model Response');
    expect(html).not.toContain('Expected Output');
  });

  it('preserves fixed decision grades and read-only retired results', () => {
    expect(renderResult(rawPrompt, 'decisions_v1')).not.toContain('Mark as Correct');
    expect(renderResult(rawPrompt, 'v2')).not.toContain('Mark as Correct');
    expect(renderResult(rawPrompt, 'v1')).toContain('Mark as Correct');
  });

  it('shows passed and failed cases in their original order by default', () => {
    const names = ['Question 1', 'Question 2', 'Question 3', 'Question 4'];
    const html = renderResult(rawPrompt, 'v1', names.map((name, index) => ({
      name, expected: '42', actual: index % 2 === 0 ? '42' : '', passed: index % 2 === 0,
    })));
    const positions = names.map(name => html.indexOf(name));
    expect(positions).not.toContain(-1);
    expect(positions).toEqual([...positions].sort((left, right) => left - right));
    expect(html).toContain('2/4 passed');
  });

  it('expands passed structured fields without losing JSON types or values', () => {
    const values = [
      'fair_epoch_credit',
      { start_s: null, X: null, Y: null },
      10,
      0,
      false,
      null,
      ['X', 0, false, null],
      'def example():\n    return 0',
    ];
    const testCases = values.map((value, index) => ({
      name: `Field ${index}`,
      passed: true,
      weight: 1 / values.length,
      expected: value,
      actual: value,
    }));
    const collapsed = renderResult(rawPrompt, 'v2', testCases);
    expect(collapsed).toContain(`${values.length}/${values.length} passed`);
    expect(collapsed).not.toContain('fair_epoch_credit');
    expandedChecks.value = true;
    let expanded: string;
    try {
      expanded = renderResult(rawPrompt, 'v2', testCases);
    } finally {
      expandedChecks.value = false;
    }
    const blocks = [...expanded.matchAll(/<pre[^>]*>([\s\S]*?)<\/pre>/g)].map(match => match[1]);
    for (const value of values) {
      const text = typeof value === 'string' ? value : JSON.stringify(value, null, 2);
      const escaped = renderToStaticMarkup(<>{text}</>);
      expect(blocks.filter(block => block === escaped)).toHaveLength(2);
    }
    expect(expanded).not.toContain('No output');
  });

  it('renders typed failed-row previews and inputs while marking only absent output missing', () => {
    const html = renderResult(rawPrompt, 'v2', [
      { name: 'Grant', input: { epoch: 3 }, expected: { X: null }, actual: { X: 10 }, passed: false },
      { name: 'Literal', input: false, expected: 0, actual: false, passed: false },
      { name: 'Missing', expected: null, passed: false },
    ]);
    const blocks = [...html.matchAll(/<pre[^>]*>([\s\S]*?)<\/pre>/g)].map(match => match[1]);
    for (const value of [{ X: null }, { X: 10 }, 0, false, null]) {
      expect(blocks).toContain(renderToStaticMarkup(<>{JSON.stringify(value, null, 2)}</>));
    }
    expect(html).toContain('got: {');
    expect(html).toContain('got: false');
    expect(html).toContain(renderToStaticMarkup(<>{JSON.stringify({ epoch: 3 }, null, 2)}</>));
    expect(html.match(/No output/g)).toHaveLength(1);
  });

  it('keeps V2 drilldown links without repeating suite or corpus labels', () => {
    const html = renderResult(rawPrompt, 'v2');
    expect(html).toContain('href="/runs/run?suite=v2"');
    expect(html).not.toContain('>V2</span>');
    expect(html).not.toContain('Corpus v11');
  });
  it('shows the complete error even when structured test-case details exist', () => {
    const html = renderResult();
    const escapedError = renderToStaticMarkup(<>{errorMessage}</>);
    const blocks = [...html.matchAll(/<pre[^>]*>([\s\S]*?)<\/pre>/g)].map(match => match[1]);
    expect(blocks).toContain(escapedError);
    expect(html).toContain('Test Cases');
  });

  it('offers the saved full prompt even when the model returned no response', () => {
    const html = renderResult();
    expect(copyButton(html)).toBeDefined();
    expect(copyButton(html)).not.toContain('disabled=""');
    expect(html).toContain('Raw Prompt');
  });

  it('does not substitute the display-only problem when a full prompt was not saved', () => {
    const html = renderResult(null);
    expect(copyButton(html)).toContain('disabled=""');
    expect(html).toContain('Full prompt was not saved for this result');
  });
});
