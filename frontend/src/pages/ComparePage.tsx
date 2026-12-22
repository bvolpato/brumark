import { displayProblemName } from '../problemNames';
import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { SuiteLink as Link } from '../components/SuiteLink';
import { useSuite } from '../useSuite';
import { sameSuite } from '../suiteSelection';
import { ArrowDown, ArrowRight, ArrowUp, TrendingUp, TrendingDown, Minus, CheckCircle, XCircle, ChevronDown, ChevronRight, ExternalLink, CircleHelp } from 'lucide-react';
import { api } from '../api';
import { ModelVariantBadge } from '../components/ModelVariantBadge';
import { displayModelName, modelNameWithVariant } from '../components/modelVariant';
import { normalizedScoreTextClass, scoreTextClass } from '../components/scoreTone';
import { FailureReasonChip } from '../components/FailureReasonChip';
import {
  failureReason,
  isInfrastructureFailure,
  noResponsePlaceholder,
  type FailureReason,
} from '../components/failureReason';
import type { RunComparison } from '../api';
import { parseAnswerList } from './compareResponses';
import { sortByDelta, type DeltaSortDirection } from './compareSorting';
import {
  areAllProblemsExpanded,
  toggleAllProblemsExpanded,
} from './compareExpansion';
import {
  BASE_RUN_PARAM,
  COMPARE_RUN_PARAM,
  removeInvalidCompareRuns,
  updateCompareParam,
} from './compareUrl';

const SHARED_COMPLETED_PARAM = 'shared_completed';

interface ProblemComparison {
  problem_name: string;
  prompt: string | null;
  run1_passed: boolean | null;
  run1_score: number | null;
  run1_result_id: number | null;
  run1_result_slug: string | null;
  run1_response: string | null;
  run1_answer_passed: boolean[] | null;
  run2_passed: boolean | null;
  run2_score: number | null;
  run2_result_id: number | null;
  run2_result_slug: string | null;
  run2_response: string | null;
  run2_answer_passed: boolean[] | null;
  delta: number;
  status_changed: boolean | null;
}

function QuestionTooltip({ question }: { question: string | null }) {
  const tooltipId = useId();
  const triggerRef = useRef<HTMLButtonElement>(null);
  const closeTimerRef = useRef<number | null>(null);
  const [open, setOpen] = useState(false);
  const [position, setPosition] = useState({ left: 12, top: 12, above: false });

  const cancelClose = () => {
    if (closeTimerRef.current !== null) {
      window.clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
  };

  const updatePosition = () => {
    const trigger = triggerRef.current;
    if (!trigger) return;
    const rect = trigger.getBoundingClientRect();
    const width = Math.min(576, window.innerWidth - 24);
    const maxHeight = Math.min(320, window.innerHeight - 24);
    const above = rect.bottom + maxHeight + 8 > window.innerHeight
      && rect.top > window.innerHeight - rect.bottom;
    const left = Math.min(
      Math.max(12, rect.left + rect.width / 2 - width / 2),
      window.innerWidth - width - 12,
    );
    setPosition({
      left,
      top: above ? rect.top - 8 : rect.bottom + 8,
      above,
    });
  };

  const show = () => {
    cancelClose();
    updatePosition();
    setOpen(true);
  };

  const scheduleClose = () => {
    cancelClose();
    closeTimerRef.current = window.setTimeout(() => setOpen(false), 120);
  };

  useEffect(() => {
    if (!open) return;
    const reposition = () => updatePosition();
    window.addEventListener('resize', reposition);
    window.addEventListener('scroll', reposition, true);
    return () => {
      window.removeEventListener('resize', reposition);
      window.removeEventListener('scroll', reposition, true);
    };
  }, [open]);

  useEffect(() => () => cancelClose(), []);

  if (!question) return null;

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className="shrink-0 rounded-md p-1 text-surface-500 transition-colors hover:bg-surface-700 hover:text-surface-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-400"
        aria-label="Show question"
        aria-describedby={open ? tooltipId : undefined}
        aria-expanded={open}
        onMouseEnter={show}
        onMouseLeave={scheduleClose}
        onFocus={show}
        onBlur={scheduleClose}
        onClick={(event) => {
          event.stopPropagation();
          if (open) setOpen(false);
          else show();
        }}
      >
        <CircleHelp className="h-4 w-4" aria-hidden="true" />
      </button>
      {open && createPortal(
        <div
          id={tooltipId}
          role="tooltip"
          className="fixed z-[10000] max-h-80 w-[min(36rem,calc(100vw-1.5rem))] overflow-y-auto rounded-lg border border-surface-600 bg-surface-950 p-3 text-left shadow-2xl"
          style={{
            left: position.left,
            top: position.top,
            transform: position.above ? 'translateY(-100%)' : undefined,
          }}
          onMouseEnter={cancelClose}
          onMouseLeave={scheduleClose}
        >
          <div className="mb-1 text-[10px] font-semibold uppercase text-surface-500">Question</div>
          <div className="whitespace-pre-wrap text-xs leading-relaxed text-surface-200">
            {question}
          </div>
        </div>,
        document.body,
      )}
    </>
  );
}

