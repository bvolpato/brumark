export interface TokenUsage {
  totalTokens: number;
  inputTokens: number;
  cachedInputTokens: number;
  outputTokens: number;
  reasoningTokens: number;
  detailsAvailable: boolean;
  detailsComplete?: boolean;
}

function formatCount(value: number): string {
  return value.toLocaleString('en-US');
}

export function formatTokenBreakdown(usage: TokenUsage): string {
  const lines = [
    `Total: ${formatCount(usage.totalTokens)} (input + output)`,
    `Input: ${formatCount(usage.inputTokens)}`,
    `Output: ${formatCount(usage.outputTokens)}`,
  ];

  if (!usage.detailsAvailable) {
    lines.push('Cached input: N/A', 'Reasoning output: N/A');
    return lines.join('\n');
  }

  const partialPrefix = usage.detailsComplete === false ? '>=' : '';
  const partialSuffix = usage.detailsComplete === false ? ' (partial)' : '';
  lines.push(
    `Cached input: ${partialPrefix}${formatCount(usage.cachedInputTokens)}${partialSuffix} (included in input)`,
    `Reasoning output: ${partialPrefix}${formatCount(usage.reasoningTokens)}${partialSuffix} (included in output)`,
  );
  return lines.join('\n');
}
