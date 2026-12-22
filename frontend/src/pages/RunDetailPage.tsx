import { displayProblemName } from '../problemNames';
import { useQuery } from '@tanstack/react-query';
import { useParams } from 'react-router-dom';
import { SuiteLink as Link } from '../components/SuiteLink';
import { useSuite } from '../useSuite';
import { ArrowLeft, CheckCircle, XCircle, Cpu, DollarSign, ChevronDown, ChevronRight } from 'lucide-react';
import { useState, useMemo } from 'react';
import { api } from '../api';
import type { Result, CategoryStats } from '../api';
import { ModelVariantBadge } from '../components/ModelVariantBadge';
import { RunCompletionBadge } from '../components/RunCompletionBadge';
import { compositionFromMetadata, displayModelName, modelHoverTitle } from '../components/modelVariant';
import {
  normalizedScoreTextClass,
  scoreFillClass,
  scoreTextClass,
} from '../components/scoreTone';
import { TokenCount } from '../components/TokenCount';
import { FailureReasonChip } from '../components/FailureReasonChip';
import { failureReason, isInfrastructureFailure, type FailureReason } from '../components/failureReason';

function diagnosticFailure(result: Result): FailureReason | null {
  const reason = failureReason({
    passed: result.passed,
    response: result.response,
    errorMessage: result.error_message,
    metadata: result.metadata,
    outputTokens: result.output_tokens ?? result.completion_tokens,
    executionTime: result.execution_time,
  });
  return isInfrastructureFailure(reason) || reason?.kind === 'output_limit' ? reason : null;
}

function ScoreBar({ score }: { score: number }) {
  return (
    <div className="w-full h-1.5 bg-surface-700 rounded-full overflow-hidden">
      <div className={`h-full ${scoreFillClass(score)} rounded-full transition-all`} style={{ width: `${score}%` }} />
    </div>
  );
}

function ResultRow({ result }: { result: Result }) {
  return (
    <tr className="hover:bg-surface-800/50 transition-colors group">
      <td className="table-cell">
        {result.passed ? (
          <CheckCircle className="w-5 h-5 text-green-500" />
        ) : (
          <XCircle className="w-5 h-5 text-red-500" />
        )}
      </td>
      <td className="table-cell min-w-[20rem] whitespace-normal">
        <Link
          to={`/runs/${result.run_slug}/results/${result.slug}`}
          className="font-medium hover:text-brand-400 transition-colors"
        >
          {displayProblemName(result.problem_name)}
        </Link>
        <div className="text-xs text-surface-500 mt-0.5">
          {result.problem_type} / {result.category}
        </div>
      </td>
      <td className="table-cell">
        <span className={`font-mono ${normalizedScoreTextClass(result.score)}`}>
          {(result.score * 100).toFixed(0)}%
        </span>
      </td>
      <td className="table-cell font-mono text-surface-400 text-xs">
        {result.execution_time?.toFixed(2)}s
      </td>
      <td className="table-cell font-mono text-surface-400 text-xs">
        <TokenCount
          totalTokens={result.total_tokens}
          inputTokens={result.input_tokens}
          cachedInputTokens={result.cached_input_tokens}
          outputTokens={result.output_tokens}
          reasoningTokens={result.reasoning_tokens}
          detailsAvailable={result.token_details_available}
        />
      </td>
      <td className="table-cell">
        {!result.passed && (
          <div className="flex max-w-md flex-col items-start gap-1">
            <FailureReasonChip reason={diagnosticFailure(result)} />
            {result.error_message && (
              <span className="line-clamp-2 max-w-md whitespace-normal text-xs text-red-400" title={result.error_message}>
                {result.error_message}
              </span>
            )}
          </div>
        )}
      </td>
    </tr>
  );
}

