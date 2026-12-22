/**
 * API client for BruMark backend
 */

const API_BASE = '/api';
import type { BenchmarkSuite, BenchmarkSuiteId } from './suiteSelection';

function suiteQuery(suite: BenchmarkSuiteId): string {
  return `?suite=${suite}`;
}

const MAX_ETAG_CACHE_ENTRIES = 100;
const etagCache = new Map<string, { etag: string; data: unknown }>();

function clearEtagCache(): void {
  etagCache.clear();
}

async function fetchJson<T>(url: string): Promise<T> {
  const fullUrl = `${API_BASE}${url}`;
  const cached = etagCache.get(fullUrl);
  const response = cached
    ? await fetch(fullUrl, { headers: { 'If-None-Match': cached.etag } })
    : await fetch(fullUrl);
  if (response.status === 304 && cached) {
    return cached.data as T;
  }
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  const data = (await response.json()) as T;
  const etag = response.headers?.get?.('ETag');
  if (etag) {
    if (etagCache.has(fullUrl)) {
      etagCache.delete(fullUrl);
    } else if (etagCache.size >= MAX_ETAG_CACHE_ENTRIES) {
      const oldestKey = etagCache.keys().next().value;
      if (oldestKey !== undefined) etagCache.delete(oldestKey);
    }
    etagCache.set(fullUrl, { etag, data });
  }
  return data;
}

async function deleteRequest(url: string): Promise<void> {
  const response = await fetch(`${API_BASE}${url}`, { method: 'DELETE' });
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  clearEtagCache();
}

// Types
export interface ModelRanking {
  brier?: number | null;
  probability_score?: number;
  accuracy?: number | null;
  primary_metric?: string;
  decisions_per_second?: number;
  corpus_revision?: string;
  benchmark_suite?: BenchmarkSuiteId;
  suite_name?: string;
  model_name: string;
  reasoning_effort:
    | 'none'
    | 'minimal'
    | 'low'
    | 'medium'
    | 'high'
    | 'xhigh'
    | 'max'
    | null;
  composition?: { head: string | null; scouts: string[] | null } | null;
  passed_count: number;
  question_count: number;
  avg_score: number;
  max_score: number;
  min_score: number;
  avg_cost: number;
  pricing_available?: boolean;
  total_cost: number;
  total_input_tokens: number;
  total_cached_input_tokens: number;
  total_output_tokens: number;
  total_reasoning_tokens: number;
  total_tokens: number;
  token_details_available: boolean;
  token_details_complete: boolean;
  latest_run: string;
  latest_run_id: number;
  latest_run_slug: string;
  error_rate: number;
  avg_execution_time: number;
  tokens_per_second: number;
  avg_total_problems: number;
  benchmark_version: string;
  current_benchmark_version: string;
  is_stale: boolean;
  expected_problem_count: number;
  retryable_problem_count: number;
  incomplete_problem_count: number;
  output_limited_problem_count: number;
  is_complete: boolean;
}

export interface SharedQuestionComparison {
  question_count: number;
  missed_questions_by_run: Record<number, number>;
  models: Pick<ModelRanking,
    'latest_run_id' | 'avg_score' | 'passed_count' | 'total_cost' |
    'total_input_tokens' | 'total_cached_input_tokens' | 'total_output_tokens' |
    'total_reasoning_tokens' | 'total_tokens' | 'avg_execution_time' |
    'tokens_per_second' | 'token_details_available' | 'token_details_complete' |
    'decisions_per_second' | 'probability_score' | 'accuracy' | 'brier'
  >[];
}

export interface Run {
  corpus_revision?: string;
  benchmark_suite?: BenchmarkSuiteId;
  suite_name?: string;
  id: number;
  slug: string;
  model_name: string;
  started_at: string;
  completed_at: string | null;
  total_problems: number;
  total_passed: number;
  total_failed: number;
  score: number;
  total_cost: number;
  total_input_tokens: number;
  total_cached_input_tokens: number;
  total_output_tokens: number;
  total_reasoning_tokens: number;
  total_tokens: number;
  token_details_available: boolean;
  token_details_complete: boolean;
  metadata: string | null;
  avg_duration: number | null;
  benchmark_version: string;
  current_benchmark_version: string;
  is_stale: boolean;
  expected_problem_count: number;
  retryable_problem_count: number;
  incomplete_problem_count: number;
  output_limited_problem_count: number;
  is_complete: boolean;
}

