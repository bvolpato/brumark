import { describe, expect, it } from 'vitest';
import {
  costPerProblem, frontierEnvelope, linearAxisTicks, logAxis, logFraction,
  paretoFrontier, paretoValue, paretoViewDomain, parseParetoRanges, reasoningEffortSeries,
} from './rankingPareto';
import type { ReasoningEffort } from './modelVariant';

describe('Pareto frontier', () => {
  it('connects available efforts in order within each provider and benchmark mode', () => {
    const point = (name: string, x: number, effort: ReasoningEffort = null) => ({
      model: { model_name: name, reasoning_effort: effort },
      x,
    });
    const high = point('provider-a/example:high', 7);
    const low = point('provider-a/example:low', 2);
    const xhigh = point('provider-a/example:xhigh', 6);
    const baseline = point('provider-a/example', 1, 'none');
    const codeHigh = point('provider-a/example:high:code', 9);
    const codeLow = point('provider-a/example:low:code', 3);
    const otherProvider = point('provider-b/example:medium', 5);
    const otherMode = point('provider-a/example:medium:code-ptc', 8);

    expect(reasoningEffortSeries([high, codeHigh, xhigh, otherProvider, otherMode, low, codeLow, baseline]))
      .toEqual([
        ['provider-a/example', [baseline, low, high, xhigh]],
        ['provider-a/example:code', [codeLow, codeHigh]],
      ]);
  });

  it('removes dominated points, including cost and score ties, without changing input', () => {
    const points = [
      { id: 'best', x: 3, score: 95 },
      { id: 'dominated', x: 2, score: 70 },
      { id: 'cheap', x: 1, score: 80 },
      { id: 'same-x-worse', x: 1, score: 60 },
      { id: 'same-score-costlier', x: 4, score: 95 },
      { id: 'middle', x: 2, score: 90 },
    ];
    const original = [...points];
    expect(paretoFrontier(points).map(point => point.id)).toEqual(['cheap', 'middle', 'best']);
    expect(points).toEqual(original);
  });

  it('keeps equivalent models and genuine free points, excluding invalid costs', () => {
    const points = [
      { id: 'free', x: 0, score: 40 },
      { id: 'a', x: 1, score: 80 },
      { id: 'b', x: 1, score: 80 },
      { id: 'negative', x: -1, score: 100 },
      { id: 'missing', x: NaN, score: 100 },
      { id: 'infinite', x: Infinity, score: 100 },
    ];
    expect(paretoFrontier(points).map(point => point.id)).toEqual(['free', 'a', 'b']);
    expect(paretoFrontier([])).toEqual([]);
  });

  it('distinguishes configured free pricing from missing pricing', () => {
    expect(costPerProblem({ total_cost: 0, question_count: 306, pricing_available: true })).toBe(0);
    expect(costPerProblem({ total_cost: 0, question_count: 306, pricing_available: false })).toBeNull();
    expect(costPerProblem({ total_cost: 0, question_count: 306 })).toBeNull();
    expect(costPerProblem({ total_cost: -1, question_count: 306, pricing_available: true })).toBeNull();
  });

  it('uses completed problem count instead of per-run cost or corpus size', () => {
    expect(costPerProblem({ total_cost: 30.6, question_count: 306 })).toBeCloseTo(0.1);
    expect(costPerProblem({ total_cost: 10, question_count: 20 })).toBe(0.5);
    expect(costPerProblem({ total_cost: 10, question_count: 0 })).toBeNull();
  });

  it('uses the full token count even when pricing and token details are unavailable', () => {
    const model = {
      question_count: 304, total_tokens: 678586, token_details_available: false,
      total_cost: 0, pricing_available: false,
    };
    expect(paretoValue(model, 'tokens')).toBe(678586);
    expect(paretoValue(model, 'cost')).toBeNull();
    expect(paretoValue({ ...model, total_cost: 30.4, pricing_available: true }, 'cost')).toBeCloseTo(0.1);
  });

  it('omits empty runs and unavailable token totals from the token axis', () => {
    const model = { question_count: 1, total_cost: 1, total_tokens: 100 };
    expect(paretoValue({ ...model, question_count: 0 }, 'tokens')).toBeNull();
    for (const total_tokens of [0, -1, NaN, Infinity]) {
      expect(paretoValue({ ...model, total_tokens }, 'tokens')).toBeNull();
    }
  });
});

describe('logarithmic x-axis', () => {
  it('spaces equal cost ratios equally without piling off-screen points onto chart bounds', () => {
    const axis = logAxis([0.001, 0.01, 0.1]);
    const positions = [0.001, 0.01, 0.1].map(x => logFraction(x, axis));
    expect(positions[1] - positions[0]).toBeCloseTo(positions[2] - positions[1]);
    expect(logFraction(axis.min / 10, axis)).toBeLessThan(0);
    expect(logFraction(axis.max * 10, axis)).toBeGreaterThan(1);
    expect(axis.ticks.every(tick => tick > 0 && tick >= axis.min && tick <= axis.max)).toBe(true);
  });

  it('keeps zero separate and gives single, all-free and empty selections a valid domain', () => {
    for (const values of [[], [0], [0.01], [0, 0.01, NaN, Infinity, -1]]) {
      const axis = logAxis(values);
      expect(axis.min).toBeGreaterThan(0);
      expect(axis.max).toBeGreaterThan(axis.min);
      expect(axis.hasZero).toBe(values.includes(0));
      expect(axis.ticks).not.toContain(0);
    }
  });
});

