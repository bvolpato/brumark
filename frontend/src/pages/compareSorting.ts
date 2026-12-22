export type DeltaSortDirection = 'asc' | 'desc';

export interface DeltaComparison {
  problem_name: string;
  delta: number;
}

export function sortByDelta<T extends DeltaComparison>(
  problems: T[],
  direction: DeltaSortDirection,
): T[] {
  const multiplier = direction === 'asc' ? 1 : -1;
  return [...problems].sort(
    (a, b) =>
      (a.delta - b.delta) * multiplier ||
      a.problem_name.localeCompare(b.problem_name),
  );
}
