import { displayProblemName } from '../problemNames';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useParams } from 'react-router-dom';
import { SuiteLink as Link } from '../components/SuiteLink';
import { useSuite } from '../useSuite';
import { ArrowLeft, CheckCircle, XCircle, Clock, Cpu, DollarSign, ChevronDown, ChevronRight, AlertCircle, Edit3, Copy } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkBreaks from 'remark-breaks';
import { PythonCodeBlock } from '../components/PythonCodeBlock';
import { api } from '../api';
import { ModelVariantBadge } from '../components/ModelVariantBadge';
import { displayModelName } from '../components/modelVariant';
import { normalizedScoreTextClass } from '../components/scoreTone';
import { TokenCount } from '../components/TokenCount';
import { FailureReasonChip } from '../components/FailureReasonChip';
import { failureReason, noResponsePlaceholder } from '../components/failureReason';
import { diagnosticSections, failurePreview, resultValueText } from './resultDiagnostics';
import { DecisionAnswerSection, DecisionPromptContent } from '../components/DecisionResult';
import { parseDecisionMetrics, parseDecisionPrompt, prettyJson } from '../components/decisionPresentation';
import type { DecisionPrompt } from '../components/decisionPresentation';

interface TestCaseDetail {
  name: string;
  input?: unknown;
  expected: unknown;
  all_expected?: string;
  actual?: unknown;
  passed: boolean;
  score: number;
  error?: string;
  stdout?: string;
  changed_files?: string[];
  judge_details?: {
    prompt: string;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    response: any;
    detail_str: string;
  };
}

interface DatadogQueryExecution {
  query_kind: string;
  candidate_query: string;
  reference_query: string;
  expected_result: unknown;
  reference_result?: unknown;
  actual_result: unknown;
  execution_error?: string;
  world?: {
    profile?: string;
    seed?: number;
    table_rows: number;
    metric_points: number;
    tables: Record<string, number>;
    metrics: Record<string, number>;
  };
}

function JsonResultBlock({ value, tone }: { value: unknown; tone: 'expected' | 'actual' }) {
  const color = tone === 'expected' ? 'text-green-300' : 'text-brand-300';
  return (
    <pre className={`code-block whitespace-pre-wrap max-h-96 overflow-y-auto text-xs ${color}`}>
      {value === null || value === undefined ? 'No result' : JSON.stringify(value, null, 2)}
    </pre>
  );
}

function DatadogQueryExecutionSection({ execution }: { execution: DatadogQueryExecution }) {
  return (
    <div className="card">
      <div className="p-4 border-b border-surface-800 flex items-center justify-between">
        <div>
          <h2 className="font-display font-semibold">Executed Datadog Query</h2>
          <p className="text-xs text-surface-500 mt-1">
            Scored by executing model query against hydrated world and comparing result.
          </p>
        </div>
        <span className="badge badge-info">{execution.query_kind}</span>
      </div>
      <div className="p-4 space-y-4">
        {execution.world && (
          <div className="flex flex-wrap gap-2 text-xs text-surface-400">
            <span className="badge badge-info">world {execution.world.profile || 'custom'}</span>
            <span className="badge badge-info">seed {execution.world.seed ?? 'n/a'}</span>
            <span className="badge badge-info">{execution.world.table_rows} table rows</span>
            <span className="badge badge-info">{execution.world.metric_points} metric points</span>
          </div>
        )}
        <div>
          <div className="text-surface-500 font-medium mb-2 text-xs uppercase">Model Query</div>
          <pre className="code-block whitespace-pre-wrap text-xs text-brand-300">{execution.candidate_query}</pre>
        </div>
        {execution.execution_error && (
          <div className="result-value-panel result-value-error whitespace-pre-wrap font-mono text-xs">
            {execution.execution_error}
          </div>
        )}
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <div>
            <div className="text-surface-500 font-medium mb-2 text-xs uppercase">Expected Result</div>
            <JsonResultBlock value={execution.expected_result} tone="expected" />
          </div>
          <div>
            <div className="text-surface-500 font-medium mb-2 text-xs uppercase">Actual Result</div>
            <JsonResultBlock value={execution.actual_result} tone="actual" />
          </div>
        </div>
        <details>
          <summary className="text-xs cursor-pointer text-surface-500 hover:text-surface-300 select-none">
            Show Reference Query
          </summary>
          <pre className="code-block whitespace-pre-wrap text-xs text-surface-300 mt-2">{execution.reference_query}</pre>
        </details>
      </div>
    </div>
  );
}

