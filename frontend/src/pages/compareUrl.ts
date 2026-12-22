export const BASE_RUN_PARAM = 'base';
export const COMPARE_RUN_PARAM = 'compare';

export function updateCompareParam(
  current: URLSearchParams,
  parameter: string,
  value: string | null,
): URLSearchParams {
  const next = new URLSearchParams(current);
  if (value) {
    next.set(parameter, value);
  } else {
    next.delete(parameter);
  }
  return next;
}

export function removeInvalidCompareRuns(
  current: URLSearchParams,
  validRunSlugs: Set<string>,
): URLSearchParams | null {
  const next = new URLSearchParams(current);
  let changed = false;

  for (const parameter of [BASE_RUN_PARAM, COMPARE_RUN_PARAM]) {
    const value = next.get(parameter);
    if (value && !validRunSlugs.has(value)) {
      next.delete(parameter);
      changed = true;
    }
  }

  return changed ? next : null;
}
