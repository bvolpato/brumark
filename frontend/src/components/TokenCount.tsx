import { formatTokenBreakdown, type TokenUsage } from './tokenUsage';

interface TokenCountProps extends TokenUsage {
  className?: string;
}

export function TokenCount({ className = '', ...usage }: TokenCountProps) {
  const breakdown = formatTokenBreakdown(usage);

  return (
    <span
      className={`cursor-help border-b border-dotted border-surface-500/70 ${className}`}
      title={breakdown}
      aria-label={breakdown.replaceAll('\n', ', ')}
      tabIndex={0}
    >
      {usage.totalTokens.toLocaleString()}
    </span>
  );
}
