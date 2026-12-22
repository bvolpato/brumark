import type { ModelRanking } from '../api';
import { baseModelName, modelVariant, reasoningEffortFromMetadata } from './modelVariant';
import type { ReasoningEffort } from './modelVariant';

export interface ParetoPoint {
  x: number;
  score: number;
}

export interface ParetoDomain {
  xMin: number;
  xMax: number;
  scoreMin: number;
  scoreMax: number;
}

export type ParetoMetric = 'cost' | 'tokens';
export type ParetoView = 'fit' | 'high' | 'full';
export type ParetoRangeDraft = Record<keyof ParetoDomain, string>;

const EFFORT_ORDER = ['none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max'] as const;
type RankedVariant = Pick<ModelRanking, 'model_name' | 'reasoning_effort'>;

export function rankedReasoningEffort(model: RankedVariant): ReasoningEffort {
  return model.reasoning_effort ?? reasoningEffortFromMetadata(model.model_name, null);
}

export function paretoModelKey(modelName: string): string {
  const variant = modelVariant(modelName);
  return variant ? `${baseModelName(modelName)}:${variant}` : baseModelName(modelName);
}

export function reasoningEffortSeries<T extends { model: RankedVariant }>(
  points: readonly T[],
): [string, T[]][] {
  const groups = new Map<string, Map<NonNullable<ReasoningEffort>, T>>();
  for (const point of points) {
    const effort = rankedReasoningEffort(point.model);
    if (!effort) continue;
    const key = paretoModelKey(point.model.model_name);
    const group = groups.get(key) ?? new Map();
    if (!group.has(effort)) group.set(effort, point);
    groups.set(key, group);
  }
  return [...groups].filter(([, efforts]) => efforts.size > 1)
    .map(([key, efforts]) => [key, EFFORT_ORDER.flatMap(effort => {
      const point = efforts.get(effort);
      return point ? [point] : [];
    })]);
}

export function paretoFrontier<T extends ParetoPoint>(points: readonly T[]): T[] {
  const valid = points.filter(point => Number.isFinite(point.x)
    && point.x >= 0 && Number.isFinite(point.score));
  return valid.filter(point => !valid.some(other =>
    other.x <= point.x && other.score >= point.score
    && (other.x < point.x || other.score > point.score)))
    .sort((a, b) => a.x - b.x || b.score - a.score);
}

export function frontierEnvelope<T extends ParetoPoint>(
  points: readonly T[], targetAnchors: number, xPosition: (x: number) => number,
): T[] {
  const frontier = paretoFrontier(points).filter((point, index, sorted) => index === 0
    || point.x !== sorted[index - 1].x || point.score !== sorted[index - 1].score);
  const anchors = [...frontier];
  const target = Math.max(2, Math.floor(targetAnchors));
  while (anchors.length > target) {
    let removable = -1;
    let smallestChange = Infinity;
    for (let index = 1; index < anchors.length - 1; index++) {
      const before = anchors[index - 1], after = anchors[index + 1];
      const left = xPosition(before.x), right = xPosition(after.x);
      if (!(right > left)) continue;
      const height = (x: number) => before.score
        + (xPosition(x) - left) / (right - left) * (after.score - before.score);
      if (frontier.some(point => point.x >= before.x && point.x <= after.x
        && point.score > height(point.x) + 1e-9)) continue;
      const change = Math.abs(height(anchors[index].x) - anchors[index].score) * (right - left);
      if (change < smallestChange) { removable = index; smallestChange = change; }
    }
    if (removable < 0) break;
    anchors.splice(removable, 1);
  }
  return anchors;
}

export function costPerProblem(model: {
  total_cost: number;
  question_count: number;
  pricing_available?: boolean;
}): number | null {
  if (!Number.isFinite(model.total_cost) || model.total_cost < 0
    || !Number.isFinite(model.question_count) || model.question_count <= 0
    || !(model.pricing_available ?? model.total_cost > 0)) return null;
  return model.total_cost / model.question_count;
}

export function paretoValue(
  model: Pick<ModelRanking, 'total_cost' | 'pricing_available' | 'question_count' | 'total_tokens'>,
  metric: ParetoMetric,
): number | null {
  if (metric === 'cost') return costPerProblem(model);
  if (!Number.isFinite(model.question_count) || model.question_count <= 0) return null;
  return Number.isFinite(model.total_tokens) && model.total_tokens > 0 ? model.total_tokens : null;
}

