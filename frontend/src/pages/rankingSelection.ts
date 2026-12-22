import type { ModelRanking } from '../api';

export function setModelsSelected(
  selection: ReadonlySet<string>,
  modelNames: readonly string[],
  checked: boolean,
): Set<string> {
  const next = new Set(selection);
  for (const name of modelNames) {
    if (checked) next.add(name);
    else next.delete(name);
  }
  return next;
}

export function selectedModelsForPlot<T extends Pick<ModelRanking, 'model_name' | 'avg_score'>>(
  models: readonly T[],
  selection: ReadonlySet<string>,
): T[] {
  return models
    .filter(model => selection.has(model.model_name))
    .sort((a, b) => b.avg_score - a.avg_score || a.model_name.localeCompare(b.model_name));
}