function TestCaseRow({ tc, defaultOpen = false }: { tc: TestCaseDetail; defaultOpen?: boolean }) {
  const [expanded, setExpanded] = useState(defaultOpen);
  const hasPartialScore = tc.score > 0 && tc.score < 1;
  const diagnostics = diagnosticSections(tc);
  const preview = failurePreview(tc);
  const inputText = resultValueText(tc.input);
  const expectedText = resultValueText(tc.all_expected || tc.expected);
  const actualText = resultValueText(tc.actual);
  const previewText = preview || actualText;

  return (
    <div className={`border-b border-surface-800 last:border-0 ${!tc.passed ? 'bg-red-500/5' : ''}`}>
      {/* Header row - always visible */}
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 flex items-center gap-3 hover:bg-surface-800/30 transition-colors text-left"
      >
        {expanded ? (
          <ChevronDown className="w-4 h-4 text-surface-500 flex-shrink-0" />
        ) : (
          <ChevronRight className="w-4 h-4 text-surface-500 flex-shrink-0" />
        )}
        {tc.passed ? (
          <CheckCircle className="w-5 h-5 text-green-500 flex-shrink-0" />
        ) : (
          <XCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
        )}
        <div className="flex-1 min-w-0">
          <span className="font-medium">{tc.name}</span>
          {/* Show score for partial credit OR failed tests (but hide 0%) */}
          {(hasPartialScore || (!tc.passed && tc.score !== undefined && tc.score > 0)) && (
            <span className={`text-xs ml-2 ${normalizedScoreTextClass(tc.score)}`}>
              ({(tc.score * 100).toFixed(0)}% match)
            </span>
          )}
        </div>
        {!tc.passed && (
          <span className="text-xs text-red-400 truncate max-w-xs">
            got: {previewText.slice(0, 60)}
            {previewText.length > 60 ? '...' : ''}
          </span>
        )}
      </button>

      {/* Expanded content - side by side table */}
      {expanded && (
        <div className="px-4 pb-4 ml-8">
          <table className="w-full table-fixed text-sm">
            <tbody>
              {/* Input row */}
              {inputText !== '' && (
                <tr className="border-b border-surface-800">
                  <td className="py-2 pr-4 text-surface-500 font-medium align-top w-24">Input</td>
                  <td className="py-2 min-w-0" colSpan={2}>
                    <code className="result-value block text-surface-300 bg-surface-900 px-2 py-1 rounded">
                      {inputText}
                    </code>
                  </td>
                </tr>
              )}
              {/* Expected vs Actual row - side by side */}
              <tr>
                <td className="py-2 align-top" colSpan={3}>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {/* Expected column */}
                    <div className="min-w-0">
                      <div className="text-surface-500 font-medium mb-2 text-xs uppercase">Expected</div>
                      <div className="result-value-panel result-value-success">
                        <pre className="result-value font-mono text-xs">
                          {expectedText}
                        </pre>
                      </div>
                    </div>
                    {/* Actual column */}
                    <div className="min-w-0">
                      <div className="text-surface-500 font-medium mb-2 text-xs uppercase">Actual</div>
                      <div className={`result-value-panel ${tc.passed
                        ? 'result-value-success'
                        : 'result-value-error'
                        }`}>
                        <pre className="result-value font-mono text-xs">
                          {actualText || <span className="text-surface-500 italic">No output</span>}
                        </pre>
                      </div>
                    </div>
                  </div>
                </td>
              </tr>
              {diagnostics.map(section => (
                <tr key={section.label} className="border-t border-surface-800">
                  <td className={`py-2 pr-4 font-medium align-top w-24 ${section.tone === 'error' ? 'text-red-400' : 'text-surface-400'}`}>
                    {section.label}
                  </td>
                  <td className="py-2 min-w-0" colSpan={2}>
                    <pre className={`result-value block rounded px-2 py-2 text-xs whitespace-pre-wrap ${section.tone === 'error'
                      ? 'result-value-panel result-value-error'
                      : 'bg-surface-900 text-surface-300'
                      }`}>
                      {section.value}
                    </pre>
                  </td>
                </tr>
              ))}
              {/* Judge Details row */}
              {tc.judge_details && (
                <tr className="border-t border-surface-800">
                  <td className="py-2 pr-4 text-brand-400 font-medium align-top w-24">Judge reasoning</td>
                  <td className="py-2" colSpan={2}>
                    <div className="bg-surface-900 border border-surface-700 rounded-lg p-3">
                      <div className="text-xs text-brand-300 font-mono whitespace-pre-wrap mb-2">
                        {tc.judge_details.detail_str}
                      </div>
                      <details className="mt-2 group">
                        <summary className="text-xs cursor-pointer text-surface-500 hover:text-surface-300 select-none">Show Full Judge Input/Output</summary>
                        <div className="mt-3 text-xs font-mono grid grid-cols-1 md:grid-cols-2 gap-4">
                          <div>
                            <div className="text-surface-500 mb-1 uppercase font-semibold">Prompt sent to Judge</div>
                            <pre className="result-value text-surface-300 bg-surface-950 p-2 rounded border border-surface-800 max-h-64 overflow-y-auto">
                              {tc.judge_details.prompt}
                            </pre>
                          </div>
                          <div>
                            <div className="text-surface-500 mb-1 uppercase font-semibold">LLM Response</div>
                            <pre className="result-value max-h-64 overflow-y-auto rounded border border-surface-800 bg-surface-950 p-2 text-surface-200">
                              {typeof tc.judge_details.response === 'string' 
                                ? tc.judge_details.response 
                                : JSON.stringify(tc.judge_details.response, null, 2)}
                            </pre>
                          </div>
                        </div>
                      </details>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const TEST_CASE_FILTERS = [
  ['all', 'All'],
  ['passed', 'Passed'],
  ['failed', 'Failed'],
] as const;

function TestCaseComparison({ testCases }: { testCases: TestCaseDetail[] }) {
  const [filter, setFilter] = useState<typeof TEST_CASE_FILTERS[number][0]>('all');
  const passedCount = testCases.filter(tc => tc.passed).length;
  const visibleCases = testCases
    .map((tc, index) => ({ tc, index }))
    .filter(({ tc }) => filter === 'all' || Boolean(tc.passed) === (filter === 'passed'));

  return (
    <section className="card" aria-label="Test cases">
      <div className="p-4 border-b border-surface-800 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-display font-semibold">Test Cases</h2>
        <div className="flex flex-wrap items-center gap-3">
          <div role="group" aria-label="Filter test cases" className="flex items-center gap-1 rounded-lg border border-surface-800 p-1">
            {TEST_CASE_FILTERS.map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={filter === value}
                onClick={() => setFilter(value)}
                className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${filter === value
                  ? 'bg-surface-800 text-surface-100'
                  : 'text-surface-400 hover:bg-surface-800/50 hover:text-surface-200'}`}
              >
                {label}
              </button>
            ))}
          </div>
          <span className={`badge ${passedCount === testCases.length ? 'badge-success' : 'badge-error'}`}>
            {passedCount}/{testCases.length} passed
          </span>
        </div>
      </div>
      {visibleCases.map(({ tc, index }) => (
        <TestCaseRow key={index} tc={tc} defaultOpen={!tc.passed} />
      ))}
      {visibleCases.length === 0 && (
        <p role="status" className="p-4 text-sm text-surface-500">
          {filter === 'all' ? 'No test cases.' : `No ${filter} test cases.`}
        </p>
      )}
    </section>
  );
}

function ResultErrorDisplay({ errorMessage }: { errorMessage: string }) {
  return (
    <section className="card" aria-label="Error details">
      <div className="p-4 border-b border-surface-800 flex items-center gap-2">
        <AlertCircle className="w-5 h-5 text-yellow-500" />
        <h2 className="font-display font-semibold">Error details</h2>
      </div>
      <div className="p-4 bg-red-500/5">
        <pre className="result-value max-h-80 overflow-auto text-sm text-red-300 font-mono">
          {errorMessage}
        </pre>
      </div>
    </section>
  );
}

function PromptSection({ prompt, rawPrompt, decision }: { prompt: string; rawPrompt: string | null; decision: DecisionPrompt | null }) {
  const [promptTab, setPromptTab] = useState<'problem' | 'raw'>('problem');
  const [copyStatus, setCopyStatus] = useState<'idle' | 'copying' | 'copied' | 'error'>('idle');

  useEffect(() => {
    if (copyStatus !== 'copied') return;
    const timer = setTimeout(() => setCopyStatus('idle'), 2000);
    return () => clearTimeout(timer);
  }, [copyStatus]);

  async function copyFullPrompt() {
    if (!rawPrompt) return;
    setCopyStatus('copying');
    try {
      await navigator.clipboard.writeText(rawPrompt);
      setCopyStatus('copied');
    } catch {
      setCopyStatus('error');
    }
  }

  return (
    <details className="card group/prompt" open>
      <summary className="p-4 border-b border-surface-800 cursor-pointer hover:bg-surface-800/50 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <ChevronRight className="h-4 w-4 transition-transform group-open/prompt:rotate-90" />
          <h2 className="font-display font-semibold">Prompt</h2>
        </div>
        <button
          type="button"
          onClick={event => {
            event.preventDefault();
            event.stopPropagation();
            void copyFullPrompt();
          }}
          disabled={!rawPrompt || copyStatus === 'copying'}
          className="inline-flex items-center gap-2 rounded-lg border border-surface-700 bg-surface-800 px-3 py-1.5 text-xs font-medium text-surface-200 transition-colors hover:bg-surface-700 disabled:cursor-not-allowed disabled:opacity-50"
          title={rawPrompt
            ? decision ? 'Copy the saved decision question and evidence' : 'Copy the saved system and user prompts, including all test inputs'
            : 'Full prompt was not saved for this result'}
          aria-live="polite"
        >
          {copyStatus === 'copied' ? <CheckCircle className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
          {copyStatus === 'copied' ? 'Copied'
            : copyStatus === 'copying' ? 'Copying...'
              : copyStatus === 'error' ? 'Copy failed (retry)'
                : 'Copy full prompt'}
        </button>
      </summary>

      {copyStatus === 'error' && (
        <p role="status" className="px-4 pt-3 text-sm text-red-300">
          Copy failed. Open Raw Prompt below to copy the text manually.
        </p>
      )}

      {rawPrompt && (
        <div className="px-4 pt-3 border-b border-surface-800 flex gap-1">
          <button
            onClick={(e) => { e.preventDefault(); setPromptTab('problem'); }}
            className={`px-3 py-1.5 text-xs rounded-t transition-colors ${promptTab === 'problem'
              ? 'bg-surface-700 text-surface-100 font-medium'
              : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
              }`}
          >
            {decision ? 'Question & evidence' : 'Problem'}
          </button>
          <button
            onClick={(e) => { e.preventDefault(); setPromptTab('raw'); }}
            className={`px-3 py-1.5 text-xs rounded-t transition-colors ${promptTab === 'raw'
              ? 'bg-surface-700 text-surface-100 font-medium'
              : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
              }`}
          >
            Raw Prompt
          </button>
        </div>
      )}

      <div className={`p-4 text-sm ${decision ? '' : 'prose prose-invert max-w-none'}`}>
        {promptTab === 'raw' && rawPrompt ? (
          <pre className="whitespace-pre-wrap text-surface-300 text-xs font-mono bg-surface-900 p-4 rounded-lg border border-surface-700 overflow-x-auto">
            {decision ? prettyJson(rawPrompt) : rawPrompt}
          </pre>
        ) : decision ? (
          <DecisionPromptContent prompt={decision} />
        ) : (
          <ReactMarkdown
            remarkPlugins={[remarkGfm, remarkBreaks]}
            components={{
              // Render --- as a styled divider instead of a heavy horizontal rule
              hr: () => (
                <div className="my-3 flex items-center gap-2">
                  <div className="flex-1 border-t border-dashed border-surface-600"></div>
                  <span className="text-surface-500 text-xs">---</span>
                  <div className="flex-1 border-t border-dashed border-surface-600"></div>
                </div>
              ),
            }}
          >
            {prompt}
          </ReactMarkdown>
        )}
      </div>
    </details>
  );
}

function RawInputOutputSection({ rawPrompt, rawResponse }: { rawPrompt: string; rawResponse: string }) {
  const [activeTab, setActiveTab] = useState<'input' | 'output'>('input');

  return (
    <details className="card">
      <summary className="p-4 border-b border-surface-800 cursor-pointer hover:bg-surface-800/50">
        <h2 className="font-display font-semibold inline">Raw Input/Output</h2>
        <span className="ml-2 text-xs text-surface-500">(Debug view)</span>
      </summary>

      {/* Tab switcher */}
      <div className="px-4 pt-3 border-b border-surface-800 flex gap-1">
        <button
          onClick={(e) => { e.preventDefault(); setActiveTab('input'); }}
          className={`px-3 py-1.5 text-xs rounded-t transition-colors ${activeTab === 'input'
            ? 'bg-surface-700 text-surface-100 font-medium'
            : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
            }`}
        >
          Raw Input (Prompt Sent)
        </button>
        <button
          onClick={(e) => { e.preventDefault(); setActiveTab('output'); }}
          className={`px-3 py-1.5 text-xs rounded-t transition-colors ${activeTab === 'output'
            ? 'bg-surface-700 text-surface-100 font-medium'
            : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
            }`}
        >
          Raw Output (Model Response)
        </button>
      </div>

      <div className="p-4">
        <pre className="whitespace-pre-wrap text-surface-300 text-xs font-mono bg-surface-900 p-4 rounded-lg border border-surface-700 overflow-x-auto max-h-96 overflow-y-auto">
          {activeTab === 'input' ? rawPrompt : rawResponse || '(no response)'}
        </pre>
      </div>
    </details>
  );
}
export default function ResultDetailPage() {
  const { suite } = useSuite();
  const { runId, resultId } = useParams();
  const queryClient = useQueryClient();
  const [isUpdating, setIsUpdating] = useState(false);

  const { data: result, isLoading } = useQuery({
    queryKey: ['result', runId, resultId, suite],
    queryFn: () => api.getResultBySlug(runId!, resultId!, suite),
    enabled: !!runId && !!resultId,
  });

  // Fetch run data to get model name
  const { data: run } = useQuery({
    queryKey: ['run', runId, suite],
    queryFn: () => api.getRun(runId!, suite),
    enabled: !!runId,
  });

  // Handler to mark result as correct/incorrect
  const handleMarkAs = async (passed: boolean) => {
    if (!resultId || isUpdating) return;

    setIsUpdating(true);
    try {
      await api.updateResult(runId!, resultId!, passed, undefined, suite);

      // Invalidate related queries to refresh data
      queryClient.invalidateQueries({ queryKey: ['result', runId, resultId, suite] });
      queryClient.invalidateQueries({ queryKey: ['run', runId] });
      queryClient.invalidateQueries({ queryKey: ['runResults', runId] });
      queryClient.invalidateQueries({ queryKey: ['runs'] });
      queryClient.invalidateQueries({ queryKey: ['ranking'] });
    } catch (error) {
      console.error('Failed to update result:', error);
      alert('Failed to update result. Please try again.');
    } finally {
      setIsUpdating(false);
    }
  };

  const parsedMeta = useMemo(() => {
    let testCaseDetails: TestCaseDetail[] | null = null;
    let qaRawPrompt: string | null = null;
    let qaRawResponse: string | null = null;
    let providerResponse: Record<string, unknown> | null = null;
    let decisionMetricsValue: unknown = null;
    let decisionRationale: string | null = null;
    let datadogQueryExecution: DatadogQueryExecution | null = null;
    if (result?.metadata) {
      try {
        const parsed = JSON.parse(result.metadata);
        if (Array.isArray(parsed)) {
          testCaseDetails = parsed;
        } else if (typeof parsed === 'object' && parsed !== null) {
          if (parsed.test_case_details_list && Array.isArray(parsed.test_case_details_list)) {
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            testCaseDetails = parsed.test_case_details_list.map((tc: any) => ({
              name: tc.case_name || tc.name || 'Test Case',
              input: tc.input,
              expected: tc.expected,
              all_expected: tc.all_expected,
              actual: tc.actual,
              passed: tc.passed,
              score: tc.score !== undefined ? tc.score : (tc.passed ? 1 : 0),
              error: tc.error,
              stdout: tc.stdout,
              changed_files: tc.changed_files,
              judge_details: tc.judge_details
            }));
          }
          if (typeof parsed.raw_prompt === 'string' && parsed.raw_prompt.trim()) qaRawPrompt = parsed.raw_prompt;
          if (typeof parsed.raw_response === 'string') qaRawResponse = parsed.raw_response;
          if (parsed.provider_response && typeof parsed.provider_response === 'object') {
            providerResponse = parsed.provider_response;
          }
          decisionMetricsValue = parsed.decision_metrics;
          if (typeof parsed.rationale === 'string') decisionRationale = parsed.rationale;
          if (parsed.datadog_query_execution) {
            datadogQueryExecution = parsed.datadog_query_execution;
          }
        }
      } catch {
        // Metadata is not JSON
      }
    }
    return {
      testCaseDetails,
      qaRawPrompt,
      qaRawResponse,
      providerResponse,
      decisionMetricsValue,
      decisionRationale,
      datadogQueryExecution,
    };
  }, [result?.metadata]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-surface-400">Loading result...</div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="card p-6 text-center">
        <p className="text-red-400">Result not found in {suite.toUpperCase()}.</p>
        <Link to="/runs" className="mt-3 inline-block text-brand-400">View {suite.toUpperCase()} runs</Link>
      </div>
    );
  }

  const {
    testCaseDetails,
    qaRawPrompt,
    qaRawResponse,
    providerResponse,
    decisionMetricsValue,
    decisionRationale,
    datadogQueryExecution,
  } = parsedMeta;

  const decisionPrompt = result.problem_type === 'decision' ? parseDecisionPrompt(result.prompt) : null;
  const decisionMetrics = decisionPrompt ? parseDecisionMetrics(decisionMetricsValue, decisionPrompt) : null;

  const resultFailureReason = failureReason({
    passed: result.passed,
    response: result.response,
    errorMessage: result.error_message,
    metadata: result.metadata,
    outputTokens: result.output_tokens ?? result.completion_tokens,
    executionTime: result.execution_time,
  });

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <Link to={`/runs/${runId}`} className="flex items-center gap-2 text-surface-400 hover:text-surface-200 mb-2">
          <ArrowLeft className="w-4 h-4" />
          Back to run
        </Link>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start">
          <div className="flex min-w-0 flex-1 items-start gap-3">
            {result.passed ? (
              <CheckCircle className="h-8 w-8 shrink-0 text-green-500" />
            ) : (
              <XCircle className="h-8 w-8 shrink-0 text-red-500" />
            )}
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-3">
                <h1 className="break-words font-display text-2xl font-bold">{displayProblemName(result.problem_name)}</h1>
                {run && (
                  <>
                    <span className="rounded-full border border-brand-500/30 bg-brand-500/15 px-3 py-1 text-sm font-medium text-brand-300">
                      {displayModelName(run.model_name)}
                    </span>
                    <ModelVariantBadge
                      modelName={run.model_name}
                      metadata={run.metadata}
                    />
                  </>
                )}
                <FailureReasonChip reason={resultFailureReason} />
              </div>
              <p className="text-sm text-surface-400">
                {result.problem_type} / {result.category}
              </p>
            </div>
          </div>

          {suite === 'v1' && (
            <div className="flex shrink-0 items-center gap-2 sm:pt-0.5">
              {result.passed ? (
                <button
                  onClick={() => handleMarkAs(false)}
                  disabled={isUpdating}
                  className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg
                             bg-red-500/10 border border-red-500/30 text-red-400
                             hover:bg-red-500/20 hover:border-red-500/50
                             disabled:opacity-50 disabled:cursor-not-allowed
                             transition-all"
                  title="Mark this answer as incorrect and recalculate run score"
                >
                  <Edit3 className="w-4 h-4" />
                  {isUpdating ? 'Updating...' : 'Mark as Incorrect'}
                </button>
              ) : (
                <button
                  onClick={() => handleMarkAs(true)}
                  disabled={isUpdating}
                  className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg
                             bg-green-500/10 border border-green-500/30 text-green-400
                             hover:bg-green-500/20 hover:border-green-500/50
                             disabled:opacity-50 disabled:cursor-not-allowed
                             transition-all"
                  title="Mark this answer as correct and recalculate run score"
                >
                  <Edit3 className="w-4 h-4" />
                  {isUpdating ? 'Updating...' : 'Mark as Correct'}
                </button>
          )}
          </div>
          )}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="card p-4">
          <div className="text-surface-400 text-sm">Score</div>
          <div className={`text-2xl font-bold ${normalizedScoreTextClass(result.score)}`}>
            {(result.score * 100).toFixed(0)}%
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-surface-400 text-sm">
            <Clock className="w-4 h-4" />
            Time
          </div>
          <div className="text-2xl font-bold">{result.execution_time?.toFixed(2)}s</div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-surface-400 text-sm">
            <Cpu className="w-4 h-4" />
            Tokens
          </div>
          <div className="text-2xl font-bold">
            <TokenCount
              totalTokens={result.total_tokens}
              inputTokens={result.input_tokens}
              cachedInputTokens={result.cached_input_tokens}
              outputTokens={result.output_tokens}
              reasoningTokens={result.reasoning_tokens}
              detailsAvailable={result.token_details_available}
            />
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-surface-400 text-sm">
            <DollarSign className="w-4 h-4" />
            Cost
          </div>
          <div className="text-2xl font-bold">
            {result.cost >= 0 ? `$${result.cost.toFixed(6)}` : '—'}
          </div>
        </div>
      </div>

      {result.error_message && (
        <ResultErrorDisplay errorMessage={result.error_message} />
      )}

      {decisionPrompt && decisionMetrics && (
        <DecisionAnswerSection prompt={decisionPrompt} metrics={decisionMetrics} rationale={decisionRationale} />
      )}

      {providerResponse && !decisionPrompt && (
        <details className="card" open={!result.passed}>
          <summary className="p-4 border-b border-surface-800 cursor-pointer hover:bg-surface-800/50">
            <h2 className="font-display font-semibold inline">Provider Response</h2>
          </summary>
          <div className="p-4">
            <pre className="code-block whitespace-pre-wrap">{JSON.stringify(providerResponse, null, 2)}</pre>
          </div>
        </details>
      )}

      <PromptSection
        key={`${runId}/${resultId}`}
        prompt={result.prompt}
        rawPrompt={qaRawPrompt ?? (decisionPrompt ? result.prompt : null)}
        decision={decisionPrompt}
      />

      {/* Test Case Comparison (structured data from metadata) */}
      {testCaseDetails && testCaseDetails.length > 0 && (
        <TestCaseComparison testCases={testCaseDetails} />
      )}

      {datadogQueryExecution && (
        <DatadogQueryExecutionSection execution={datadogQueryExecution} />
      )}

      {/* Raw Input/Output Section for QA problems (debug view) */}
      {qaRawPrompt && qaRawResponse !== null && (
        <RawInputOutputSection rawPrompt={qaRawPrompt} rawResponse={qaRawResponse} />
      )}

      {/* Full Response */}
      <details className="card" open={!decisionMetrics}>
        <summary className="p-4 border-b border-surface-800 cursor-pointer hover:bg-surface-800/50">
          <h2 className="font-display font-semibold inline">{decisionPrompt ? 'Raw Model Response' : 'Full Model Response'}</h2>
        </summary>
        <div className="p-4">
          {result.response ? (
            result.problem_type === 'coding' ? (
              <div className="rounded-lg overflow-hidden border border-surface-700">
                <PythonCodeBlock
                  theme="vscDarkPlus"
                  customStyle={{ margin: 0, padding: '1.5rem', background: '#1e1e1e' }}
                  showLineNumbers
                  wrapLines
                >
                  {result.response.replace(/^```[a-z]*\s*\n?/i, '').replace(/```\s*$/, '')}
                </PythonCodeBlock>
              </div>
            ) : (
              <pre className="code-block whitespace-pre-wrap">{decisionPrompt ? prettyJson(result.response) : result.response}</pre>
            )
          ) : (
            <p className="text-surface-500 italic">{noResponsePlaceholder(resultFailureReason)}</p>
          )}
        </div>
      </details>

      {/* Expected (only show if no test case details) */}
      {!testCaseDetails && !datadogQueryExecution && !decisionMetrics && (
        <details className="card" open>
          <summary className="p-4 border-b border-surface-800 cursor-pointer hover:bg-surface-800/50">
            <h2 className="font-display font-semibold inline">Expected Output</h2>
          </summary>
          <div className="p-4">
            <pre className="code-block whitespace-pre-wrap">{result.expected}</pre>
          </div>
        </details>
      )}
    </div>
  );
}
