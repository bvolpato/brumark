import { useEffect, useId, useRef, useState } from 'react';
import { BarChart3, X } from 'lucide-react';
import type { ModelRanking } from '../api';
import { baseModelName, chartModelName, displayModelName, modelVariant } from './modelVariant';
import { RankingParetoChart } from './RankingParetoChart';
import { modelColors } from './modelColors';
import { paretoModelKey, paretoValue, rankedReasoningEffort, type ParetoMetric } from './rankingPareto';

function toggleClass(selected: boolean) {
  return `rounded-md px-4 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-brand-400 ${selected ? 'bg-surface-700 text-surface-100' : 'text-surface-400 hover:text-surface-100'}`;
}

function variantLabel(model: ModelRanking): string {
  const effort = rankedReasoningEffort(model);
  const reasoning = effort ? `(${effort})` : '';
  const variant = modelVariant(model.model_name);
  return [reasoning, variant === 'code-ptc' ? 'Code + PTC' : variant === 'code' ? 'Code' : '']
    .filter(Boolean).join(' · ');
}

export function RankingPlotModal({ models: originalModels, onClose, shared }: {
  models: ModelRanking[];
  onClose: () => void;
  shared?: {
    enabled: boolean;
    onChange: (enabled: boolean) => void;
    includedModels: ModelRanking[];
    onExclude: (name: string) => void;
    onReset: () => void;
    canReset: boolean;
    missedByRun: Record<number, number> | undefined;
    models: ModelRanking[];
    questionCount: number;
    pending: boolean;
    failed: boolean;
  };
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const descriptionId = useId();
  const [chartType, setChartType] = useState<'score' | 'pareto'>('score');
  const [metric, setMetric] = useState<ParetoMetric>(() =>
    originalModels.some(model => paretoValue(model, 'cost') !== null) ? 'cost' : 'tokens');
  const tokens = metric === 'tokens';
  const models = shared?.enabled ? shared.models : originalModels;
  const modelCount = shared?.enabled ? shared.includedModels.length : originalModels.length;
  const hasStale = models.some(model => model.is_stale);
  const hasPartial = !shared?.enabled && models.some(model => !model.is_complete);
  const colorKey = (model: ModelRanking) => {
    if (chartType === 'pareto') return paretoModelKey(model.model_name);
    return models.length === 2 ? model.model_name : baseModelName(model.model_name);
  };
  const colors = modelColors(models.map(colorKey));
  const entries = models.map(model => ({
    model,
    name: chartModelName(model.model_name),
    variant: variantLabel(model),
    color: colors.get(colorKey(model))!,
  }));

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const returnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const overflow = document.body.style.overflow;
    dialog.showModal();
    document.body.style.overflow = 'hidden';
    return () => {
      dialog.close();
      document.body.style.overflow = overflow;
      if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
    };
  }, []);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      aria-describedby={descriptionId}
      className="m-auto max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-6xl overflow-y-auto rounded-2xl border border-surface-700 bg-surface-950 p-0 text-surface-100 shadow-2xl backdrop:bg-black/65 backdrop:backdrop-blur-sm"
      onCancel={event => { event.preventDefault(); onClose(); }}
      onKeyDown={event => {
        if (event.key !== 'Tab') return;
        const controls = event.currentTarget.querySelectorAll<HTMLElement>('button, input, select, [tabindex="0"]');
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }}
      onClick={event => {
        if (event.target !== event.currentTarget) return;
        const rect = event.currentTarget.getBoundingClientRect();
        if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) onClose();
      }}
    >
      <header className="flex items-start justify-between gap-4 border-b border-surface-700/60 px-5 py-5 sm:px-8 sm:py-6">
        <div>
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-brand-400">
            <BarChart3 className="h-4 w-4" aria-hidden="true" /> BruMark
          </div>
          <h2 id={titleId} className="text-xl font-semibold tracking-tight sm:text-2xl">
            {chartType === 'score' ? 'Score comparison' : tokens ? 'Score versus total tokens' : 'Score versus cost'}
          </h2>
          <p id={descriptionId} className="mt-1 text-sm text-surface-400">
            {chartType === 'score' ? 'Weighted benchmark score · Higher is better'
              : tokens ? 'Token totals include input and output across the questions in this comparison.'
              : 'Weighted benchmark score and average cost per problem'}
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close comparison"
          className="rounded-lg p-2 text-surface-400 transition-colors hover:bg-surface-800 hover:text-surface-100 focus-visible:outline-2 focus-visible:outline-brand-400"
        >
          <X className="h-5 w-5" />
        </button>
      </header>

      <div className="px-4 py-6 sm:px-8">
        <div className="mb-5 flex flex-wrap items-center gap-4">
          <div className="inline-flex rounded-lg border border-surface-700 bg-surface-900 p-1" role="group" aria-label="Chart type">
            {(['score', 'pareto'] as const).map(type => <button key={type} type="button" aria-pressed={chartType === type}
              onClick={() => setChartType(type)}
              className={toggleClass(chartType === type)}>
              {type === 'score' ? 'Score bars' : 'Pareto'}
            </button>)}
          </div>
          {chartType === 'pareto' && <div className="flex items-center gap-2" role="group" aria-label="X axis">
            <span className="text-sm text-surface-400">X axis</span>
            <div className="inline-flex rounded-lg border border-surface-700 bg-surface-900 p-1">
              {(['cost', 'tokens'] as const).map(value => <button key={value} type="button"
                aria-pressed={metric === value} onClick={() => setMetric(value)} className={toggleClass(metric === value)}>
                {value === 'cost' ? 'Cost per problem' : 'Total tokens'}
              </button>)}
            </div>
          </div>}
          {shared && <label className="inline-flex items-center gap-2 text-sm text-surface-300">
            <input type="checkbox" checked={shared.enabled} onChange={event => shared.onChange(event.currentTarget.checked)} />
            Shared completed questions only
          </label>}
        </div>
        {shared?.enabled && (
          <div className="mb-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm text-surface-400" role="status">
                {modelCount === 0 ? 'All models are excluded. Reset models to compare again.'
                  : shared.questionCount > 0 ? `${shared.questionCount} shared questions across ${modelCount} selected ${modelCount === 1 ? 'model' : 'models'}`
                  : shared.failed ? 'Could not calculate the shared questions.'
                  : shared.pending ? 'Finding shared completed questions…'
                  : 'These models have no shared completed questions.'}
              </p>
              <button type="button" onClick={shared.onReset} disabled={!shared.canReset}
                className="rounded-md border border-surface-700 px-3 py-1.5 text-xs font-medium hover:bg-surface-800 focus-visible:outline-2 focus-visible:outline-brand-400 disabled:opacity-50">
                Reset models
              </button>
            </div>
            <details className="rounded-md border border-surface-700 px-3 py-2">
              <summary className="cursor-pointer rounded text-sm text-surface-200 focus-visible:outline-2 focus-visible:outline-brand-400">
                Models in comparison ({modelCount})
              </summary>
              {modelCount > 0 && <ul className="mt-2 flex flex-wrap gap-2">
                {shared.includedModels.map(model => {
                  const name = [displayModelName(model.model_name), variantLabel(model)].filter(Boolean).join(' ');
                  const missed = shared.missedByRun?.[model.latest_run_id];
                  return (
                    <li key={model.model_name} className="inline-flex items-center gap-1 rounded-md bg-surface-800 pl-2 text-xs text-surface-200">
                      {name}
                      {missed !== undefined && (
                        <span className="text-surface-400" title="Questions this run did not complete with a full response">{missed} missed</span>
                      )}
                      <button type="button" aria-label={`Exclude ${name}`}
                        onClick={event => {
                          event.currentTarget.closest('details')?.querySelector('summary')?.focus();
                          shared.onExclude(model.model_name);
                        }}
                        className="rounded p-1 text-surface-400 hover:bg-surface-700 hover:text-surface-100 focus-visible:outline-2 focus-visible:outline-brand-400">
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    </li>
                  );
                })}
              </ul>}
            </details>
          </div>
        )}
        {(hasStale || hasPartial) && (
          <p className="mb-5 rounded-lg border border-amber-500/25 bg-amber-500/10 px-3 py-2 text-xs text-amber-400" role="note">
            {hasStale && 'Includes older corpus results. Scores from different corpus versions are not directly comparable. '}
            {hasPartial && 'Includes incomplete runs.'}
            {hasPartial && chartType === 'pareto' && tokens && shared && ' Select “Shared completed questions only” to compare token totals on the same questions.'}
          </p>
        )}
        {models.length > 0 && <div hidden={chartType !== 'pareto'}><RankingParetoChart key={metric} entries={entries} metric={metric} /></div>}
        {chartType === 'score' && models.length > 0 && <div className="overflow-x-auto pb-2 focus-visible:outline-2 focus-visible:outline-brand-400" tabIndex={0} role="region" aria-label="Model score chart">
          <div className="relative" style={{ minWidth: 52 + models.length * 48 }}>
            <div className="pointer-events-none absolute left-11 right-0 top-8 h-[300px]" aria-hidden="true">
              {[0, 20, 40, 60, 80, 100].map(tick => (
                <div key={tick} className="absolute left-0 right-0 border-t border-surface-700/50" style={{ bottom: `${tick}%` }}>
                  <span className="absolute -left-11 -top-2.5 w-8 text-right font-mono text-[11px] text-surface-500">{tick}</span>
                </div>
              ))}
            </div>
            <ol className="relative ml-11 grid gap-2 px-2 pt-8" style={{ gridTemplateColumns: `repeat(${models.length}, minmax(0, 1fr))` }} aria-label="Scores, highest first">
              {entries.map(({ model, name, variant, color }) => {
                const duplicate = entries.filter(entry => entry.name === name && entry.variant === variant).length > 1;
                return (
                  <li key={model.model_name} className="min-w-0 text-center">
                    <div className="flex h-[300px] items-end justify-center" aria-hidden="true">
                      <div
                        className={`relative w-full max-w-20 rounded-t-md ${models.length > 2 && (model.is_stale || !model.is_complete) ? 'opacity-60' : ''}`}
                        style={{ height: `${Math.max(0, Math.min(100, model.avg_score))}%`, backgroundColor: color }}
                        title={`${name}${variant ? ` ${variant}` : ''}: ${model.avg_score.toFixed(1)}%`}
                      >
                        <span className="absolute -top-7 left-1/2 -translate-x-1/2 whitespace-nowrap font-mono text-sm font-semibold text-surface-100">
                          {model.avg_score.toFixed(1)}<span className="text-[10px] text-surface-400">%</span>
                        </span>
                      </div>
                    </div>
                    <div className="mt-4 break-words text-xs font-semibold leading-5 text-surface-100">
                      {name}{' '}{variant && <span className="inline-block font-normal text-surface-400">{variant}</span>}
                    </div>
                    {duplicate && <div className="mt-1 text-[11px] text-surface-400">Run {model.latest_run_id}</div>}
                    <span className="sr-only">{model.avg_score.toFixed(1)} percent.</span>
                    {model.is_stale && <div className="mt-1 text-[10px] text-amber-400">Historical result</div>}
                    {!model.is_complete && <div className="mt-1 text-[10px] text-sky-400">Partial</div>}
                  </li>
                );
              })}
            </ol>
          </div>
        </div>}
      </div>

      <footer className="flex items-center justify-between gap-3 border-t border-surface-700/60 px-5 py-4 sm:px-8">
        <span className="text-xs text-surface-500">{modelCount} {modelCount === 1 ? 'model' : 'models'}</span>
        <button type="button" onClick={onClose} className="rounded-lg border border-surface-700 px-3 py-2 text-sm font-medium hover:bg-surface-800 focus-visible:outline-2 focus-visible:outline-brand-400">
          Edit selection
        </button>
      </footer>
    </dialog>
  );
}
