import type { ModelRanking } from '../api';
import { modelNameAlias } from '../components/modelVariant';
import { costAdjustedScore } from './rankingValue';

export type RankingSortKey =
  | 'rank'
  | 'model'
  | 'score'
  | 'value'
  | 'passed'
  | 'tokens'
  | 'speed'
  | 'time'
  | 'errors'
  | 'cost'
  | 'date';

export type RankingSortDirection = 'asc' | 'desc';

export interface RankingSortState {
  key: RankingSortKey;
  direction: RankingSortDirection;
}

export const DEFAULT_RANKING_SORT: RankingSortState = {
  key: 'rank',
  direction: 'asc',
};

function groupCompare(a: ModelRanking, b: ModelRanking): number {
  if (a.is_stale !== b.is_stale) return a.is_stale ? 1 : -1;
  if (a.is_complete !== b.is_complete) return a.is_complete ? -1 : 1;
  return 0;
}

function scoreRank(
  model: ModelRanking,
  scoreRankByModel: ReadonlyMap<string, number>,
): number {
  return scoreRankByModel.get(model.model_name) ?? Number.MAX_SAFE_INTEGER;
}

function valueForSort(
  model: ModelRanking,
  key: RankingSortKey,
  scoreRankByModel: ReadonlyMap<string, number>,
): number | string | null {
  switch (key) {
    case 'rank':
      return scoreRank(model, scoreRankByModel);
    case 'model':
      return modelNameAlias(model.model_name);
    case 'score':
      return model.avg_score;
    case 'value':
      return costAdjustedScore(model);
    case 'passed':
      return model.passed_count;
    case 'tokens':
      return model.total_tokens;
    case 'speed':
      return (model.decisions_per_second ?? model.tokens_per_second) > 0 ? (model.decisions_per_second ?? model.tokens_per_second) : null;
    case 'time':
      return model.avg_execution_time > 0 ? model.avg_execution_time : null;
    case 'errors':
      return model.error_rate;
    case 'cost':
      return model.total_cost > 0 ? model.total_cost : null;
    case 'date':
      return Number.isNaN(Date.parse(model.latest_run))
        ? null
        : Date.parse(model.latest_run);
  }
}

function compareNullableValues(
  a: number | string | null,
  b: number | string | null,
  direction: RankingSortDirection,
): number {
  if (a === null && b === null) return 0;
  if (a === null) return 1;
  if (b === null) return -1;

  let result: number;
  if (typeof a === 'string' || typeof b === 'string') {
    result = String(a).localeCompare(String(b));
  } else {
    result = a - b;
  }
  return direction === 'asc' ? result : -result;
}

export function sortRanking(
  models: readonly ModelRanking[],
  sort: RankingSortState,
  scoreRankByModel: ReadonlyMap<string, number>,
  groupByRunStatus = true,
): ModelRanking[] {
  return [...models].sort((a, b) => {
    const groupResult = groupByRunStatus ? groupCompare(a, b) : 0;
    if (groupResult !== 0) return groupResult;

    const valueResult = compareNullableValues(
      valueForSort(a, sort.key, scoreRankByModel),
      valueForSort(b, sort.key, scoreRankByModel),
      sort.direction,
    );
    if (valueResult !== 0) return valueResult;

    return (
      scoreRank(a, scoreRankByModel) - scoreRank(b, scoreRankByModel) ||
      a.model_name.localeCompare(b.model_name)
    );
  });
}

export function defaultSortDirectionFor(key: RankingSortKey): RankingSortDirection {
  return ['rank', 'model', 'time', 'errors', 'cost'].includes(key) ? 'asc' : 'desc';
}