describe('axis range presets and custom bounds', () => {
  const points = [{ x: 0.001, score: 30 }, { x: 0.08, score: 90 }, { x: 0.2, score: 95 }];

  it('fits measured extents with padding instead of rounding out to whole cost decades', () => {
    const domain = paretoViewDomain(points, 'fit');
    expect(domain.xMin).toBeLessThan(0.001);
    expect(domain.xMin).toBeGreaterThan(0.0001);
    expect(domain.xMax).toBeGreaterThan(0.2);
    expect(domain.xMax).toBeLessThan(1);
    expect(domain.scoreMin).toBe(25);
    expect(domain.scoreMax).toBe(100);
  });

  it('fits high-score costs to the focused subset and offers the full score scale', () => {
    const high = paretoViewDomain(points, 'high');
    expect(high.scoreMin).toBe(80);
    expect(high.scoreMax).toBe(100);
    expect(high.xMin).toBeGreaterThan(0.01);
    expect(high.xMin).toBeLessThan(0.08);
    expect(paretoViewDomain(points, 'full').scoreMin).toBe(0);
    expect(paretoViewDomain([{ x: 0.01, score: 30 }], 'high').xMin).toBeGreaterThan(0);
  });

  it('keeps empty, free and identical-score selections on valid ranges', () => {
    for (const selection of [[], [{ x: 0, score: 100 }], [{ x: 0.01, score: 0 }]]) {
      const domain = paretoViewDomain(selection, 'fit');
      expect(domain.xMin).toBeGreaterThan(0);
      expect(domain.xMax).toBeGreaterThan(domain.xMin);
      expect(domain.scoreMax).toBeGreaterThan(domain.scoreMin);
    }
  });

  it('validates custom log ranges without treating blank inputs as zero', () => {
    const draft = { xMin: '0.08', xMax: '0.25', scoreMin: '90', scoreMax: '97' };
    expect(parseParetoRanges(draft)).toEqual({
      domain: { xMin: 0.08, xMax: 0.25, scoreMin: 90, scoreMax: 97 }, error: null,
    });
    for (const invalid of [
      { xMin: '' }, { xMin: '0' }, { xMax: '0.01' }, { xMax: 'Infinity' },
      { scoreMin: '-1' }, { scoreMax: '101' }, { scoreMax: '90' },
    ]) {
      expect(parseParetoRanges({ ...draft, ...invalid }).domain).toBeNull();
      expect(parseParetoRanges({ ...draft, ...invalid }).error).toBeTruthy();
    }
  });

  it('labels boundaries and useful intermediate ticks for narrow custom ranges', () => {
    const ticks = linearAxisTicks(90, 97);
    expect(ticks[0]).toBe(90);
    expect(ticks.at(-1)).toBe(97);
    expect(ticks.length).toBeGreaterThan(2);
    expect(logAxis([0.09, 0.1], { min: 0.09, max: 0.1 }).ticks.length).toBeGreaterThan(2);
  });
});

describe('sparse frontier envelope', () => {
  const position = (x: number) => Math.log10(x);
  function encloses(points: { x: number; score: number }[], anchors: { x: number; score: number }[]) {
    return points.every(point => {
      if (point.x >= anchors.at(-1)!.x) return point.score <= anchors.at(-1)!.score;
      const right = anchors.findIndex(anchor => anchor.x > point.x);
      if (right <= 0) return point.score <= anchors[0].score;
      const a = anchors[right - 1], b = anchors[right];
      const height = a.score + (position(point.x) - position(a.x))
        / (position(b.x) - position(a.x)) * (b.score - a.score);
      return point.score <= height + 1e-9;
    });
  }

  it('uses five measured anchors and keeps other points under the envelope without moving them', () => {
    const points = [20, 40, 42, 45, 48, 80, 81, 82, 90].map((score, index) => ({ x: 10 ** index, score }));
    points.push({ x: 1000, score: 25 });
    const original = points.map(point => ({ ...point }));
    const anchors = frontierEnvelope(points, 5, position);
    expect(anchors).toHaveLength(5);
    expect(anchors[0]).toBe(points[0]);
    expect(anchors.at(-1)).toBe(points[8]);
    expect(anchors.every(anchor => points.includes(anchor))).toBe(true);
    expect(encloses(points, anchors)).toBe(true);
    expect(points).toEqual(original);
  });

  it('retains essential bends when fewer anchors would put measured points above the envelope', () => {
    const points = [0, 1, 2, 3, 4, 5].map(index => ({ x: 10 ** index, score: Math.sqrt(index) * 30 }));
    const anchors = frontierEnvelope(points, 5, position);
    expect(anchors).toHaveLength(6);
    expect(encloses(points, anchors)).toBe(true);
  });

  it('handles empty, equivalent and free models using their separate-column positions', () => {
    expect(frontierEnvelope([], 5, position)).toEqual([]);
    const free = { x: 0, score: 20 };
    const paid = { x: 1, score: 80 };
    expect(frontierEnvelope([free, paid, { ...paid }], 5, x => x === 0 ? -1 : position(x)))
      .toEqual([free, paid]);
  });
});
