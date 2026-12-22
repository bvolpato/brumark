import { useId, useState } from 'react';
import type { ModelRanking } from '../api';
import { modelVariant } from './modelVariant';
import {
  paretoValue, frontierEnvelope, linearAxisTicks, logAxis, logFraction,
  paretoFrontier, paretoModelKey, paretoViewDomain, parseParetoRanges, rankedReasoningEffort,
  reasoningEffortSeries,
} from './rankingPareto';
import type { ParetoDomain, ParetoMetric, ParetoRangeDraft, ParetoView } from './rankingPareto';

interface Entry {
  model: ModelRanking;
  name: string;
  variant: string;
  color: string;
}

const WIDTH = 1024;
const HEIGHT = 520;
const LEFT = 72;
const RIGHT = 28;
const TOP = 30;
const BOTTOM = 64;
const PLOT_WIDTH = WIDTH - LEFT - RIGHT;
const PLOT_HEIGHT = HEIGHT - TOP - BOTTOM;
const compactTokens = new Intl.NumberFormat('en-US', { notation: 'compact', maximumSignificantDigits: 4 });

function money(value: number): string {
  if (value > 0 && value < 0.001) return `$${value.toFixed(Math.min(12, Math.ceil(-Math.log10(value)) + 2))}`;
  return `$${value.toFixed(value < 0.01 ? 4 : value < 1 ? 3 : 2)}`;
}

function rangeDraft(domain: ParetoDomain, tokens: boolean): ParetoRangeDraft {
  return {
    xMin: String(tokens ? domain.xMin : Number(domain.xMin.toPrecision(6))),
    xMax: String(tokens ? domain.xMax : Number(domain.xMax.toPrecision(6))),
    scoreMin: String(domain.scoreMin), scoreMax: String(domain.scoreMax),
  };
}