function CategoryBreakdown({ categories, results }: { categories: CategoryStats[]; results: Result[] }) {
  const [expandedTypes, setExpandedTypes] = useState<Set<string>>(new Set());
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set());

  const safeResults = useMemo(() => results || [], [results]);

  // Group categories by problem type
  const byType = useMemo(() => {
    return categories.reduce((acc, cat) => {
      if (!acc[cat.problem_type]) acc[cat.problem_type] = [];
      acc[cat.problem_type].push(cat);
      return acc;
    }, {} as Record<string, CategoryStats[]>);
  }, [categories]);

  // Calculate type totals
  // Compute weighted scores from results for each type
  const weightedByType = useMemo(() => {
    const byT: Record<string, { weightedScore: number; totalWeight: number }> = {};
    safeResults.forEach(r => {
      const t = r.problem_type;
      if (!byT[t]) byT[t] = { weightedScore: 0, totalWeight: 0 };
      byT[t].weightedScore += r.score * (r.weight || 1);
      byT[t].totalWeight += (r.weight || 1);
    });
    return byT;
  }, [safeResults]);

  // Compute weighted scores per category
  const weightedByCat = useMemo(() => {
    const byC: Record<string, { weightedScore: number; totalWeight: number }> = {};
    safeResults.forEach(r => {
      const key = `${r.problem_type}:${r.category}`;
      if (!byC[key]) byC[key] = { weightedScore: 0, totalWeight: 0 };
      byC[key].weightedScore += r.score * (r.weight || 1);
      byC[key].totalWeight += (r.weight || 1);
    });
    return byC;
  }, [safeResults]);

  const typeTotals = useMemo(() => {
    return Object.entries(byType).map(([type, cats]) => {
      const w = weightedByType[type] || { weightedScore: 0, totalWeight: 1 };
      const avgScore = (w.weightedScore / w.totalWeight) * 100;
      return {
        type,
        total: cats.reduce((a, c) => a + c.total, 0),
        passed: cats.reduce((a, c) => a + c.passed, 0),
        avgScore,
        weightedScore: w.weightedScore,
        totalWeight: w.totalWeight,
        categories: cats.sort((a, b) => b.avg_score - a.avg_score),
      };
    }).sort((a, b) => b.avgScore - a.avgScore);
  }, [byType, weightedByType]);

  // Group results by category
  const resultsByCategory = useMemo(() => {
    const grouped: Record<string, { all: Result[]; failed: Result[]; passed: Result[] }> = {};
    safeResults.forEach(result => {
      const key = `${result.problem_type}:${result.category}`;
      if (!grouped[key]) {
        grouped[key] = { all: [], failed: [], passed: [] };
      }
      grouped[key].all.push(result);
      if (result.passed) {
        grouped[key].passed.push(result);
      } else {
        grouped[key].failed.push(result);
      }
    });
    return grouped;
  }, [safeResults]);

  const toggleType = (type: string) => {
    const next = new Set(expandedTypes);
    if (next.has(type)) next.delete(type);
    else next.add(type);
    setExpandedTypes(next);
  };

  const toggleCategory = (categoryKey: string) => {
    const next = new Set(expandedCategories);
    if (next.has(categoryKey)) next.delete(categoryKey);
    else next.add(categoryKey);
    setExpandedCategories(next);
  };

  return (
    <div className="card">
      <div className="p-4 border-b border-surface-800">
        <h2 className="font-display font-semibold">Performance by Category</h2>
        <p className="text-xs text-surface-500 mt-1">Click categories to see problems</p>
      </div>
      <div className="divide-y divide-surface-800">
        {typeTotals.map(({ type, avgScore, weightedScore, totalWeight, categories: cats }) => (
          <div key={type}>
            {/* Type Header */}
            <button
              onClick={() => toggleType(type)}
              className="w-full p-4 flex items-center gap-4 hover:bg-surface-800/50 transition-colors"
            >
              {expandedTypes.has(type) ? (
                <ChevronDown className="w-4 h-4 text-surface-500" />
              ) : (
                <ChevronRight className="w-4 h-4 text-surface-500" />
              )}
              <div className="flex-1 text-left">
                <div className="flex items-center gap-3">
                  <span className="font-medium uppercase text-sm">{type}</span>
                  <span className="text-surface-500 text-sm">{cats.length} categories</span>
                </div>
                <div className="mt-2">
                  <ScoreBar score={avgScore} />
                </div>
              </div>
              <div className="text-right">
                <div className={`text-xl font-bold ${scoreTextClass(avgScore)}`}>
                  {avgScore.toFixed(1)}%
                </div>
                <div className="text-surface-500 text-xs">{weightedScore.toFixed(1)}/{totalWeight.toFixed(1)} pts</div>
              </div>
            </button>

            {/* Expanded Categories */}
            {expandedTypes.has(type) && (
              <div className="bg-surface-950/50 border-t border-surface-800">
                {cats.map(cat => {
                  const categoryKey = `${cat.problem_type}:${cat.category}`;
                  const categoryData = resultsByCategory[categoryKey] || { all: [], failed: [], passed: [] };
                  const failedInCategory = categoryData.failed;
                  const passedInCategory = categoryData.passed;
                  const isExpanded = expandedCategories.has(categoryKey);

                  return (
                    <div key={cat.category} className="border-b border-surface-800/50 last:border-0">
                      {/* Category Header */}
                      <button
                        onClick={() => toggleCategory(categoryKey)}
                        className="w-full px-4 py-3 pl-12 flex items-center gap-4 hover:bg-surface-800/30 transition-colors"
                      >
                        {isExpanded ? (
                          <ChevronDown className="w-4 h-4 text-surface-500" />
                        ) : (
                          <ChevronRight className="w-4 h-4 text-surface-500" />
                        )}
                        <div className="flex-1 text-left">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-medium">{cat.category}</span>
                            {failedInCategory.length > 0 && (
                              <span className="text-xs text-red-400">({failedInCategory.length} failed)</span>
                            )}
                          </div>
                          <div className="mt-1.5 w-48">
                            {(() => {
                              const catKey = `${cat.problem_type}:${cat.category}`;
                              const wCat = weightedByCat[catKey];
                              const catWeightedScore = wCat ? (wCat.weightedScore / wCat.totalWeight) * 100 : cat.avg_score;
                              return <ScoreBar score={catWeightedScore} />;
                            })()}
                          </div>
                        </div>
                        <div className="text-right">
                          {(() => {
                            const catKey = `${cat.problem_type}:${cat.category}`;
                            const wCat = weightedByCat[catKey];
                            const catWeightedScore = wCat ? (wCat.weightedScore / wCat.totalWeight) * 100 : cat.avg_score;
                            return (
                              <>
                                <div className={`font-mono font-medium ${scoreTextClass(catWeightedScore)}`}>
                                  {catWeightedScore.toFixed(1)}%
                                </div>
                                <div className="text-surface-500 text-xs">{wCat ? `${wCat.weightedScore.toFixed(1)}/${wCat.totalWeight.toFixed(1)} pts` : `${cat.passed}/${cat.total}`}</div>
                              </>
                            );
                          })()}
                        </div>
                      </button>

                      {/* Expanded Problems */}
                      {isExpanded && categoryData.all.length > 0 && (
                        <div className="bg-surface-900/30 pl-20 pr-4 py-2">
                          {/* Failed Problems First */}
                          {failedInCategory.length > 0 && (
                            <div className="mb-3">
                              <div className="text-xs font-semibold text-red-400 mb-2">
                                Failed ({failedInCategory.length})
                              </div>
                              <div className="space-y-1">
                                {failedInCategory.map(result => (
                                  <Link
                                    key={result.id}
                                    to={`/runs/${result.run_slug}/results/${result.slug}`}
                                    className="block px-3 py-2 rounded hover:bg-surface-800/50 transition-colors group"
                                  >
                                    <div className="flex items-center justify-between">
                                      <div className="flex items-center gap-2">
                                        <XCircle className="w-4 h-4 text-red-500" />
                                        <span className="text-sm group-hover:text-brand-400 transition-colors">
                                          {displayProblemName(result.problem_name)}
                                        </span>
                                      </div>
                                      <span className={`text-xs font-mono ${normalizedScoreTextClass(result.score)}`}>
                                        {(result.score * 100).toFixed(0)}%
                                      </span>
                                    </div>
                                  </Link>
                                ))}
                              </div>
                            </div>
                          )}

                          {/* Passed Problems */}
                          {passedInCategory.length > 0 && (
                            <div>
                              <div className="text-xs font-semibold text-green-400 mb-2">
                                Passed ({passedInCategory.length})
                              </div>
                              <div className="space-y-1">
                                {passedInCategory.map(result => (
                                  <Link
                                    key={result.id}
                                    to={`/runs/${result.run_slug}/results/${result.slug}`}
                                    className="block px-3 py-2 rounded hover:bg-surface-800/50 transition-colors group"
                                  >
                                    <div className="flex items-center justify-between">
                                      <div className="flex items-center gap-2">
                                        <CheckCircle className="w-4 h-4 text-green-500" />
                                        <span className="text-sm group-hover:text-brand-400 transition-colors">
                                          {displayProblemName(result.problem_name)}
                                        </span>
                                      </div>
                                      <span className={`text-xs font-mono ${normalizedScoreTextClass(result.score)}`}>
                                        {(result.score * 100).toFixed(0)}%
                                      </span>
                                    </div>
                                  </Link>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function RunDetailPage() {
  const { suite } = useSuite();
  const { runId } = useParams();
  const [showPassed, setShowPassed] = useState(false);

  const { data: run, isLoading: runLoading } = useQuery({
    queryKey: ['run', runId, suite],
    queryFn: () => api.getRun(runId!, suite),
    enabled: !!runId,
  });

  const { data: results, isLoading: resultsLoading } = useQuery({
    queryKey: ['runResults', runId, suite],
    queryFn: () => api.getRunResultsSummary(runId!, suite),
    enabled: !!runId,
  });

  const { data: categories } = useQuery({
    queryKey: ['runCategories', runId, suite],
    queryFn: () => api.getRunCategories(runId!, suite),
    enabled: !!runId,
  });

  const { passedResults, failedResults } = useMemo(() => {
    const passed: Result[] = [];
    const failed: Result[] = [];
    for (const r of results ?? []) {
      if (r.passed) passed.push(r);
      else failed.push(r);
    }
    return { passedResults: passed, failedResults: failed };
  }, [results]);

  if (runLoading || resultsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-surface-400">Loading run details...</div>
      </div>
    );
  }

  if (!run) {
    return (
      <div className="card p-6 text-center">
        <p className="text-red-400">Run not found in {suite.toUpperCase()}.</p>
        <Link to="/runs" className="mt-3 inline-block text-brand-400">View {suite.toUpperCase()} runs</Link>
      </div>
    );
  }

  const needsRetry = Math.max(run.incomplete_problem_count - run.output_limited_problem_count, 0);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link to="/runs" className="flex items-center gap-2 text-surface-400 hover:text-surface-200 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to runs
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <h1
              className="font-display text-2xl font-bold break-words"
              title={modelHoverTitle(run.model_name, compositionFromMetadata(run.metadata))}
            >
              {displayModelName(run.model_name)}
            </h1>
            <ModelVariantBadge
              modelName={run.model_name}
              metadata={run.metadata}
            />
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <RunCompletionBadge
              isComplete={run.is_complete}
              recorded={run.total_problems}
              expected={run.expected_problem_count}
              incomplete={run.incomplete_problem_count}
              outputLimited={run.output_limited_problem_count}
            />
          </div>
          <p className="text-surface-400 text-sm mt-1">
            {run.slug} / {new Date(run.started_at).toLocaleString()}
          </p>
        </div>
        <div className={`text-3xl font-bold sm:text-4xl ${scoreTextClass(run.score)}`}>
          {run.score?.toFixed(1)}%
          {suite === 'decisions_v1' && <div className="text-sm font-normal text-surface-400">50% label accuracy + 50% probability quality</div>}
        </div>
      </div>

      {run.is_stale && (
        <div className="stale-warning px-4 py-3 text-sm">
          {run.benchmark_version === 'retired'
            ? 'This model is retired. Its historical score remains available in this suite.'
            : 'This historical score uses an older problem set. Rerun this model before comparing current scores.'}
        </div>
      )}
      {!run.is_stale && !run.is_complete && (
        <div className="stale-warning px-4 py-3 text-sm">
          Partial run: {run.total_problems}/{run.expected_problem_count} questions recorded.
          {needsRetry > 0 && ` ${needsRetry} ${needsRetry === 1 ? 'needs' : 'need'} retry.`}
          {run.output_limited_problem_count > 0 && ` ${run.output_limited_problem_count} response${run.output_limited_problem_count === 1 ? '' : 's'} reached the output limit and ${run.output_limited_problem_count === 1 ? 'was' : 'were'} scored.`}
          {' '}The score includes recorded results and may change after retries.
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <div className="card p-4">
          <div className="text-surface-400 text-sm">Problems</div>
          <div className="text-2xl font-bold">
            {run.total_problems}/{run.expected_problem_count}
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-green-400 text-sm">
            <CheckCircle className="w-4 h-4" />
            Passed
          </div>
          <div className="text-2xl font-bold text-green-400">{run.total_passed}</div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-red-400 text-sm">
            <XCircle className="w-4 h-4" />
            Failed
          </div>
          <div className="text-2xl font-bold text-red-400">{run.total_failed}</div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-surface-400 text-sm">
            <DollarSign className="w-4 h-4" />
            Cost
          </div>
          <div className="text-2xl font-bold">
            {run.total_cost >= 0 ? `$${run.total_cost.toFixed(4)}` : '—'}
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-1 text-surface-400 text-sm">
            <Cpu className="w-4 h-4" />
            Tokens (active)
          </div>
          <div className="text-2xl font-bold">
            <TokenCount
              totalTokens={run.total_tokens}
              inputTokens={run.total_input_tokens}
              cachedInputTokens={run.total_cached_input_tokens}
              outputTokens={run.total_output_tokens}
              reasoningTokens={run.total_reasoning_tokens}
              detailsAvailable={run.token_details_available}
              detailsComplete={run.token_details_complete}
            />
          </div>
        </div>
      </div>

      {/* Category Breakdown */}
      {categories && categories.length > 0 && results && (
        <CategoryBreakdown categories={categories} results={results} />
      )}

      {/* Failed Results */}
      {failedResults.length > 0 && (
        <div className="card overflow-hidden">
          <div className="p-4 border-b border-surface-800">
            <h2 className="font-display font-semibold text-red-400">
              Failed Problems ({failedResults.length})
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px]">
              <thead>
                <tr className="border-b border-surface-800">
                  <th className="table-header table-cell w-12"></th>
                  <th className="table-header table-cell">Problem</th>
                  <th className="table-header table-cell">Score</th>
                  <th className="table-header table-cell">Time</th>
                  <th className="table-header table-cell">Tokens</th>
                  <th className="table-header table-cell">Error</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-800">
                {failedResults.map(result => (
                  <ResultRow key={result.id} result={result} />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Passed Results - Collapsible */}
      {passedResults.length > 0 && (
        <div className="card overflow-hidden">
          <button
            onClick={() => setShowPassed(!showPassed)}
            className="w-full p-4 border-b border-surface-800 flex items-center gap-2 hover:bg-surface-800/50 transition-colors"
          >
            {showPassed ? (
              <ChevronDown className="w-4 h-4 text-surface-500" />
            ) : (
              <ChevronRight className="w-4 h-4 text-surface-500" />
            )}
            <h2 className="font-display font-semibold text-green-400 flex-1 text-left">
              Passed Problems ({passedResults.length})
            </h2>
            <span className="text-xs text-surface-500">
              {showPassed ? 'Click to hide' : 'Click to show'}
            </span>
          </button>
          {showPassed && (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[900px]">
                <thead>
                  <tr className="border-b border-surface-800">
                    <th className="table-header table-cell w-12"></th>
                    <th className="table-header table-cell">Problem</th>
                    <th className="table-header table-cell">Score</th>
                    <th className="table-header table-cell">Time</th>
                    <th className="table-header table-cell">Tokens</th>
                    <th className="table-header table-cell"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-800">
                  {passedResults.map(result => (
                    <ResultRow key={result.id} result={result} />
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