export interface Result {
  benchmark_suite?: BenchmarkSuiteId;
  suite_name?: string;
  id: number;
  run_id: number;
  slug: string;
  run_slug: string;
  problem_name: string;
  problem_type: string;
  category: string;
  prompt: string;
  response: string | null;
  expected: string;
  passed: boolean;
  score: number;
  weight: number;
  error_message: string | null;
  execution_time: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  input_tokens: number;
  cached_input_tokens: number;
  output_tokens: number;
  reasoning_tokens: number;
  token_details_available: boolean;
  cost: number;
  created_at: string;
  metadata: string | null;
}

export interface RunStats {
  problem_type: string;
  total: number;
  passed: number;
  pass_rate: number;
  avg_score: number;
  avg_time: number;
  total_input_tokens: number;
  total_cached_input_tokens: number;
  total_output_tokens: number;
  total_reasoning_tokens: number;
  total_tokens: number;
  avg_tokens_per_problem: number;
  total_cost: number;
}

export interface CategoryStats {
  category: string;
  problem_type: string;
  total: number;
  passed: number;
  avg_score: number;
}

export interface RunComparison {
  run1: {
    id: number;
    slug: string;
    model_name: string | null;
    score?: number | null;
    missed_question_count?: number;
  };
  run2: {
    id: number;
    slug: string;
    model_name: string | null;
    score?: number | null;
    missed_question_count?: number;
  };
  shared_question_count?: number;
  problems: {
    problem_name: string;
    prompt: string | null;
    run1_passed: boolean | null;
    run1_score: number | null;
    run1_result_id: number | null;
    run1_result_slug: string | null;
    run1_response: string | null;
    run1_error_message?: string | null;
    run1_incomplete_reason?: string | null;
    run1_output_tokens?: number | null;
    run1_execution_time?: number | null;
    run1_answer_passed: boolean[] | null;
    run2_passed: boolean | null;
    run2_score: number | null;
    run2_result_id: number | null;
    run2_result_slug: string | null;
    run2_response: string | null;
    run2_error_message?: string | null;
    run2_incomplete_reason?: string | null;
    run2_output_tokens?: number | null;
    run2_execution_time?: number | null;
    run2_answer_passed: boolean[] | null;
    delta: number;
    status_changed: boolean | null;
  }[];
  improved: number;
  regressed: number;
  unchanged: number;
}

export interface ProblemStats {
  problem_name: string;
  problem_type: string;
  category: string;
  expected: string;
  total_attempts: number;
  models_attempted: number;
  total_passed: number;
  pass_rate: number;
  avg_score: number;
  best_score: number;
  worst_score: number;
  models_solved: string | null;
  solved_by_count: number;
}

export interface RunStatsUpdate {
  run_id: number;
  run_slug: string;
  total_problems: number;
  total_passed: number;
  total_failed: number;
  score: number;
  total_cost: number;
  total_input_tokens: number;
  total_cached_input_tokens: number;
  total_output_tokens: number;
  total_reasoning_tokens: number;
  total_tokens: number;
}

export interface UpdateResultResponse {
  result: Result;
  run_stats: RunStatsUpdate;
}