function OutcomeBadge({ passed }: { passed: boolean | null }) {
  if (passed === null) {
    return (
      <span className="compare-outcome-badge compare-outcome-unknown">
        <Minus className="w-3.5 h-3.5" aria-hidden="true" />
        Not run
      </span>
    );
  }

  return (
    <span className={`compare-outcome-badge ${
      passed ? 'compare-outcome-passed' : 'compare-outcome-failed'
    }`}>
      {passed ? (
        <CheckCircle className="w-3.5 h-3.5" aria-hidden="true" />
      ) : (
        <XCircle className="w-3.5 h-3.5" aria-hidden="true" />
      )}
      {passed ? 'Passed' : 'Failed'}
    </span>
  );
}

type ComparisonProblem = RunComparison['problems'][number];

function sideFailureReason(
  p: ComparisonProblem,
  side: 'run1' | 'run2',
): FailureReason | null {
  return failureReason({
    passed: p[`${side}_passed`],
    response: p[`${side}_response`],
    errorMessage: p[`${side}_error_message`],
    incompleteReason: p[`${side}_incomplete_reason`],
    outputTokens: p[`${side}_output_tokens`],
    executionTime: p[`${side}_execution_time`],
  });
}

function diagnosticReason(
  p: ComparisonProblem,
  side: 'run1' | 'run2',
): FailureReason | null {
  const reason = sideFailureReason(p, side);
  return isInfrastructureFailure(reason) || reason?.kind === 'output_limit' ? reason : null;
}

function AnswerComparisonCell({
  answer,
  passed,
}: {
  answer: string;
  passed: boolean | undefined;
}) {
  const statusClass = passed === true
    ? 'compare-answer-correct'
    : passed === false
      ? 'compare-answer-incorrect'
      : 'compare-answer-match';

  return (
    <div
      className={`compare-answer-cell border-l border-surface-700 ${statusClass}`}
      data-graded={passed !== undefined}
    >
      {passed !== undefined && (
        <span
          className={`compare-answer-marker ${
            passed ? 'compare-answer-marker-correct' : 'compare-answer-marker-incorrect'
          }`}
          aria-label={passed ? 'Correct answer' : 'Wrong answer'}
        >
          {passed ? (
            <CheckCircle className="w-3.5 h-3.5" aria-hidden="true" />
          ) : (
            <XCircle className="w-3.5 h-3.5" aria-hidden="true" />
          )}
          {passed ? 'Correct' : 'Wrong'}
        </span>
      )}
      <pre className="compare-answer-content text-sm font-mono whitespace-pre-wrap break-all">
        {answer}
      </pre>
    </div>
  );
}

