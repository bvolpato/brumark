interface RunCompletionBadgeProps {
  isComplete: boolean;
  recorded: number;
  expected: number;
  incomplete: number;
  outputLimited: number;
}

export function RunCompletionBadge({
  isComplete,
  recorded,
  expected,
  incomplete,
  outputLimited,
}: RunCompletionBadgeProps) {
  if (isComplete) {
    return outputLimited > 0 ? (
      <span
        className="inline-flex items-center rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-amber-300"
        title={`${outputLimited} response${outputLimited === 1 ? '' : 's'} reached the output limit and ${outputLimited === 1 ? 'was' : 'were'} scored`}
      >
        {outputLimited} output-limited
      </span>
    ) : null;
  }

  const needsRetry = Math.max(incomplete - outputLimited, 0);

  return (
    <span
      className="inline-flex items-center rounded-full border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-sky-300"
      title={`Partial benchmark run: ${recorded}/${expected} questions recorded${needsRetry ? `; ${needsRetry} ${needsRetry === 1 ? 'needs' : 'need'} retry` : ''}${outputLimited > 0 ? `; ${outputLimited} response${outputLimited === 1 ? '' : 's'} reached the output limit and ${outputLimited === 1 ? 'was' : 'were'} scored` : ''}`}
    >
      partial {recorded}/{expected}{needsRetry > 0 && ` · ${needsRetry} to retry`}{outputLimited > 0 && ` · ${outputLimited} output-limited`}
    </span>
  );
}
