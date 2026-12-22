import type { ModelRanking } from '../api';

export const DECISION_SCORE_HELP =
  'Score = 50% label accuracy + 50% probability quality (1 − normalized Brier loss). Failed answers receive zero credit.';

export function decisionScoreHelp(model: ModelRanking): string {
  const details = [DECISION_SCORE_HELP, ''];
  if (typeof model.accuracy === 'number' && Number.isFinite(model.accuracy)) {
    details.push(`Label accuracy: ${(model.accuracy * 100).toFixed(1)}% (${model.passed_count}/${model.question_count} correct)`);
  }
  if (typeof model.probability_score === 'number' && Number.isFinite(model.probability_score)) {
    details.push(`Probability quality: ${(model.probability_score * 100).toFixed(1)}%`);
  }
  if (typeof model.brier === 'number' && Number.isFinite(model.brier)) {
    details.push(`Normalized Brier loss: ${model.brier.toFixed(4)}`);
  }
  return details.join('\n').trim();
}

export const ADJUSTED_SCORE_REFERENCE_COST = 10;
export const ADJUSTED_SCORE_COST_FLOOR = 1;
export const ADJUSTED_SCORE_POINTS_PER_DECADE = 10;

export function costAdjustedScore(model: ModelRanking): number | null {
  if (!Number.isFinite(model.avg_score) || model.total_cost <= 0) {
    return null;
  }
  const effectiveCost = Math.max(model.total_cost, ADJUSTED_SCORE_COST_FLOOR);
  const costPenalty =
    ADJUSTED_SCORE_POINTS_PER_DECADE *
    Math.log10(effectiveCost / ADJUSTED_SCORE_REFERENCE_COST);
  return model.avg_score - costPenalty;
}

export const ADJUSTED_SCORE_HELP =
  `Cost-adjusted score = score - ${ADJUSTED_SCORE_POINTS_PER_DECADE} x ` +
  `log10(cost / $${ADJUSTED_SCORE_REFERENCE_COST}). Costs below ` +
  `$${ADJUSTED_SCORE_COST_FLOOR} use $${ADJUSTED_SCORE_COST_FLOOR}; ` +
  `unknown $0 costs show no adjusted score.`;