function fittedXRange(values: readonly number[]) {
  const positive = values.filter(x => Number.isFinite(x) && x > 0);
  if (!positive.length) return { min: 0.001, max: 1 };
  const lower = Math.log10(Math.min(...positive));
  const upper = Math.log10(Math.max(...positive));
  const padding = Math.max(0.08, (upper - lower) * 0.06);
  return { min: 10 ** (lower - padding), max: 10 ** (upper + padding) };
}

export function paretoViewDomain(points: readonly ParetoPoint[], view: ParetoView): ParetoDomain {
  const valid = points.filter(point => Number.isFinite(point.x) && point.x >= 0
    && Number.isFinite(point.score));
  const focused = view === 'high' ? valid.filter(point => point.score >= 80 && point.score <= 100) : valid;
  const range = fittedXRange((focused.length ? focused : valid).map(point => point.x));
  let scoreMin = view === 'high' ? 80 : 0;
  let scoreMax = 100;
  if (view === 'fit' && valid.length) {
    const min = Math.min(...valid.map(point => point.score));
    const max = Math.max(...valid.map(point => point.score));
    const padding = Math.max(2, (max - min) * 0.05);
    scoreMin = Math.max(0, Math.floor((min - padding) / 5) * 5);
    scoreMax = Math.min(100, Math.ceil((max + padding) / 5) * 5);
  }
  return { xMin: range.min, xMax: range.max, scoreMin, scoreMax };
}

export function parseParetoRanges(draft: ParetoRangeDraft): { domain: ParetoDomain | null; error: string | null } {
  const domain = {
    xMin: Number(draft.xMin), xMax: Number(draft.xMax),
    scoreMin: Number(draft.scoreMin), scoreMax: Number(draft.scoreMax),
  };
  if (Object.values(draft).some(value => value.trim() === '')
    || Object.values(domain).some(value => !Number.isFinite(value))) {
    return { domain: null, error: 'Enter a finite number for every axis bound.' };
  }
  if (domain.xMin <= 0 || domain.xMax <= domain.xMin) {
    return { domain: null, error: 'Enter positive x-axis bounds with a maximum greater than the minimum.' };
  }
  if (domain.scoreMin < 0 || domain.scoreMax > 100 || domain.scoreMax <= domain.scoreMin) {
    return { domain: null, error: 'Score bounds must be between 0 and 100, with max score greater than min score.' };
  }
  return { domain, error: null };
}

export function linearAxisTicks(min: number, max: number): number[] {
  const raw = (max - min) / 5;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 5, 10].find(value => value * magnitude >= raw) ?? 10) * magnitude;
  const ticks = [min];
  for (let index = 0; index < 10; index++) {
    const tick = (Math.ceil(min / step) + index) * step;
    if (tick >= max) break;
    if (tick - min >= (max - min) * 0.08 && max - tick >= (max - min) * 0.08) {
      ticks.push(Number(tick.toPrecision(10)));
    }
  }
  return [...ticks, max];
}

export function logAxis(values: readonly number[], bounds = fittedXRange(values)) {
  const { min, max } = bounds;
  const lower = Math.floor(Math.log10(min));
  const upper = Math.ceil(Math.log10(max));
  const ticks: number[] = [];
  const stride = Math.max(1, Math.ceil((upper - lower) / 6));
  const multiples = max / min <= 10 ? [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8]
    : upper - lower <= 3 ? [1, 2, 5] : [1];
  for (let exponent = lower; exponent <= upper; exponent += stride) {
    for (const multiple of multiples) {
      const tick = multiple * 10 ** exponent;
      if (tick > min && tick < max) ticks.push(tick);
    }
  }
  const candidates = ticks.length >= 2 ? ticks : linearAxisTicks(min, max).slice(1, -1);
  const spaced = candidates.filter(tick => logFraction(tick, bounds) > 0.09
    && logFraction(tick, bounds) < 0.91)
    .filter((tick, index, values) => index === 0
      || logFraction(tick, bounds) - logFraction(values[index - 1], bounds) > 0.09);
  return { min, max, ticks: [min, ...spaced, max], hasZero: values.includes(0) };
}

export function logFraction(x: number, axis: { min: number; max: number }): number {
  return (Math.log10(x) - Math.log10(axis.min)) / (Math.log10(axis.max) - Math.log10(axis.min));
}
