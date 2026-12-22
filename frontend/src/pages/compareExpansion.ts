export function areAllProblemsExpanded(
  problemNames: string[],
  expandedProblems: ReadonlySet<string>,
): boolean {
  return (
    problemNames.length > 0 &&
    problemNames.every(problemName => expandedProblems.has(problemName))
  );
}

export function toggleAllProblemsExpanded(
  problemNames: string[],
  expandedProblems: ReadonlySet<string>,
): Set<string> {
  const next = new Set(expandedProblems);
  const collapse = areAllProblemsExpanded(problemNames, expandedProblems);

  for (const problemName of problemNames) {
    if (collapse) {
      next.delete(problemName);
    } else {
      next.add(problemName);
    }
  }

  return next;
}