export function RankingParetoChart({ entries, metric }: { entries: Entry[]; metric: ParetoMetric }) {
  const tokens = metric === 'tokens';
  const metricName = tokens ? 'total tokens' : 'cost';
  const axisLabel = tokens ? 'Total tokens' : 'Average cost per problem';
  const formatValue = (value: number) => tokens ? `${value.toLocaleString('en-US')} tokens` : `${money(value)} per problem`;
  const points = entries.flatMap(entry => {
    const value = paretoValue(entry.model, metric);
    return value !== null && Number.isFinite(entry.model.avg_score)
      ? [{ ...entry, x: value, score: entry.model.avg_score, effort: rankedReasoningEffort(entry.model) }] : [];
  });
  const [view, setView] = useState<ParetoView | 'custom'>('fit');
  const [customDomain, setCustomDomain] = useState<ParetoDomain | null>(null);
  const [draft, setDraft] = useState<ParetoRangeDraft | null>(null);
  const [rangeError, setRangeError] = useState<string | null>(null);
  const [customCeiling, setCeiling] = useState<number | null>(null);
  const [customScoreFloor, setScoreFloor] = useState<number | null>(null);
  const [showLabels, setShowLabels] = useState(true);
  const [showFrontier, setShowFrontier] = useState(true);
  const [showEffortLines, setShowEffortLines] = useState(true);
  const [frontierStyle, setFrontierStyle] = useState<'envelope' | 'exact'>('envelope');
  const [targetAnchors, setTargetAnchors] = useState(5);
  const [active, setActive] = useState<string | null>(null);
  const [activeLegend, setActiveLegend] = useState<string | null>(null);
  const clipId = useId();
  const rangesId = useId();
  if (!points.length) {
    return <p className="rounded-lg border border-surface-700 p-6 text-sm text-surface-400">
      {tokens ? 'Select models with recorded token usage to compare score and total tokens.'
        : 'No selected model has a score and available pricing. Choose Total tokens to compare models without prices.'}
    </p>;
  }
  const fitDomain = paretoViewDomain(points, 'fit');
  const preset = view === 'high' || view === 'full' ? paretoViewDomain(points, view) : fitDomain;
  const domain = view === 'custom' && customDomain ? customDomain : tokens
    ? { ...preset, xMin: Math.max(1, Math.floor(preset.xMin)), xMax: Math.ceil(preset.xMax) }
    : preset;
  const values = draft ?? rangeDraft(domain, tokens);
  const scoreVisible = (score: number) => score >= domain.scoreMin && score <= domain.scoreMax;
  const hasZero = points.some(point => point.x === 0 && scoreVisible(point.score));
  const axis = logAxis(points.map(point => point.x), { min: domain.xMin, max: domain.xMax });
  const formatTick = tokens && new Set(axis.ticks.map(compactTokens.format)).size < axis.ticks.length
    ? (value: number) => value.toLocaleString('en-US')
    : tokens ? compactTokens.format : money;
  const zeroBand = hasZero ? 90 : 0;
  const visiblePoints = points.filter(point => scoreVisible(point.score)
    && (point.x === 0 ? hasZero : point.x >= axis.min && point.x <= axis.max));
  const visibleIds = new Set(visiblePoints.map(point => point.model.model_name));
  const frontier = paretoFrontier(points);
  const frontierIds = new Set(frontier.map(point => point.model.model_name));
  const midpoint = Math.sqrt(fitDomain.xMin * fitDomain.xMax);
  const ceiling = customCeiling ?? (tokens ? Math.round(midpoint) : midpoint);
  const scoreFloor = customScoreFloor ?? Math.round((fitDomain.scoreMin + 2 * fitDomain.scoreMax) / 3);
  const zeroPosition = Math.min(axis.min, ...points.filter(point => point.x > 0).map(point => point.x)) / 10;
  const x = (value: number) => value === 0 && hasZero ? LEFT + 22
    : LEFT + zeroBand + logFraction(value === 0 ? zeroPosition : value, axis) * (PLOT_WIDTH - zeroBand);
  const y = (score: number) => TOP + (domain.scoreMax - score) / (domain.scoreMax - domain.scoreMin) * PLOT_HEIGHT;
  const quadrantX = ceiling === 0 && hasZero ? LEFT + 64
    : x(Math.max(axis.min, Math.min(axis.max, ceiling)));
  const quadrantY = y(Math.max(domain.scoreMin, Math.min(domain.scoreMax, scoreFloor)));
  const line = frontierStyle === 'exact' ? frontier : frontierEnvelope(points, targetAnchors, x);
  const lineIds = new Set(line.map(point => point.model.model_name));
  const lineLabel = frontierStyle === 'exact' ? 'Exact Pareto frontier' : `Frontier envelope (${line.length} anchors)`;
  const status = (id: string) => lineIds.has(id) && frontierStyle === 'envelope' ? 'Envelope anchor'
    : frontierIds.has(id) ? 'Pareto efficient'
    : tokens ? 'Another model scores at least as well with the same or fewer tokens'
    : 'Another model scores at least as well at the same or lower cost';
  const selected = points.find(point => point.model.model_name === active);
  const effortSeries = reasoningEffortSeries(points);
  const activeModel = active ? paretoModelKey(active) : activeLegend;
  const models = new Map<string, typeof points>();
  for (const point of points) {
    const key = paretoModelKey(point.model.model_name);
    const modelPoints = models.get(key) ?? [];
    modelPoints.push(point);
    models.set(key, modelPoints);
  }
  const legend = [...models].map(([key, modelPoints]) => {
    const mode = modelVariant(key);
    const { name, color } = modelPoints[0];
    const label = mode === 'code' ? `${name} (Code)` : mode === 'code-ptc' ? `${name} (Code + PTC)` : name;
    return { key, label, color, modelPoints };
  });
  const modelLabel = (key: string, label: string) =>
    legend.some(other => other.key !== key && other.label === label) ? key : label;
  const seriesByModel = new Map(effortSeries);
  const labelBoxes: { left: number; top: number; width: number }[] = [];
  const placeLabel = (point: typeof points[number], text: string, isModelLabel = false) => {
    const width = text.length * 6.2;
    for (const offset of [-14, 18, -32, 36, -50, 54, -68, 72, -86, 90]) {
      for (const side of [1, -1]) {
        const left = side === 1 ? x(point.x) + 12 : x(point.x) - width - 12;
        const top = y(point.score) + offset - 11;
        if (left < LEFT || left + width > WIDTH - RIGHT || top < TOP || top + 14 > HEIGHT - BOTTOM) continue;
        if (labelBoxes.some(box => left < box.left + box.width + 6 && left + width + 6 > box.left
          && top < box.top + 20 && top + 20 > box.top)) continue;
        if (visiblePoints.some(other => x(other.x) + 8 > left && x(other.x) - 8 < left + width
          && y(other.score) + 8 > top && y(other.score) - 8 < top + 14)) continue;
        labelBoxes.push({ left, top, width });
        return { point, text, left, top, width, isModelLabel };
      }
    }
    return null;
  };
  const nameLabels = legend.flatMap(({ key, label, modelPoints }) => {
    const name = modelLabel(key, label);
    for (const point of seriesByModel.get(key) ?? modelPoints) {
      if (!visibleIds.has(point.model.model_name)) continue;
      const text = showLabels && point.effort ? `${name} · ${point.effort}` : name;
      const placed = placeLabel(point, text, true);
      if (placed) return [placed];
    }
    return [];
  });
  const namedPointIds = new Set(nameLabels.map(({ point }) => point.model.model_name));
  const effortLabels = showLabels ? [...visiblePoints].sort((a, b) => Number(lineIds.has(b.model.model_name))
    - Number(lineIds.has(a.model.model_name))).flatMap(point => {
    if (!point.effort || namedPointIds.has(point.model.model_name)) return [];
    const placed = placeLabel(point, point.effort);
    return placed ? [placed] : [];
  }) : [];

  return (
    <div>
      <form noValidate onSubmit={event => {
        event.preventDefault();
        const parsed = parseParetoRanges(values);
        setRangeError(parsed.error);
        if (parsed.domain) { setCustomDomain(parsed.domain); setView('custom'); setDraft(null); }
      }} className="mb-5 rounded-lg border border-surface-700/70 bg-surface-900/50 p-3">
        <div className="mb-3 flex flex-wrap items-center gap-2" role="group" aria-label="Axis presets">
          <span className="mr-2 text-xs font-semibold text-surface-300">Axis ranges</span>
          {([
            ['fit', 'Fit selection'], ['high', 'High scores (80–100%)'], ['full', 'Full score range'],
          ] as const).map(([preset, label]) => <button key={preset} type="button" aria-pressed={view === preset}
            onClick={() => { setView(preset); setDraft(null); setRangeError(null); }}
            className={`rounded-md border px-3 py-1.5 text-xs focus-visible:outline-2 focus-visible:outline-brand-400 ${view === preset ? 'border-surface-500 bg-surface-700 text-surface-100' : 'border-surface-700 text-surface-400 hover:text-surface-100'}`}>
            {label}
          </button>)}
          {view === 'custom' && <span className="text-xs text-brand-400">Custom view</span>}
        </div>
        <details>
          <summary className="cursor-pointer text-xs text-surface-300 focus-visible:outline-brand-400">Custom ranges</summary>
          <div className="mt-3 flex flex-wrap items-end gap-3">
          {([
            ['xMin', tokens ? 'Min total tokens' : 'Min cost ($ / problem)'],
            ['xMax', tokens ? 'Max total tokens' : 'Max cost ($ / problem)'],
            ['scoreMin', 'Min score (%)'], ['scoreMax', 'Max score (%)'],
          ] as const).map(([key, label]) => <label key={key} className="text-xs text-surface-400">
            {label}
            <input type="number" min="0" max={key.startsWith('score') ? 100 : undefined} step="any"
              value={values[key]} aria-describedby={rangesId} aria-invalid={!!rangeError}
              onChange={event => { setDraft({ ...values, [key]: event.currentTarget.value }); setRangeError(null); }}
              className="mt-1 block w-36 rounded-lg border border-surface-700 bg-surface-950 px-3 py-2 font-mono text-sm text-surface-100 focus-visible:outline-brand-400" />
          </label>)}
          <button type="submit" className="rounded-lg border border-surface-600 bg-surface-800 px-3 py-2 text-xs text-surface-100 focus-visible:outline-2 focus-visible:outline-brand-400">Apply ranges</button>
          </div>
          <p id={rangesId} className="mt-2 text-xs text-surface-400">Set ranges to zoom in. The x axis stays logarithmic.</p>
          {rangeError && <p className="mt-2 text-xs text-red-400" role="alert">{rangeError}</p>}
        </details>
      </form>
      <div className="mb-4 flex flex-wrap items-end gap-4">
        <label className="text-xs text-surface-400">
          {tokens ? 'Token ceiling' : 'Cost ceiling ($ / problem)'}
          <input type="number" min="0" step={tokens ? 1 : 'any'} value={tokens ? ceiling : Number(ceiling.toPrecision(6))}
            onChange={event => { const value = event.currentTarget.valueAsNumber; if (Number.isFinite(value) && value >= 0) setCeiling(value); }}
            className="mt-1 block w-40 rounded-lg border border-surface-700 bg-surface-900 px-3 py-2 font-mono text-sm text-surface-100 focus-visible:outline-brand-400" />
        </label>
        <label className="text-xs text-surface-400">
          Score floor (%)
          <input type="number" min="0" max="100" value={scoreFloor}
            onChange={event => { const value = event.currentTarget.valueAsNumber; if (Number.isFinite(value)) setScoreFloor(Math.max(0, Math.min(100, value))); }}
            className="mt-1 block w-32 rounded-lg border border-surface-700 bg-surface-900 px-3 py-2 font-mono text-sm text-surface-100 focus-visible:outline-brand-400" />
        </label>
        <label className="flex items-center gap-2 pb-2 text-xs text-surface-300">
          <input type="checkbox" checked={showLabels} onChange={event => setShowLabels(event.currentTarget.checked)} />
          Show effort labels
        </label>
        <label className="flex items-center gap-2 pb-2 text-xs text-surface-300">
          <input type="checkbox" checked={showFrontier} onChange={event => setShowFrontier(event.currentTarget.checked)} />
          Show frontier
        </label>
        {effortSeries.length > 0 && <label className="flex items-center gap-2 pb-2 text-xs text-surface-300">
          <input type="checkbox" checked={showEffortLines} onChange={event => setShowEffortLines(event.currentTarget.checked)} />
          Connect reasoning efforts
        </label>}
        <label className="text-xs text-surface-400">Frontier style
          <select value={frontierStyle} onChange={event => setFrontierStyle(event.currentTarget.value as 'envelope' | 'exact')}
            className="mt-1 block rounded-lg border border-surface-700 bg-surface-900 px-3 py-2 text-sm text-surface-100 focus-visible:outline-brand-400">
            <option value="envelope">Sparse envelope</option><option value="exact">Exact Pareto</option>
          </select>
        </label>
        {frontierStyle === 'envelope' && <label className="text-xs text-surface-400">Target anchors
          <input type="number" min="2" max="20" value={targetAnchors}
            onChange={event => { const value = event.currentTarget.valueAsNumber; if (Number.isFinite(value)) setTargetAnchors(Math.max(2, Math.min(20, Math.floor(value)))); }}
            className="mt-1 block w-24 rounded-lg border border-surface-700 bg-surface-900 px-3 py-2 font-mono text-sm text-surface-100 focus-visible:outline-brand-400" />
        </label>}
      </div>
      <div className="mb-3 flex flex-wrap gap-x-5 gap-y-2 text-xs text-surface-300">
        <span className="inline-flex items-center gap-2"><span className="h-3 w-4 rounded-sm border border-emerald-500/50 bg-emerald-500/15" />Score and {tokens ? 'token' : 'cost'} targets</span>
        {showFrontier && <span className="inline-flex items-center gap-2"><span className="w-7 border-t-[3px] border-dotted border-surface-300" />{lineLabel}</span>}
      </div>
      {hasZero && <p className="mb-3 text-xs text-surface-400">Cost bounds apply to positive costs. $0 models appear in a separate free column.</p>}
      {frontierStyle === 'envelope' && showFrontier && <p className="mb-3 text-xs text-surface-400">
        {line.length} envelope anchors represent {frontier.length} Pareto-efficient models.
        {line.length > targetAnchors && ` At least ${line.length} anchors are needed to enclose these points.`}
      </p>}
      {visiblePoints.length < points.length && <p className="mb-3 text-xs text-surface-400">{visiblePoints.length} of {points.length} models are within the axis ranges. The frontier includes models outside these ranges.</p>}
      {points.length < entries.length && (
        <p className="mb-3 text-xs text-surface-400">
          Showing {points.length} of {entries.length} selected models with scores and {tokens ? 'recorded token usage.' : 'available pricing. Choose Total tokens to include models without prices.'}
        </p>
      )}
      <div className="mb-3 flex flex-wrap items-start gap-2" role="group" aria-label="Models in Pareto chart">
        {legend.map(({ key, label, color, modelPoints }) => <details key={key}
          className={`rounded-lg border px-2.5 py-1.5 text-xs ${activeModel === key ? 'border-surface-500 bg-surface-800' : 'border-surface-700'}`}
          onMouseEnter={() => setActiveLegend(key)} onMouseLeave={() => setActiveLegend(null)}
          onFocus={() => setActiveLegend(key)} onBlur={event => {
            if (!event.currentTarget.contains(event.relatedTarget)) setActiveLegend(null);
          }}>
          <summary className="cursor-pointer font-medium text-surface-200 focus-visible:outline-2 focus-visible:outline-brand-400">
            <span className="mx-1.5 inline-block h-0.5 w-4 align-middle" style={{ backgroundColor: color }} />
            {modelLabel(key, label)}
          </summary>
          <div className="mt-1.5 flex flex-wrap gap-1">
            {modelPoints.map(point => <button key={point.model.model_name} type="button"
              aria-label={`${point.name} ${point.variant}: ${point.score.toFixed(2)} percent, ${formatValue(point.x)}`}
              onMouseEnter={() => setActive(point.model.model_name)} onMouseLeave={() => setActive(null)}
              onFocus={() => setActive(point.model.model_name)} onBlur={() => setActive(null)}
              onClick={() => setActive(point.model.model_name)}
              className={`rounded px-2 py-1 hover:bg-surface-700 focus-visible:outline-2 focus-visible:outline-brand-400 ${!visibleIds.has(point.model.model_name) ? 'text-surface-500' : 'text-surface-300'}`}>
              {point.effort ?? 'Run'}
            </button>)}
          </div>
        </details>)}
      </div>
      <div className="overflow-x-auto focus-visible:outline-2 focus-visible:outline-brand-400" tabIndex={0} role="region" aria-label={`Score versus ${metricName} Pareto chart`}>
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="w-full min-w-[760px]" role="img" aria-label={`Weighted benchmark score versus ${axisLabel.toLowerCase()} on a logarithmic x axis. Upper left is preferred.${showFrontier ? ` Dotted line shows ${lineLabel.toLowerCase()}.` : ''}${showEffortLines && effortSeries.length ? ' Solid lines connect reasoning efforts for each model.' : ''}`}>
          <defs><clipPath id={clipId}><rect x={LEFT} y={TOP} width={PLOT_WIDTH} height={PLOT_HEIGHT} /></clipPath></defs>
          <rect x={LEFT} y={TOP} width={quadrantX - LEFT} height={quadrantY - TOP} fill="#22c55e" fillOpacity="0.12" stroke="#22c55e" strokeOpacity="0.25" />
          <rect x={quadrantX} y={quadrantY} width={WIDTH - RIGHT - quadrantX} height={HEIGHT - BOTTOM - quadrantY} fill="var(--surface-400)" fillOpacity="0.05" />
          {linearAxisTicks(domain.scoreMin, domain.scoreMax).map(tick => <g key={tick}>
            <line x1={LEFT} x2={WIDTH - RIGHT} y1={y(tick)} y2={y(tick)} stroke="var(--surface-700)" strokeOpacity="0.6" />
            <text x={LEFT - 12} y={y(tick) + 4} textAnchor="end" fill="var(--surface-400)" fontSize="12">{Number(tick.toFixed(2))}</text>
          </g>)}
          {hasZero && <g>
            <line x1={LEFT + 64} x2={LEFT + 64} y1={TOP} y2={HEIGHT - BOTTOM} stroke="var(--surface-500)" strokeDasharray="3 5" />
            <text x={x(0)} y={HEIGHT - BOTTOM + 24} textAnchor="middle" fill="var(--surface-400)" fontSize="12">$0 (free)</text>
          </g>}
          {axis.ticks.map(tick => <g key={tick}>
            <line x1={x(tick)} x2={x(tick)} y1={HEIGHT - BOTTOM} y2={HEIGHT - BOTTOM + 5} stroke="var(--surface-500)" />
            <text x={x(tick)} y={HEIGHT - BOTTOM + 24} textAnchor="middle" fill="var(--surface-400)" fontSize="12">{formatTick(tick)}</text>
          </g>)}
          <line x1={quadrantX} x2={quadrantX} y1={TOP} y2={HEIGHT - BOTTOM} stroke="#22c55e" strokeOpacity="0.4" strokeDasharray="4 5" />
          <line x1={LEFT} x2={WIDTH - RIGHT} y1={quadrantY} y2={quadrantY} stroke="#22c55e" strokeOpacity="0.4" strokeDasharray="4 5" />
          <text x={LEFT + PLOT_WIDTH / 2} y={HEIGHT - 10} textAnchor="middle" fill="var(--surface-200)" fontSize="14">{axisLabel} ({tokens ? '' : '$, '}log scale)</text>
          <text transform={`translate(18 ${TOP + PLOT_HEIGHT / 2}) rotate(-90)`} textAnchor="middle" fill="var(--surface-200)" fontSize="14">Weighted benchmark score (%)</text>
          <g clipPath={`url(#${clipId})`}>
            {showEffortLines && effortSeries.map(([key, series]) => (
              <polyline key={key} points={series.map(point => `${x(point.x)},${y(point.score)}`).join(' ')}
                fill="none" stroke={series[0].color} strokeWidth={activeModel === key ? 3 : 1.75}
                strokeOpacity={activeModel === null || activeModel === key ? 0.8 : 0.25}
                strokeLinejoin="round" pointerEvents="none" aria-hidden="true" />
            ))}
            {showFrontier && <polyline points={line.map(point => `${x(point.x)},${y(point.score)}`).join(' ')} fill="none" stroke="var(--surface-200)" strokeWidth="2.5" strokeDasharray="1 8" strokeLinecap="round" />}
            {[...nameLabels, ...effortLabels].map(({ point, text, left, top, width, isModelLabel }) => <g key={point.model.model_name} aria-hidden="true" pointerEvents="none">
              <line x1={x(point.x)} y1={y(point.score)} x2={left > x(point.x) ? left - 3 : left + width + 3} y2={top + 7}
                stroke={isModelLabel ? point.color : 'var(--surface-600)'} strokeOpacity={isModelLabel ? 0.9 : 0.6} />
              <text x={left} y={top + 11} fill="var(--surface-200)" stroke="var(--surface-950)" strokeWidth="3" paintOrder="stroke" fontSize="11"
                fontWeight={isModelLabel ? 600 : 400}>{text}</text>
            </g>)}
          </g>
          {visiblePoints.map(point => <g key={point.model.model_name} tabIndex={0} role="button"
            aria-label={`${point.name} ${point.variant}: ${point.score.toFixed(2)} percent, ${formatValue(point.x)}${frontierIds.has(point.model.model_name) ? `, ${status(point.model.model_name)}` : ''}`}
            onMouseEnter={() => setActive(point.model.model_name)} onMouseLeave={() => setActive(null)}
            onFocus={() => setActive(point.model.model_name)} onBlur={() => setActive(null)}
            onClick={() => setActive(point.model.model_name)}
            onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); setActive(point.model.model_name); } }}
            className="cursor-pointer outline-none">
            <title>{point.name} {point.variant}: {point.score.toFixed(2)}%, {formatValue(point.x)}</title>
            <circle cx={x(point.x)} cy={y(point.score)} r="13" fill="transparent" />
            {showFrontier && lineIds.has(point.model.model_name) && <circle cx={x(point.x)} cy={y(point.score)} r="9" fill="none" stroke={point.color} strokeWidth="1.5" />}
            {active === point.model.model_name && <circle cx={x(point.x)} cy={y(point.score)} r="11" fill="none" stroke="var(--surface-100)" strokeWidth="2" />}
            <circle cx={x(point.x)} cy={y(point.score)} r="6" fill={point.color} stroke="var(--surface-950)" strokeWidth="1.5" opacity={entries.length > 2 && (point.model.is_stale || !point.model.is_complete) ? 0.55 : 1} />
          </g>)}
        </svg>
      </div>
      <div className="mt-2 min-h-12 rounded-lg border border-surface-700/60 bg-surface-900 px-3 py-2 text-xs text-surface-400" aria-live="polite">
        {selected ? <>
          <span className="font-semibold text-surface-100">{selected.name} {selected.variant}</span>
          {' · '}{selected.score.toFixed(2)}% · {formatValue(selected.x)} · {status(selected.model.model_name)}
          <br />{selected.model.question_count.toLocaleString()} questions
          {!tokens && ` · Total cost ${money(selected.model.total_cost)}`}
          {!visibleIds.has(selected.model.model_name) && ' · Outside axis ranges'}
        </> : <>Hover or focus a point to inspect its score and {metricName}.</>}
      </div>
    </div>
  );
}
