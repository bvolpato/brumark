import { chartModelName, modelNameAlias } from '../components/modelVariant';

export interface ModelNameRow {
  model_name: string;
}

export interface ModelFilterResult<T> {
  models: T[];
  error: string | null;
}

export function filterModels<T extends ModelNameRow>(
  models: T[],
  query: string,
): ModelFilterResult<T> {
  const pattern = query.trim();
  if (!pattern) return { models, error: null };

  try {
    const matcher = new RegExp(pattern, 'i');
    return {
      models: models.filter(model => [
        model.model_name,
        modelNameAlias(model.model_name),
        chartModelName(model.model_name),
      ].some(name => matcher.test(name))),
      error: null,
    };
  } catch (error) {
    return {
      models: [],
      error: error instanceof Error ? error.message : 'Invalid regular expression',
    };
  }
}
