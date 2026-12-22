
import { memo, startTransition, useCallback, useDeferredValue, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { SuiteLink as Link } from '../components/SuiteLink';
import { useSuite } from '../useSuite';
import { Trophy, TrendingUp, DollarSign, Clock, AlertTriangle, Zap, BookOpen, Cpu, Search, X, ArrowDown, ArrowUp, ArrowUpDown, BarChart3 } from 'lucide-react';
import { api } from '../api';
import type { ModelRanking, SharedQuestionComparison } from '../api';
import type { BenchmarkSuiteId } from '../suiteSelection';
import { ModelVariantBadge } from '../components/ModelVariantBadge';
import { RunCompletionBadge } from '../components/RunCompletionBadge';
import { displayModelName, modelHoverTitle, modelNameAlias } from '../components/modelVariant';
import { RankingPlotModal } from '../components/RankingPlotModal';
import { scoreGradientClass, scoreTextClass } from '../components/scoreTone';
import { TokenCount } from '../components/TokenCount';
import { filterModels } from './rankingFilter';
import {
  DEFAULT_RANKING_SORT,
  defaultSortDirectionFor,
  sortRanking,
  type RankingSortKey,
  type RankingSortState,
} from './rankingSort';
import { costAdjustedScore, decisionScoreHelp, ADJUSTED_SCORE_HELP, DECISION_SCORE_HELP } from './rankingValue';
import { selectedModelsForPlot, setModelsSelected } from './rankingSelection';

const ACTIVE_ERRORS_HELP = 'Current active timeout and provider errors. Successful retries replace earlier failures.';

function ScoreBar({ score, maxScore = 100 }: { score: number; maxScore?: number }) {
  const percentage = (score / maxScore) * 100;

  return (
    <div className="score-bar w-28">
      <div
        className={`h-full rounded-full bg-gradient-to-r ${scoreGradientClass(score)}`}
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
}

function ErrorBadge({ rate }: { rate: number }) {
  if (rate <= 0) return <span title={ACTIVE_ERRORS_HELP} className="text-emerald-400 text-xs font-semibold">0%</span>;
  const color = rate > 10 ? 'text-rose-400' : rate > 3 ? 'text-amber-400' : 'text-emerald-400';
  return <span title={ACTIVE_ERRORS_HELP} className={`${color} text-xs font-semibold`}>{rate.toFixed(1)}%</span>;
}

function SpeedBadge({ tps }: { tps: number }) {
  if (tps <= 0) return <span className="text-surface-500 text-xs">—</span>;
  const color = tps >= 100 ? 'text-emerald-400' : tps >= 40 ? 'text-brand-400' : tps >= 15 ? 'text-amber-400' : 'text-rose-400';
  return <span className={`${color} font-mono text-xs font-semibold`}>{tps.toFixed(0)}</span>;
}

function formatAdjustedScore(model: ModelRanking): string {
  const value = costAdjustedScore(model);
  return value === null ? '—' : value.toFixed(1);
}

function SortIndicator({ active, direction }: { active: boolean; direction: 'asc' | 'desc' }) {
  if (!active) return <ArrowUpDown className="h-3 w-3 text-surface-600" />;
  return direction === 'asc'
    ? <ArrowUp className="h-3 w-3 text-brand-400" />
    : <ArrowDown className="h-3 w-3 text-brand-400" />;
}

function SortHeader({
  sortKey,
  sort,
  onSort,
  children,
  className = '',
  title,
}: {
  sortKey: RankingSortKey;
  sort: RankingSortState;
  onSort: (key: RankingSortKey) => void;
  children: ReactNode;
  className?: string;
  title?: string;
}) {
  const active = sort.key === sortKey;
  return (
    <th
      className={`table-header table-cell ${className}`}
      aria-sort={active ? (sort.direction === 'asc' ? 'ascending' : 'descending') : 'none'}
    >
      <button
        type="button"
        onClick={() => onSort(sortKey)}
        className="flex items-center gap-1.5 rounded-md transition-colors hover:text-brand-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-400/60"
        title={title}
      >
        {children}
        <SortIndicator active={active} direction={sort.direction} />
      </button>
    </th>
  );
}

function RankBadge({ rank }: { rank: number }) {
  return (
    <span className={`flex h-7 w-8 items-center justify-center font-mono text-sm font-semibold ${
      rank <= 3 ? 'text-amber-400' : 'text-surface-500'
    }`}>
      #{rank}
    </span>
  );
}

function getQuestionCount(model: ModelRanking, sharedCompleted: boolean): number {
  if (sharedCompleted) return model.question_count;
  return model.is_complete
    ? model.question_count || Math.round(model.avg_total_problems || 0)
    : model.expected_problem_count;
}

function getPassedCount(model: ModelRanking): number {
  return model.passed_count;
}

function formatPassedQuestions(model: ModelRanking, sharedCompleted: boolean): string {
  return `${getPassedCount(model)}/${getQuestionCount(model, sharedCompleted)}`;
}

function useSharedQuestions(models: ModelRanking[], suite: BenchmarkSuiteId, enabled: boolean) {
  const runIds = useMemo(
    () => [...new Set(models.map(model => model.latest_run_id))].sort((a, b) => a - b),
    [models],
  );
  return useQuery({
    queryKey: ['shared-completed-questions', suite, runIds],
    queryFn: () => api.getSharedQuestionComparison(runIds, suite),
    enabled: enabled && runIds.length > 0,
  });
}

function sharedRanking(models: ModelRanking[], comparison: SharedQuestionComparison | undefined): ModelRanking[] {
  if (!comparison?.question_count) return [];
  const summaries = new Map(comparison.models.map(model => [model.latest_run_id, model]));
  return models.flatMap(model => {
    const summary = summaries.get(model.latest_run_id);
    if (!summary) return [];
    return [{
      ...model, ...summary,
      question_count: comparison.question_count,
      avg_total_problems: comparison.question_count,
      max_score: summary.avg_score,
      min_score: summary.avg_score,
      avg_cost: summary.total_cost,
      error_rate: 0,
    }];
  }).sort((a, b) => b.avg_score - a.avg_score || a.model_name.localeCompare(b.model_name));
}

const RankingRow = memo(function RankingRow({
  model,
  rank,
  suite,
  isSelecting,
  isSelected,
  sharedCompleted,
  rankingHasScores,
  missedCount,
  onToggleSelect,
  onExclude,
}: {
  model: ModelRanking;
  rank: number;
  suite: BenchmarkSuiteId;
  isSelecting: boolean;
  isSelected: boolean;
  sharedCompleted: boolean;
  rankingHasScores: boolean;
  missedCount: number | undefined;
  onToggleSelect: (modelName: string, checked: boolean) => void;
  onExclude: (modelName: string) => void;
}) {
  const adjustedScore = suite !== 'decisions_v1' ? costAdjustedScore(model) : null;
  const formattedDate = useMemo(
    () => new Date(model.latest_run).toLocaleDateString(),
    [model.latest_run],
  );

  return (
    <tr className={`hover:bg-surface-800/30 transition-colors duration-150 group ${isSelecting && isSelected ? 'bg-brand-500/10' : ''}`}>
      {isSelecting && (
        <td className="table-cell">
          <input
            type="checkbox"
            value={model.model_name}
            aria-label={`Select ${modelNameAlias(model.model_name)}`}
            checked={isSelected}
            onChange={event => onToggleSelect(model.model_name, event.target.checked)}
            className="h-4 w-4 cursor-pointer accent-brand-500"
          />
        </td>
      )}
      <td className="table-cell">
        {sharedCompleted ? (
          rankingHasScores ? <RankBadge rank={rank} />
            : <span className="text-surface-500">—</span>
        ) : model.is_stale ? (
          <span className="text-xs font-semibold uppercase tracking-wide text-amber-400">stale</span>
        ) : !model.is_complete ? (
          <span className="text-xs font-semibold uppercase tracking-wide text-sky-400">partial</span>
        ) : (
          <RankBadge rank={rank} />
        )}
      </td>
      <td className="table-cell min-w-[22rem]">
        <div className="flex flex-col items-start gap-1.5 min-w-0">
          <div className="flex flex-wrap items-center gap-1.5">
            <Link
              to={`/runs/${model.latest_run_slug}`}
              className="font-medium hover:text-brand-400 transition-colors whitespace-normal break-words"
              title={modelHoverTitle(model.model_name, model.composition)}
            >
              {displayModelName(model.model_name)}
            </Link>
            <ModelVariantBadge
              modelName={model.model_name}
              reasoningEffort={model.reasoning_effort}
            />
            {sharedCompleted && missedCount !== undefined && (
              <span className="text-xs tabular-nums text-surface-400"
                title="Questions in this comparison with no completed, uncapped response from this model">
                {missedCount} missed
              </span>
            )}
            {sharedCompleted && <button type="button"
              onClick={() => onExclude(model.model_name)}
              aria-label={`Exclude ${modelNameAlias(model.model_name)}`}
              title="Exclude from shared comparison"
              className="rounded p-1 text-surface-500 hover:bg-surface-800 hover:text-surface-100 focus-visible:outline-2 focus-visible:outline-brand-400">
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>}
          </div>
          {sharedCompleted ? model.is_stale && (
            <span className="text-xs font-semibold uppercase tracking-wide text-amber-400">stale</span>
          ) : (
            <div className="flex flex-wrap items-center gap-1.5">
              <RunCompletionBadge
                isComplete={model.is_complete}
                recorded={model.question_count}
                expected={model.expected_problem_count}
                incomplete={model.incomplete_problem_count}
                outputLimited={model.output_limited_problem_count}
              />
            </div>
          )}
        </div>
      </td>
      {rankingHasScores ? <>
        <td className={suite === 'decisions_v1' ? 'table-cell cursor-help' : 'table-cell'} title={suite === 'decisions_v1' ? decisionScoreHelp(model) : undefined}>
          <div className="flex items-center gap-3">
            <span className={`font-mono font-semibold ${scoreTextClass(model.avg_score)}`}>
              {model.avg_score.toFixed(1)}%
            </span>
            <ScoreBar score={model.avg_score} />
          </div>
        </td>
        {suite !== 'decisions_v1' && <td className="table-cell font-mono" title={ADJUSTED_SCORE_HELP}>
          {adjustedScore === null ? (
            <span className="text-surface-500">—</span>
          ) : (
            <span className={`font-semibold ${scoreTextClass(adjustedScore)}`}>
              {formatAdjustedScore(model)}
            </span>
          )}
        </td>}
        <td className="table-cell font-mono text-surface-400">
          {formatPassedQuestions(model, sharedCompleted)}
        </td>
        <td className="table-cell font-mono text-surface-400">
          <TokenCount
            totalTokens={model.total_tokens}
            inputTokens={model.total_input_tokens}
            cachedInputTokens={model.total_cached_input_tokens}
            outputTokens={model.total_output_tokens}
            reasoningTokens={model.total_reasoning_tokens}
            detailsAvailable={model.token_details_available}
            detailsComplete={model.token_details_complete}
          />
        </td>
        <td className="table-cell font-mono text-surface-400">
          {/^cloudflare\/clef(?:-flash)?:(?:nf4|bf16)$/.test(model.model_name)
            ? <span title="Local inference cost is unmeasured.">Unmeasured</span>
            : model.avg_cost >= 0 ? `$${model.avg_cost.toFixed(4)}` : '—'}
        </td>
        <td className="table-cell">
          {suite === 'decisions_v1' ? <span className="font-mono">{model.decisions_per_second?.toFixed(2) ?? 'n/a'}</span> : <SpeedBadge tps={model.tokens_per_second} />}
        </td>
        <td className="table-cell font-mono text-xs text-surface-400">
          {model.avg_execution_time > 0 ? `${model.avg_execution_time.toFixed(1)}s` : '—'}
        </td>
        <td className="table-cell">
          <ErrorBadge rate={model.error_rate} />
        </td>
      </> : <td colSpan={suite === 'decisions_v1' ? 7 : 8} className="table-cell text-surface-500">—</td>}
      <td className="table-cell text-surface-500 text-xs">
        {formattedDate}
      </td>
    </tr>
  );
});

export default function RankingPage() {
  const { suite } = useSuite();
  const [searchParams, setSearchParams] = useSearchParams();
  const urlFilter = searchParams.get('filter') ?? '';
  const sharedCompleted = searchParams.get('shared_completed') === '1';
  const [excludedModels, setExcludedModels] = useState<Set<string>>(() => new Set());
  const resetModels = useCallback(() => setExcludedModels(new Set()), []);
  const excludeModel = useCallback(
    (name: string) => setExcludedModels(current => new Set(current).add(name)),
    [],
  );
  const setSharedCompleted = useCallback((enabled: boolean) => {
    resetModels();
    setSearchParams(current => {
      const next = new URLSearchParams(current);
      if (enabled) next.set('shared_completed', '1');
      else next.delete('shared_completed');
      return next;
    }, { replace: true });
  }, [resetModels, setSearchParams]);
  // Local state keeps typing responsive while URL changes restore the filter after navigation.
  const [modelFilter, setModelFilter] = useState(urlFilter);
  const [lastUrlFilter, setLastUrlFilter] = useState(urlFilter);
  if (urlFilter !== lastUrlFilter) {
    setLastUrlFilter(urlFilter);
    setModelFilter(urlFilter);
  }
  useEffect(() => {
    if (modelFilter === urlFilter) return;
    const timer = window.setTimeout(() => {
      const next = new URLSearchParams(searchParams);
      if (modelFilter) next.set('filter', modelFilter);
      else next.delete('filter');
      // Update lastUrlFilter with the router so the old URL cannot reset the input and move the caret.
      startTransition(() => {
        setLastUrlFilter(modelFilter);
        setSearchParams(next, { replace: true });
      });
    }, modelFilter ? 150 : 0);
    return () => window.clearTimeout(timer);
  }, [modelFilter, urlFilter, searchParams, setSearchParams]);
  const deferredFilter = useDeferredValue(modelFilter);
  const [sort, setSort] = useState<RankingSortState>(DEFAULT_RANKING_SORT);
  const [isSelecting, setIsSelecting] = useState(false);
  const [selection, setSelection] = useState<Set<string>>(() => new Set());
  const [comparison, setComparison] = useState<ModelRanking[] | null>(null);
  const { data: ranking, isLoading, error } = useQuery({
    queryKey: ['ranking', suite],
    queryFn: () => api.getRanking(suite),
  });

  const scoreRanking = useMemo(
    () => [...(ranking ?? [])].sort((a, b) => {
      if (a.is_stale !== b.is_stale) return a.is_stale ? 1 : -1;
      if (a.is_complete !== b.is_complete) return a.is_complete ? -1 : 1;
      return b.avg_score - a.avg_score;
    }),
    [ranking],
  );
  const filterResult = useMemo(
    () => filterModels(scoreRanking, deferredFilter),
    [scoreRanking, deferredFilter],
  );
  const matchingModels = filterResult.models;
  const includedMatchingModels = useMemo(
    () => sharedCompleted ? matchingModels.filter(model => !excludedModels.has(model.model_name)) : matchingModels,
    [matchingModels, sharedCompleted, excludedModels],
  );
  const includedPlotModels = useMemo(
    () => sharedCompleted ? (comparison ?? []).filter(model => !excludedModels.has(model.model_name)) : (comparison ?? []),
    [comparison, sharedCompleted, excludedModels],
  );
  const rankingShared = useSharedQuestions(includedMatchingModels, suite, sharedCompleted);
  const plotShared = useSharedQuestions(includedPlotModels, suite, sharedCompleted);
  const missedByRun = rankingShared.data?.missed_questions_by_run;
  const rankingHasScores = !sharedCompleted || !!rankingShared.data?.question_count;
  const comparableRanking = useMemo(
    () => sharedCompleted && rankingHasScores
      ? sharedRanking(includedMatchingModels, rankingShared.data)
      : includedMatchingModels,
    [sharedCompleted, rankingHasScores, includedMatchingModels, rankingShared.data],
  );
  const rankingByScore = sharedCompleted ? comparableRanking : scoreRanking;
  const scoreRankByModel = useMemo(
    () => new Map(rankingByScore.map((model, index) => [model.model_name, index + 1])),
    [rankingByScore],
  );
  const filteredRanking = useMemo(
    () => sortRanking(comparableRanking, sort, scoreRankByModel, !sharedCompleted),
    [comparableRanking, sort, scoreRankByModel, sharedCompleted],
  );
  const selectedModels = useMemo(
    () => selectedModelsForPlot(scoreRanking, selection),
    [scoreRanking, selection],
  );
  const includedSelectedCount = useMemo(
    () => sharedCompleted
      ? selectedModels.filter(model => !excludedModels.has(model.model_name)).length
      : selectedModels.length,
    [selectedModels, sharedCompleted, excludedModels],
  );
  const allVisibleSelected = filteredRanking.length > 0 && filteredRanking.every(model => selection.has(model.model_name));
  const someVisibleSelected = filteredRanking.some(model => selection.has(model.model_name));
  const currentRanking = useMemo(
    () => filteredRanking.filter(
      model => rankingHasScores && (sharedCompleted || (!model.is_stale && model.is_complete)),
    ),
    [filteredRanking, rankingHasScores, sharedCompleted],
  );
  const { matchingCurrent, partialCount, staleCount } = useMemo(() => {
    let current = 0;
    let partial = 0;
    let stale = 0;
    for (const model of includedMatchingModels) {
      if (model.is_stale) stale++;
      else if (model.is_complete) current++;
      else partial++;
    }
    return { matchingCurrent: current, partialCount: partial, staleCount: stale };
  }, [includedMatchingModels]);
  const sharedMessage = sharedCompleted && matchingModels.length > 0
    ? includedMatchingModels.length === 0 ? 'All matching models are excluded.'
      : rankingShared.isError ? 'Could not calculate the shared questions.'
      : rankingShared.isPending ? 'Finding shared completed questions…'
      : rankingShared.data?.question_count
        ? `${rankingShared.data.question_count} shared questions across ${includedMatchingModels.length} matching ${includedMatchingModels.length === 1 ? 'model' : 'models'}`
        : 'No shared completed questions. Exclude models or narrow the filter to compare a smaller set.'
    : '';
  const totalCurrent = useMemo(
    () => scoreRanking.filter(model => !model.is_stale && model.is_complete).length,
    [scoreRanking],
  );
  const summaryStats = useMemo(() => {
    if (currentRanking.length === 0) return null;
    let bestScore = -Infinity;
    let sumScore = 0;
    let sumErrors = 0;
    let sumCost = 0;
    let sumTokens = 0;
    let sumSpeed = 0;
    let speedCount = 0;
    const uniqueCounts = new Set<number>();
    for (const model of currentRanking) {
      if (model.max_score > bestScore) bestScore = model.max_score;
      sumScore += model.avg_score;
      sumErrors += model.error_rate;
      sumCost += model.total_cost;
      sumTokens += model.total_tokens;
      const spd = model.decisions_per_second ?? model.tokens_per_second;
      if (spd > 0) {
        sumSpeed += spd;
        speedCount++;
      }
      const count = getQuestionCount(model, sharedCompleted);
      if (count) uniqueCounts.add(count);
    }
    const sortedCounts = Array.from(uniqueCounts).sort((a, b) => a - b);
    const questionsText = sortedCounts.length === 0
      ? '—'
      : sortedCounts.length === 1
        ? String(sortedCounts[0])
        : `${sortedCounts[0]}-${sortedCounts[sortedCounts.length - 1]}`;
    const speedText = speedCount === 0
      ? '—'
      : `${(sumSpeed / speedCount).toFixed(suite === 'decisions_v1' ? 2 : 0)} ${suite === 'decisions_v1' ? 'decisions/s' : 'tok/s'}`;
    return {
      bestScore,
      avgScore: sumScore / currentRanking.length,
      questionsText,
      speedText,
      avgErrors: sumErrors / currentRanking.length,
      totalCost: sumCost,
      totalTokens: sumTokens,
    };
  }, [currentRanking, sharedCompleted, suite]);
  const handleToggleSelect = useCallback((modelName: string, checked: boolean) => {
    setSelection(current => setModelsSelected(current, [modelName], checked));
  }, []);
  const handleSort = useCallback((key: RankingSortKey) => {
    setSort(current => {
      if (current.key === key) {
        return { key, direction: current.direction === 'asc' ? 'desc' : 'asc' };
      }
      return { key, direction: defaultSortDirectionFor(key) };
    });
  }, []);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <div className="relative">
          <div className="w-10 h-10 rounded-full border-2 border-brand-500/30 border-t-brand-400 animate-spin" />
        </div>
        <div className="text-surface-400 text-sm">Loading ranking...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card p-8 text-center">
        <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-rose-500/10 flex items-center justify-center">
          <AlertTriangle className="w-6 h-6 text-rose-400" />
        </div>
        <p className="text-rose-400 font-medium">Failed to load ranking</p>
        <p className="text-surface-500 text-sm mt-1">Is the API running?</p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col items-start justify-between gap-4 sm:flex-row">
        <button
          type="button"
          aria-pressed={isSelecting}
          disabled={scoreRanking.length === 0}
          onClick={() => {
            setIsSelecting(!isSelecting);
            if (isSelecting) {
              setSelection(new Set());
              resetModels();
            }
          }}
          className="inline-flex items-center gap-2 rounded-lg border border-surface-700 bg-surface-900 px-4 py-2 text-sm font-medium text-surface-200 transition-colors hover:border-brand-400 hover:text-brand-400 focus-visible:outline-2 focus-visible:outline-brand-400 disabled:opacity-40"
        >
          {isSelecting ? <X className="h-4 w-4" /> : <BarChart3 className="h-4 w-4" />}
          {isSelecting ? 'Cancel plot' : 'Plot'}
        </button>
        <div className="flex w-full flex-col gap-2 sm:w-auto sm:items-end">
          <div className="flex items-center gap-2 text-xs text-surface-500">
            {matchingCurrent}/{totalCurrent} current matched
            {partialCount > 0 ? ` / ${partialCount} partial` : ''}
            {staleCount > 0 ? ` / ${staleCount} stale` : ''}
          </div>
          <div className="relative w-full sm:w-96">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-surface-500" />
            <input
              id="model-filter"
              type="text"
              value={modelFilter}
              onChange={event => setModelFilter(event.target.value)}
              placeholder="Filter models with text or regex"
              className={`w-full rounded-lg border bg-surface-900 py-2 pl-9 pr-9 text-sm text-surface-100 outline-none transition-colors placeholder:text-surface-600 ${
                filterResult.error
                  ? 'border-rose-500/70 focus:border-rose-400'
                  : 'border-surface-700 focus:border-brand-400'
              }`}
              aria-label="Model filter regex"
              spellCheck={false}
            />
            {modelFilter && (
              <button
                type="button"
                onClick={() => setModelFilter('')}
                className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-surface-500 transition-colors hover:bg-surface-800 hover:text-surface-200"
                aria-label="Clear model filter"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
          <p className={`text-xs ${filterResult.error ? 'text-rose-400' : 'text-surface-500'}`}>
            {filterResult.error
              ? `Invalid regex: ${filterResult.error}`
              : `${includedMatchingModels.length} of ${scoreRanking.length} models`}
          </p>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
            <label className="inline-flex items-center gap-2 text-sm text-surface-300">
              <input type="checkbox" checked={sharedCompleted} onChange={event => setSharedCompleted(event.currentTarget.checked)} />
              Shared completed questions only
            </label>
            {sharedCompleted && <button type="button" onClick={resetModels} disabled={excludedModels.size === 0}
              className="rounded px-2 py-1 text-sm text-surface-300 hover:bg-surface-800 focus-visible:outline-2 focus-visible:outline-brand-400 disabled:opacity-40">
              Reset models{excludedModels.size > 0 && ` (${excludedModels.size})`}
            </button>}
          </div>
          {sharedMessage && <p className="text-xs text-surface-400" role="status">{sharedMessage}</p>}
        </div>
      </div>

      {isSelecting && (
        <div className="sticky top-20 z-30 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-brand-500/40 bg-surface-900 p-3 shadow-lg">
          <span className="text-sm text-surface-200" aria-live="polite">
            {includedSelectedCount === 0 ? 'Select models to compare' : `${includedSelectedCount} model${includedSelectedCount === 1 ? '' : 's'} selected`}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSelection(new Set())}
              disabled={selection.size === 0}
              className="rounded-lg px-3 py-2 text-sm text-surface-400 hover:text-surface-100 focus-visible:outline-2 focus-visible:outline-brand-400 disabled:opacity-40"
            >Clear</button>
            <button
              type="button"
              onClick={() => setComparison(selectedModels)}
              disabled={includedSelectedCount < 2}
              title={includedSelectedCount < 2 ? 'Select at least two models' : 'Compare selected model scores'}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-slate-950 transition-colors hover:bg-brand-400 focus-visible:outline-2 focus-visible:outline-brand-400 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <BarChart3 className="h-4 w-4" />
              Compare{includedSelectedCount > 0 ? ` (${includedSelectedCount})` : ''}
            </button>
          </div>
        </div>
      )}

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[1280px]">
            <thead className="bg-surface-900/95">
              <tr className="border-b border-surface-700/50">
                {isSelecting && (
                  <th className="table-cell w-12">
                    <input
                      type="checkbox"
                      aria-label="Select all filtered models"
                      checked={allVisibleSelected}
                      disabled={filteredRanking.length === 0}
                      ref={node => { if (node) node.indeterminate = someVisibleSelected && !allVisibleSelected; }}
                      onChange={event => setSelection(current => setModelsSelected(current, filteredRanking.map(model => model.model_name), event.target.checked))}
                      className="h-4 w-4 cursor-pointer accent-brand-500"
                    />
                  </th>
                )}
                <SortHeader sortKey="rank" sort={sort} onSort={handleSort}>Rank</SortHeader>
                <SortHeader sortKey="model" sort={sort} onSort={handleSort} className="min-w-[22rem]">Model</SortHeader>
                <SortHeader sortKey="score" sort={sort} onSort={handleSort} title={suite === 'decisions_v1' ? DECISION_SCORE_HELP : undefined}>Score</SortHeader>
                {suite !== 'decisions_v1' && <SortHeader sortKey="value" sort={sort} onSort={handleSort} title={ADJUSTED_SCORE_HELP}>Adj. Score</SortHeader>}
                <SortHeader sortKey="passed" sort={sort} onSort={handleSort}>
                  <div className="flex items-center gap-1">
                    <BookOpen className="w-3 h-3" />
                    {suite === 'decisions_v1' ? 'Correct labels' : 'Passed'}
                  </div>
                </SortHeader>
                <SortHeader sortKey="tokens" sort={sort} onSort={handleSort}>
                  <div className="flex items-center gap-1">
                    <Cpu className="w-3 h-3" />
                    Tokens
                  </div>
                </SortHeader>
                <SortHeader sortKey="cost" sort={sort} onSort={handleSort}>Cost</SortHeader>
                <SortHeader sortKey="speed" sort={sort} onSort={handleSort} title={suite === 'decisions_v1' ? 'Valid decision answers per second of request time. Failed requests are excluded.' : undefined}>
                  <div className="flex items-center gap-1">
                    <Zap className="w-3 h-3" />
                    {suite === 'decisions_v1' ? 'Decisions/s' : 'Tok/s'}
                  </div>
                </SortHeader>
                <SortHeader sortKey="time" sort={sort} onSort={handleSort}>
                  <div className="flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    Avg Time
                  </div>
                </SortHeader>
                <SortHeader sortKey="errors" sort={sort} onSort={handleSort} title={ACTIVE_ERRORS_HELP}>
                  <div className="flex items-center gap-1" title={ACTIVE_ERRORS_HELP}>
                    <AlertTriangle className="w-3 h-3" />
                    Errors
                  </div>
                </SortHeader>
                <SortHeader sortKey="date" sort={sort} onSort={handleSort}>Last Benchmark</SortHeader>
              </tr>
            </thead>
              <tbody className="divide-y divide-surface-800/50">
                {filteredRanking.map((model) => (
                  <RankingRow
                    key={model.model_name}
                    model={model}
                    rank={scoreRankByModel.get(model.model_name) ?? 0}
                    suite={suite}
                    isSelecting={isSelecting}
                    isSelected={selection.has(model.model_name)}
                    sharedCompleted={sharedCompleted}
                    rankingHasScores={rankingHasScores}
                    missedCount={missedByRun?.[model.latest_run_id]}
                    onToggleSelect={handleToggleSelect}
                    onExclude={excludeModel}
                  />
                ))}
                {filteredRanking.length === 0 && (
                  <tr>
                    <td colSpan={(isSelecting ? 12 : 11) - (suite === 'decisions_v1' ? 1 : 0)} className="px-6 py-12 text-center text-sm text-surface-500">
                      {includedMatchingModels.length === 0 && matchingModels.length > 0
                        ? 'Reset models to restore the excluded rows.'
                        : filterResult.error
                        ? 'Fix regex to show matching models.'
                        : 'No models match this filter.'}
                    </td>
                  </tr>
                )}
              </tbody>
          </table>
        </div>
      </div>

      {/* Summary Stats */}
      {summaryStats && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">
          <div className="card p-5 group hover:border-emerald-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-emerald-500/10 group-hover:bg-emerald-500/20 transition-colors duration-200">
                <Trophy className="w-4 h-4 text-emerald-400" />
              </div>
              Best Score
            </div>
            <p className={`text-2xl font-bold mt-2 ${scoreTextClass(summaryStats.bestScore)}`}>
              {summaryStats.bestScore.toFixed(1)}%
            </p>
          </div>
          <div className="card p-5 group hover:border-brand-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-brand-500/10 group-hover:bg-brand-500/20 transition-colors duration-200">
                <TrendingUp className="w-4 h-4 text-brand-400" />
              </div>
              Avg Score
            </div>
            <p className={`text-2xl font-bold mt-2 ${scoreTextClass(summaryStats.avgScore)}`}>
              {summaryStats.avgScore.toFixed(1)}%
            </p>
          </div>
          <div className="card p-5 group hover:border-violet-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-violet-500/10 group-hover:bg-violet-500/20 transition-colors duration-200">
                <BookOpen className="w-4 h-4 text-violet-400" />
              </div>
              Questions
            </div>
            <p className="text-2xl font-bold mt-2">
              {summaryStats.questionsText}
            </p>
          </div>
          <div className="card p-5 group hover:border-cyan-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-cyan-500/10 group-hover:bg-cyan-500/20 transition-colors duration-200">
                <Zap className="w-4 h-4 text-cyan-400" />
              </div>
              {suite === 'decisions_v1' ? 'Avg Decision Rate' : 'Avg Speed'}
            </div>
            <p className="text-2xl font-bold mt-2">
              {summaryStats.speedText}
            </p>
          </div>
          <div className="card p-5 group hover:border-amber-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-amber-500/10 group-hover:bg-amber-500/20 transition-colors duration-200">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
              </div>
              Avg Errors
            </div>
            <p className="text-2xl font-bold mt-2">
              {summaryStats.avgErrors.toFixed(1)}%
            </p>
          </div>
          <div className="card p-5 group hover:border-rose-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-rose-500/10 group-hover:bg-rose-500/20 transition-colors duration-200">
                <DollarSign className="w-4 h-4 text-rose-400" />
              </div>
              Total Cost
            </div>
            <p className="text-2xl font-bold mt-2">
              ${summaryStats.totalCost.toFixed(2)}
            </p>
          </div>
          <div className="card p-5 group hover:border-cyan-500/30 transition-colors duration-200">
            <div className="flex items-center gap-2 text-surface-400 text-sm">
              <div className="p-1.5 rounded-lg bg-cyan-500/10 group-hover:bg-cyan-500/20 transition-colors duration-200">
                <Cpu className="w-4 h-4 text-cyan-400" />
              </div>
              Total Tokens
            </div>
            <p className="text-2xl font-bold mt-2">
              {summaryStats.totalTokens.toLocaleString()}
            </p>
          </div>
        </div>
      )}
      {comparison && <RankingPlotModal models={comparison} onClose={() => {
        setComparison(null);
        resetModels();
      }}
        shared={{
          enabled: sharedCompleted,
          onChange: setSharedCompleted,
          models: sharedRanking(includedPlotModels, plotShared.data),
          includedModels: includedPlotModels,
          missedByRun: plotShared.data?.missed_questions_by_run,
          onExclude: excludeModel,
          onReset: resetModels,
          canReset: excludedModels.size > 0,
          questionCount: plotShared.data?.question_count ?? 0,
          pending: plotShared.isPending,
          failed: plotShared.isError,
        }} />}
    </div>
  );
}