export default function ComparePage() {
  const { suite } = useSuite();
  const [searchParams, setSearchParams] = useSearchParams();
  const [showMatching, setShowMatching] = useState(false);
  const [deltaSortDirection, setDeltaSortDirection] = useState<DeltaSortDirection>('desc');
  const [expandedProblems, setExpandedProblems] = useState<Set<string>>(new Set());
  const run1Key = searchParams.get(BASE_RUN_PARAM);
  const run2Key = searchParams.get(COMPARE_RUN_PARAM);
  const sharedCompleted = searchParams.get(SHARED_COMPLETED_PARAM) === '1';

  const { data: runs } = useQuery({
    queryKey: ['runs', suite],
    queryFn: () => api.getRuns(suite),
  });

  useEffect(() => {
    if (!runs) {
      return;
    }
    const sanitized = removeInvalidCompareRuns(
      searchParams,
      new Set(runs.map(run => run.slug)),
    );
    if (sanitized) {
      setSearchParams(sanitized, { replace: true });
    }
  }, [runs, searchParams, setSearchParams]);

  const updateRunSelection = (parameter: string, value: string | null) => {
    setSearchParams(updateCompareParam(searchParams, parameter, value));
    setExpandedProblems(new Set());
    setShowMatching(false);
  };

  const run1 = useMemo(() => runs?.find(r => r.slug === run1Key), [runs, run1Key]);
  const run2 = useMemo(() => runs?.find(r => r.slug === run2Key), [runs, run2Key]);
  const { data: comparison, isLoading: comparing, error: comparisonError } = useQuery({
    queryKey: ['compare', run1Key, run2Key, suite, sharedCompleted],
    queryFn: () => api.compareRuns(run1Key!, run2Key!, suite, sharedCompleted),
    enabled: !!runs
      && !!run1Key
      && !!run2Key
      && !!run1
      && !!run2
      && sameSuite(run1, run2),
  });
  const { divergent, matching, divergentNames } = useMemo(() => {
    if (!comparison) return { divergent: [] as ProblemComparison[], matching: [] as ProblemComparison[], divergentNames: [] as string[] };
    const problems = comparison.problems as ProblemComparison[];
    const div = sortByDelta(problems.filter(p => p.delta !== 0), deltaSortDirection);
    const mat = sortByDelta(problems.filter(p => p.delta === 0), deltaSortDirection);
    return { divergent: div, matching: mat, divergentNames: div.map(p => p.problem_name) };
  }, [comparison, deltaSortDirection]);
  const sharedQuestionCount = sharedCompleted ? comparison?.shared_question_count : undefined;
  const showSummary = !sharedCompleted || (sharedQuestionCount ?? 0) > 0;
  const run1Score = sharedCompleted ? comparison?.run1.score : run1?.score;
  const run2Score = sharedCompleted ? comparison?.run2.score : run2?.score;
  const run1Missed = sharedCompleted ? comparison?.run1.missed_question_count : undefined;
  const run2Missed = sharedCompleted ? comparison?.run2.missed_question_count : undefined;
  const scoreDelta = run1Score != null && run2Score != null ? run2Score - run1Score : null;

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="font-display text-3xl font-bold">Compare Runs</h1>
        <p className="text-surface-400 mt-1">Compare performance between two {suite.toUpperCase()} benchmark runs</p>
      </div>
      {comparisonError && <p role="alert" className="text-rose-400">Failed to compare runs. Select two runs from {suite.toUpperCase()}.</p>}
      {run1 && run2 && !sameSuite(run1, run2) && <p role="alert" className="text-rose-400">Runs from different suites cannot be compared.</p>}

      {/* Run Selection */}
      <div className="card p-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-center">
          <div className="flex-1">
            <label className="block text-sm font-medium text-surface-400 mb-2">
              Base Run
            </label>
            <select
              value={run1Key || ''}
              onChange={(e) => updateRunSelection(BASE_RUN_PARAM, e.target.value || null)}
              className="w-full bg-surface-800 border border-surface-700 rounded-lg px-4 py-2 focus:ring-2 focus:ring-brand-500 focus:border-transparent"
            >
              <option value="">Select a run...</option>
              {runs?.map(run => (
                <option key={run.slug} value={run.slug}>
                  {modelNameWithVariant(run.model_name, run.metadata)}{!sharedCompleted && ` (${run.score?.toFixed(1)}%)`}
                </option>
              ))}
            </select>
            {run1Missed !== undefined && (
              <p className="mt-2 text-xs text-surface-400" title="Questions this run did not complete with a full response">
                {run1Missed} missed
              </p>
            )}
          </div>
          
          <ArrowRight className="hidden h-6 w-6 text-surface-500 md:mt-6 md:block" />
          
          <div className="flex-1">
            <label className="block text-sm font-medium text-surface-400 mb-2">
              Compare To
            </label>
            <select
              value={run2Key || ''}
              onChange={(e) => updateRunSelection(COMPARE_RUN_PARAM, e.target.value || null)}
              className="w-full bg-surface-800 border border-surface-700 rounded-lg px-4 py-2 focus:ring-2 focus:ring-brand-500 focus:border-transparent"
            >
              <option value="">Select a run...</option>
              {runs?.map(run => (
                <option key={run.slug} value={run.slug}>
                  {modelNameWithVariant(run.model_name, run.metadata)}{!sharedCompleted && ` (${run.score?.toFixed(1)}%)`}
                </option>
              ))}
            </select>
            {run2Missed !== undefined && (
              <p className="mt-2 text-xs text-surface-400" title="Questions this run did not complete with a full response">
                {run2Missed} missed
              </p>
            )}
          </div>
        </div>
        <label className="mt-4 flex items-center gap-2 text-sm text-surface-200">
          <input
            type="checkbox"
            checked={sharedCompleted}
            onChange={event => setSearchParams(updateCompareParam(
              searchParams,
              SHARED_COMPLETED_PARAM,
              event.currentTarget.checked ? '1' : null,
            ))}
          />
          Shared completed questions only
        </label>
        {sharedQuestionCount === 0 && (
          <p className="mt-2 text-sm text-surface-400" role="status">These runs have no shared completed questions.</p>
        )}
      </div>

      {/* Summary Stats */}
      {run1 && run2 && sameSuite(run1, run2) && showSummary && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="card p-4">
            <div className="flex items-center gap-2 text-green-400 text-sm mb-1">
              <TrendingUp className="w-4 h-4" />
              Improved
            </div>
            <div className="text-3xl font-bold text-green-400">
              {comparison?.improved || 0}
            </div>
          </div>
          <div className="card p-4">
            <div className="flex items-center gap-2 text-red-400 text-sm mb-1">
              <TrendingDown className="w-4 h-4" />
              Regressed
            </div>
            <div className="text-3xl font-bold text-red-400">
              {comparison?.regressed || 0}
            </div>
          </div>
          <div className="card p-4">
            <div className="flex items-center gap-2 text-surface-400 text-sm mb-1">
              <Minus className="w-4 h-4" />
              Unchanged
            </div>
            <div className="text-3xl font-bold">
              {comparison?.unchanged || 0}
            </div>
          </div>
        </div>
      )}

      {/* Score Comparison */}
      {run1 && run2 && sameSuite(run1, run2) && showSummary && (
        <div className="card p-6">
          <h2 className="font-display font-semibold mb-4">Score Comparison</h2>
          {sharedQuestionCount !== undefined && (
            <p className="mb-4 text-sm text-surface-400" role="status">{sharedQuestionCount} shared completed questions</p>
          )}
          <div className="flex flex-col items-center justify-center gap-4 sm:flex-row sm:gap-8">
            <div className="text-center">
              <div className="mb-1 flex items-center justify-center gap-1.5 text-sm text-surface-400">
                <span>{displayModelName(run1.model_name)}</span>
                <ModelVariantBadge
                  modelName={run1.model_name}
                  metadata={run1.metadata}
                />
              </div>
              <div className={`text-3xl font-bold sm:text-4xl ${run1Score == null ? 'text-surface-400' : scoreTextClass(run1Score)}`}>
                {run1Score == null ? '—' : `${run1Score.toFixed(1)}%`}
              </div>
              {!sharedCompleted && <p className="mt-2 text-xs text-surface-400">{run1.total_problems}/{run1.expected_problem_count} problems</p>}
            </div>
            <ArrowRight className="w-8 h-8 text-surface-600" />
            <div className="text-center">
              <div className="mb-1 flex items-center justify-center gap-1.5 text-sm text-surface-400">
                <span>{displayModelName(run2.model_name)}</span>
                <ModelVariantBadge
                  modelName={run2.model_name}
                  metadata={run2.metadata}
                />
              </div>
              <div className={`text-3xl font-bold sm:text-4xl ${run2Score == null ? 'text-surface-400' : scoreTextClass(run2Score)}`}>
                {run2Score == null ? '—' : `${run2Score.toFixed(1)}%`}
              </div>
              {!sharedCompleted && <p className="mt-2 text-xs text-surface-400">{run2.total_problems}/{run2.expected_problem_count} problems</p>}
            </div>
            {scoreDelta !== null && (
              <div className={`text-2xl font-bold ${
                scoreDelta > 0 ? 'text-green-400' : scoreDelta < 0 ? 'text-red-400' : 'text-surface-400'
              }`}>
                {scoreDelta > 0 ? '+' : ''}{scoreDelta.toFixed(1)}%
              </div>
            )}
          </div>
          {!sharedCompleted && (!run1.is_complete || !run2.is_complete) && <p className="mt-4 text-xs text-amber-400">Includes incomplete runs. Scores include recorded results and may change after retries.</p>}
        </div>
      )}

      {/* Problem-by-Problem Comparison */}
      {comparison && showSummary && (() => {
        const allDivergencesExpanded = areAllProblemsExpanded(
          divergentNames,
          expandedProblems,
        );
        
        const toggleExpanded = (problemName: string) => {
          setExpandedProblems(prev => {
            const next = new Set(prev);
            if (next.has(problemName)) {
              next.delete(problemName);
            } else {
              next.add(problemName);
            }
            return next;
          });
        };

        const toggleAllDivergences = () => {
          setExpandedProblems(prev =>
            toggleAllProblemsExpanded(divergentNames, prev),
          );
        };
        
        const run1ModelName = comparison.run1?.model_name || '';
        const run2ModelName = comparison.run2?.model_name || '';
        const run1Name = displayModelName(run1ModelName) || run1Key;
        const run2Name = displayModelName(run2ModelName) || run2Key;

        const renderDeltaHeader = () => (
          <th
            className="table-header table-cell text-center"
            aria-sort={deltaSortDirection === 'desc' ? 'descending' : 'ascending'}
          >
            <button
              type="button"
              onClick={() => setDeltaSortDirection(current => current === 'desc' ? 'asc' : 'desc')}
              className="inline-flex items-center justify-center gap-1 hover:text-surface-100 transition-colors"
              aria-label={`Sort by delta ${deltaSortDirection === 'desc' ? 'ascending' : 'descending'}`}
            >
              Delta
              {deltaSortDirection === 'desc' ? (
                <ArrowDown className="w-3.5 h-3.5" />
              ) : (
                <ArrowUp className="w-3.5 h-3.5" />
              )}
            </button>
          </th>
        );
        
        const renderProblemRow = (p: ProblemComparison) => {
          const isExpanded = expandedProblems.has(p.problem_name);
          const hasDivergence = p.delta !== 0;
          const run1Answers = isExpanded && hasDivergence ? parseAnswerList(p.run1_response) : null;
          const run2Answers = isExpanded && hasDivergence ? parseAnswerList(p.run2_response) : null;
          const hasAlignedAnswers = run1Answers !== null && run2Answers !== null;
          const answerCount = hasAlignedAnswers
            ? Math.max(run1Answers.length, run2Answers.length)
            : 0;
          
          return (
            <tbody key={p.problem_name} className="border-b border-surface-800">
              <tr 
                className={`hover:bg-surface-800/50 ${hasDivergence ? 'cursor-pointer' : ''}`}
                onClick={() => hasDivergence && toggleExpanded(p.problem_name)}
              >
                <td className="table-cell font-medium">
                  <div className="flex items-center gap-2">
                    {hasDivergence && (
                      isExpanded ? (
                        <ChevronDown className="w-4 h-4 text-surface-400" />
                      ) : (
                        <ChevronRight className="w-4 h-4 text-surface-400" />
                      )
                    )}
                    {!hasDivergence && <span className="w-4" />}
                    <span>{displayProblemName(p.problem_name)}</span>
                    <QuestionTooltip question={p.prompt} />
                  </div>
                </td>
                <td className="table-cell text-center">
                  {p.run1_passed !== null ? (
                    <div className="flex items-center justify-center gap-2">
                      <OutcomeBadge passed={p.run1_passed} />
                      <FailureReasonChip reason={diagnosticReason(p, 'run1')} />
                      <span className={`font-mono text-sm ${normalizedScoreTextClass(p.run1_score || 0)}`}>
                        {((p.run1_score || 0) * 100).toFixed(0)}%
                      </span>
                      {p.run1_result_slug && comparison.run1.slug && (
                        <Link 
                          to={`/runs/${comparison.run1.slug}/results/${p.run1_result_slug}`}
                          onClick={e => e.stopPropagation()}
                          className="text-brand-400 hover:text-brand-300"
                        >
                          <ExternalLink className="w-3 h-3" />
                        </Link>
                      )}
                    </div>
                  ) : (
                    <span className="text-surface-500">—</span>
                  )}
                </td>
                <td className="table-cell text-center">
                  {p.run2_passed !== null ? (
                    <div className="flex items-center justify-center gap-2">
                      <OutcomeBadge passed={p.run2_passed} />
                      <FailureReasonChip reason={diagnosticReason(p, 'run2')} />
                      <span className={`font-mono text-sm ${normalizedScoreTextClass(p.run2_score || 0)}`}>
                        {((p.run2_score || 0) * 100).toFixed(0)}%
                      </span>
                      {p.run2_result_slug && comparison.run2.slug && (
                        <Link 
                          to={`/runs/${comparison.run2.slug}/results/${p.run2_result_slug}`}
                          onClick={e => e.stopPropagation()}
                          className="text-brand-400 hover:text-brand-300"
                        >
                          <ExternalLink className="w-3 h-3" />
                        </Link>
                      )}
                    </div>
                  ) : (
                    <span className="text-surface-500">—</span>
                  )}
                </td>
                <td className="table-cell text-center">
                  <span className={`font-mono font-bold ${
                    p.delta > 0 ? 'text-green-400' :
                    p.delta < 0 ? 'text-red-400' : 'text-surface-500'
                  }`}>
                    {p.delta > 0 ? '+' : ''}{(p.delta * 100).toFixed(0)}%
                  </span>
                </td>
              </tr>
              {/* Expanded response comparison */}
              {isExpanded && hasDivergence && (
                <tr className="bg-surface-900/50">
                  <td colSpan={4} className="p-4">
                    {hasAlignedAnswers ? (
                      <div className="overflow-x-auto rounded-lg border border-surface-700">
                        <div className="grid min-w-[900px] grid-cols-[3rem_minmax(0,1fr)_minmax(0,1fr)] bg-surface-800">
                          <div className="p-3 text-xs font-semibold text-surface-500">#</div>
                          <div className="p-3 border-l border-surface-700">
                            <span className="text-xs font-semibold px-2 py-1 rounded bg-surface-700 text-surface-200">
                              {run1Name}
                            </span>
                            <span className="ml-2">
                              <OutcomeBadge passed={p.run1_passed} />
                            </span>
                            <FailureReasonChip reason={sideFailureReason(p, 'run1')} className="ml-2" />
                          </div>
                          <div className="p-3 border-l border-surface-700">
                            <span className="text-xs font-semibold px-2 py-1 rounded bg-surface-700 text-surface-200">
                              {run2Name}
                            </span>
                            <span className="ml-2">
                              <OutcomeBadge passed={p.run2_passed} />
                            </span>
                            <FailureReasonChip reason={sideFailureReason(p, 'run2')} className="ml-2" />
                          </div>
                        </div>
                        {Array.from({ length: answerCount }, (_, index) => {
                          const left = run1Answers[index] ?? '(missing)';
                          const right = run2Answers[index] ?? '(missing)';
                          const leftPassed = p.run1_answer_passed?.[index];
                          const rightPassed = p.run2_answer_passed?.[index];
                          return (
                            <div
                              key={index}
                              className="grid min-w-[900px] grid-cols-[3rem_minmax(0,1fr)_minmax(0,1fr)] border-t border-surface-700"
                            >
                              <div className="p-3 text-xs font-mono text-surface-500 bg-surface-800/60">
                                {index + 1}
                              </div>
                              <AnswerComparisonCell answer={left} passed={leftPassed} />
                              <AnswerComparisonCell answer={right} passed={rightPassed} />
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="flex items-center gap-2 mb-2">
                            <span className="text-xs font-semibold px-2 py-1 rounded bg-surface-700 text-surface-200">
                              {run1Name}
                            </span>
                            <OutcomeBadge passed={p.run1_passed} />
                            <FailureReasonChip reason={sideFailureReason(p, 'run1')} />
                          </div>
                          <pre className="text-sm bg-surface-800 p-3 rounded-lg overflow-auto max-h-64 whitespace-pre-wrap">
                            {p.run1_response || noResponsePlaceholder(sideFailureReason(p, 'run1'))}
                          </pre>
                        </div>
                        <div>
                          <div className="flex items-center gap-2 mb-2">
                            <span className="text-xs font-semibold px-2 py-1 rounded bg-surface-700 text-surface-200">
                              {run2Name}
                            </span>
                            <OutcomeBadge passed={p.run2_passed} />
                            <FailureReasonChip reason={sideFailureReason(p, 'run2')} />
                          </div>
                          <pre className="text-sm bg-surface-800 p-3 rounded-lg overflow-auto max-h-64 whitespace-pre-wrap">
                            {p.run2_response || noResponsePlaceholder(sideFailureReason(p, 'run2'))}
                          </pre>
                        </div>
                      </div>
                    )}
                  </td>
                </tr>
              )}
            </tbody>
          );
        };

        return (
          <div className="card overflow-x-auto">
            <div className="p-4 border-b border-surface-800">
              <h2 className="font-display font-semibold">Problem-by-Problem Comparison</h2>
              <p className="text-xs text-surface-500 mt-1">Click on divergent rows to see response differences</p>
            </div>
            
            {/* Divergences (always shown) */}
            {divergent.length > 0 && (
              <>
                <div className="px-4 py-2 bg-yellow-500/10 border-b border-surface-800 flex items-center justify-between gap-4">
                  <div className="flex items-center gap-2">
                    <TrendingUp className="w-4 h-4 text-yellow-400" />
                    <span className="text-sm font-medium text-yellow-400">
                      Divergences ({divergent.length})
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={toggleAllDivergences}
                    className="status-chip-warning rounded-md font-medium transition-colors hover:brightness-110"
                    aria-label={
                      allDivergencesExpanded
                        ? 'Collapse all divergences'
                        : 'Expand all divergences'
                    }
                  >
                    {allDivergencesExpanded ? 'Collapse all' : 'Expand all'}
                  </button>
                </div>
                <table className="w-full min-w-[1000px]">
                  <thead>
                    <tr className="border-b border-surface-800">
                      <th className="table-header table-cell">Problem</th>
                      <th className="table-header table-cell text-center compare-model-header">
                        <div className="flex items-center justify-center">
                          <span className="flex items-center gap-1.5">
                            <span className="whitespace-normal break-words">{run1Name}</span>
                            <ModelVariantBadge
                              modelName={run1ModelName}
                              metadata={run1?.metadata}
                            />
                          </span>
                        </div>
                      </th>
                      <th className="table-header table-cell text-center compare-model-header">
                        <div className="flex items-center justify-center">
                          <span className="flex items-center gap-1.5">
                            <span className="whitespace-normal break-words">{run2Name}</span>
                            <ModelVariantBadge
                              modelName={run2ModelName}
                              metadata={run2?.metadata}
                            />
                          </span>
                        </div>
                      </th>
                      {renderDeltaHeader()}
                    </tr>
                  </thead>
                  {divergent.map(renderProblemRow)}
                </table>
              </>
            )}
            
            {/* Matching (collapsible) */}
            {matching.length > 0 && (
              <>
                <button
                  onClick={() => setShowMatching(!showMatching)}
                  className="w-full px-4 py-2 bg-surface-800/50 border-b border-surface-800 flex items-center gap-2 hover:bg-surface-800 transition-colors"
                >
                  {showMatching ? (
                    <ChevronDown className="w-4 h-4 text-surface-400" />
                  ) : (
                    <ChevronRight className="w-4 h-4 text-surface-400" />
                  )}
                  <Minus className="w-4 h-4 text-surface-400" />
                  <span className="text-sm font-medium text-surface-400">Matching ({matching.length})</span>
                  <span className="text-xs text-surface-500 ml-auto">
                    {showMatching ? 'Click to hide' : 'Click to show'}
                  </span>
                </button>
                {showMatching && (
                  <table className="w-full min-w-[1000px]">
                    <thead>
                      <tr className="border-b border-surface-800">
                        <th className="table-header table-cell">Problem</th>
                        <th className="table-header table-cell text-center compare-model-header">
                          <div className="flex items-center justify-center">
                            <span className="flex items-center gap-1.5">
                              <span className="whitespace-normal break-words">{run1Name}</span>
                              <ModelVariantBadge
                                modelName={run1ModelName}
                                metadata={run1?.metadata}
                              />
                            </span>
                          </div>
                        </th>
                        <th className="table-header table-cell text-center compare-model-header">
                          <div className="flex items-center justify-center">
                            <span className="flex items-center gap-1.5">
                              <span className="whitespace-normal break-words">{run2Name}</span>
                              <ModelVariantBadge
                                modelName={run2ModelName}
                                metadata={run2?.metadata}
                              />
                            </span>
                          </div>
                        </th>
                        {renderDeltaHeader()}
                      </tr>
                    </thead>
                    {matching.map(renderProblemRow)}
                  </table>
                )}
              </>
            )}
            
            {divergent.length === 0 && matching.length === 0 && (
              <div className="p-8 text-center text-surface-500">
                No problems to compare
              </div>
            )}
          </div>
        );
      })()}

      {!run1Key || !run2Key ? (
        <div className="card p-12 text-center text-surface-500">
          Select two runs to compare
        </div>
      ) : comparing ? (
        <div className="card p-12 text-center text-surface-500">
          Comparing runs...
        </div>
      ) : null}
    </div>
  );
}