// API functions
export const api = {
  getSuites: () => fetchJson<BenchmarkSuite[]>('/suites'),
  // Ranking & Models
  getRanking: async (suite: BenchmarkSuiteId = 'v1') =>
    (await fetchJson<ModelRanking[]>(`/ranking${suiteQuery(suite)}`))
      .filter(model => suite === 'v1' || model.question_count > 0),
  getModels: (suite: BenchmarkSuiteId = 'v1') => fetchJson<string[]>(`/models${suiteQuery(suite)}`),
  getModelHistory: (model: string, suite: BenchmarkSuiteId = 'v1') => fetchJson<Run[]>(`/models/${encodeURIComponent(model)}/history${suiteQuery(suite)}`),

  // Runs
  getRuns: async (suite: BenchmarkSuiteId = 'v1') =>
    (await fetchJson<Run[]>(`/runs${suiteQuery(suite)}`))
      .filter(run => suite === 'v1' || run.total_problems > 0),
  getRun: (key: string | number, suite: BenchmarkSuiteId = 'v1') => fetchJson<Run>(`/runs/${encodeURIComponent(String(key))}${suiteQuery(suite)}`),
  getRunResults: (key: string | number, suite: BenchmarkSuiteId = 'v1') => fetchJson<Result[]>(`/runs/${encodeURIComponent(String(key))}/results${suiteQuery(suite)}`),
  getRunResultsSummary: (key: string | number, suite: BenchmarkSuiteId = 'v1') => fetchJson<Result[]>(`/runs/${encodeURIComponent(String(key))}/results${suiteQuery(suite)}&summary=1`),
  getRunStats: (key: string | number, suite: BenchmarkSuiteId = 'v1') => fetchJson<RunStats[]>(`/runs/${encodeURIComponent(String(key))}/stats${suiteQuery(suite)}`),
  getRunCategories: (key: string | number, suite: BenchmarkSuiteId = 'v1') => fetchJson<CategoryStats[]>(`/runs/${encodeURIComponent(String(key))}/categories${suiteQuery(suite)}`),
  deleteRun: (key: string | number, suite: BenchmarkSuiteId = 'v1') => deleteRequest(`/runs/${encodeURIComponent(String(key))}${suiteQuery(suite)}`),

  // Results
  getResult: (id: number, suite: BenchmarkSuiteId = 'v1') => fetchJson<Result>(`/results/${id}${suiteQuery(suite)}`),
  getResultBySlug: (runKey: string | number, resultKey: string | number, suite: BenchmarkSuiteId = 'v1') =>
    fetchJson<Result>(`/runs/${encodeURIComponent(String(runKey))}/results/${encodeURIComponent(String(resultKey))}${suiteQuery(suite)}`),
  updateResult: async (runKey: string | number, resultKey: string | number, passed: boolean, score?: number, suite: BenchmarkSuiteId = 'v1'): Promise<UpdateResultResponse> => {
    const response = await fetch(`${API_BASE}/runs/${encodeURIComponent(String(runKey))}/results/${encodeURIComponent(String(resultKey))}${suiteQuery(suite)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ passed, score: score ?? (passed ? 1.0 : 0.0) }),
    });
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    clearEtagCache();
    return response.json();
  },

  // Problems
  getProblems: (suite: BenchmarkSuiteId = 'v1') => fetchJson<string[]>(`/problems${suiteQuery(suite)}`),
  getProblemStats: (suite: BenchmarkSuiteId = 'v1') => fetchJson<ProblemStats[]>(`/problems/stats${suiteQuery(suite)}`),
  getProblemStatsSummary: (suite: BenchmarkSuiteId = 'v1') => fetchJson<ProblemStats[]>(`/problems/stats${suiteQuery(suite)}&summary=1`),
  getProblemHistory: (name: string, suite: BenchmarkSuiteId = 'v1') => fetchJson<(Result & { model_name: string; run_date: string })[]>(
    `/problems/${encodeURIComponent(name)}/history${suiteQuery(suite)}`
  ),

  // Comparisons
  getSharedQuestionComparison: (runIds: readonly number[], suite: BenchmarkSuiteId = 'v1') =>
    fetchJson<SharedQuestionComparison>(`/comparison/shared${suiteQuery(suite)}&run_ids=${runIds.join(',')}`),
  compareRuns: (key1: string | number, key2: string | number, suite: BenchmarkSuiteId = 'v1', sharedCompleted = false) =>
    fetchJson<RunComparison>(`/compare/${encodeURIComponent(String(key1))}/${encodeURIComponent(String(key2))}${suiteQuery(suite)}${sharedCompleted ? '&shared_completed=1' : ''}`),
};
