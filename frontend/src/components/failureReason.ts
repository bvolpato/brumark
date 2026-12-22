export type FailureKind =
  | 'output_limit'
  | 'timeout'
  | 'provider_error'
  | 'run_error'
  | 'invalid_output'
  | 'wrong_answer'
  | 'empty_response'
  | 'refusal';

export interface FailureReason {
  kind: FailureKind;
  /** Short chip text, e.g. "Output limit reached". */
  label: string;
  /** Longer explanation for tooltips / placeholders. */
  detail: string;
  tone: 'warning' | 'error';
}

export interface FailureReasonInput {
  passed: boolean | null | undefined;
  response?: string | null;
  errorMessage?: string | null;
  metadata?: string | Record<string, unknown> | null;
  /** Pre-extracted `metadata.incomplete_reason` (used by the compare API). */
  incompleteReason?: string | null;
  outputTokens?: number | null;
  executionTime?: number | null;
}

const INFRA_KINDS: ReadonlySet<FailureKind> = new Set([
  'timeout',
  'provider_error',
  'run_error',
  'empty_response',
  'refusal',
]);

/** True when the failure was caused by the harness/provider rather than by a wrong answer. */
export function isInfrastructureFailure(reason: FailureReason | null): boolean {
  return reason !== null && INFRA_KINDS.has(reason.kind);
}

function parseMetadata(
  metadata: FailureReasonInput['metadata'],
): Record<string, unknown> | null {
  if (!metadata) return null;
  if (typeof metadata !== 'string') return metadata;
  try {
    const parsed = JSON.parse(metadata);
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

function firstLine(value: string): string {
  return value.split('\n').map(line => line.trim()).find(Boolean) || value.trim();
}

function formatTokens(tokens: number): string {
  return tokens.toLocaleString('en-US');
}

function formatSeconds(seconds: number): string {
  return Number.isInteger(seconds) ? `${seconds}s` : `${seconds.toFixed(0)}s`;
}

function incompleteReasonFrom(input: FailureReasonInput, error: string): string | null {
  if (input.incompleteReason) return input.incompleteReason;
  const metadata = parseMetadata(input.metadata);
  const fromMetadata = metadata?.incomplete_reason;
  if (typeof fromMetadata === 'string' && fromMetadata) return fromMetadata;
  const match = error.match(/^Incomplete response: (.+)/) || error.match(/incomplete output: (.+)/);
  return match ? match[1].trim() : null;
}

/**
 * Classify why a result did not pass. Returns null for passed results.
 *
 * Precedence matters: an output-cap row also carries a "Passed 0/N test cases"
 * line, so incomplete/timeout/provider signals are checked before test summaries.
 */
export function failureReason(input: FailureReasonInput): FailureReason | null {
  if (input.passed) return null;

  const error = (input.errorMessage || '').trim();
  const response = (input.response || '').trim();
  const outputTokens = input.outputTokens ?? null;

  const incomplete = incompleteReasonFrom(input, error);
  if (incomplete) {
    if (/^OpenAI provider failed:/i.test(incomplete)) {
      return {
        kind: 'provider_error',
        label: 'Provider error',
        detail: incomplete,
        tone: 'warning',
      };
    }
    if (/^(max_output_tokens|max_tokens|length)(?:$|[:\s])/i.test(incomplete)) {
      return {
        kind: 'output_limit',
        label: 'Output limit reached',
        detail: outputTokens
          ? `Response was cut off at the ${formatTokens(outputTokens)}-token output cap before the answer was complete`
          : 'Response was cut off by the max output token limit before the answer was complete',
        tone: 'warning',
      };
    }
    return {
      kind: 'run_error',
      label: 'Incomplete response',
      detail: `Response ended early (${incomplete})`,
      tone: 'warning',
    };
  }

  const providerResponse = parseMetadata(input.metadata)?.provider_response as
    | { stop_reason?: unknown; stop_details?: { explanation?: unknown } | null }
    | undefined;
  const refusal = error.match(/^Refusal \(category: ([^)\n]+)\)/);
  if (refusal) {
    const explanation = providerResponse?.stop_details?.explanation;
    return {
      kind: 'refusal',
      label: `Refused: ${refusal[1]}`,
      detail:
        typeof explanation === 'string' && explanation
          ? `Provider declined to answer: ${explanation}`
          : 'Provider declined to answer',
      tone: 'warning',
    };
  }

  const timeout = error.match(/^Timeout after (\d+) attempts? \((\d+)s each\)/);
  if (timeout) {
    const attempts = Number.parseInt(timeout[1], 10);
    const limit = Number.parseInt(timeout[2], 10);
    return {
      kind: 'timeout',
      label: 'Timed out',
      detail: `No response within the ${formatSeconds(limit)} problem time limit (${attempts} attempt${attempts === 1 ? '' : 's'})`,
      tone: 'warning',
    };
  }
  if (/timed out|timeout/i.test(error)) {
    return {
      kind: 'timeout',
      label: 'Timed out',
      detail: stripErrorPrefix(firstLine(error)),
      tone: 'warning',
    };
  }

  if (/^(Unexpected error|API error):/.test(error)) {
    const detail = stripErrorPrefix(firstLine(error));
    const providerSignal =
      /HTTP \d{3}|Client Error|Server Error|Failed after \d+ attempts|rate.?limit|overloaded|ended prematurely|quota|\b(4|5)\d{2}\b/i.test(
        error,
      );
    return {
      kind: providerSignal ? 'provider_error' : 'run_error',
      label: providerSignal ? 'Provider error' : 'Run error',
      detail,
      tone: 'warning',
    };
  }

  const tests = error.match(/Passed (\d+)\/(\d+) test cases/);
  if (tests && input.response === '') {
    const stopReason = providerResponse?.stop_reason;
    const tokens = outputTokens ? ` after ${formatTokens(outputTokens)} output tokens` : '';
    return {
      kind: 'empty_response',
      label: 'Empty response',
      detail:
        typeof stopReason === 'string'
          ? `No answer text${tokens} (stop reason: ${stopReason})`
          : `No answer text${tokens}; stop reason was not recorded`,
      tone: 'warning',
    };
  }
  if (tests) {
    return {
      kind: 'wrong_answer',
      label: `${tests[1]}/${tests[2]} tests passed`,
      detail: firstLine(error),
      tone: 'error',
    };
  }

  if (/^(DDSQL must contain|Could not execute DDSQL|Response is not a valid)/.test(error)) {
    return {
      kind: 'invalid_output',
      label: 'Invalid output',
      detail: firstLine(error),
      tone: 'error',
    };
  }

  if (error) {
    return {
      kind: 'wrong_answer',
      label: 'Wrong answer',
      detail: firstLine(error),
      tone: 'error',
    };
  }

  if (!response) {
    return {
      kind: 'empty_response',
      label: 'Empty response',
      detail: 'The model returned no output',
      tone: 'warning',
    };
  }

  return {
    kind: 'wrong_answer',
    label: 'Wrong answer',
    detail: 'Response did not match the expected answer',
    tone: 'error',
  };
}

function stripErrorPrefix(line: string): string {
  return line
    .replace(/^(Unexpected error|API error):\s*/, '')
    .replace(/^Failed after \d+ attempts?:\s*/, '');
}

/** Placeholder for an empty response body that explains why it is empty. */
export function noResponsePlaceholder(reason: FailureReason | null): string {
  if (!reason) return '(no response)';
  return `(no response — ${reason.label.toLowerCase()}: ${reason.detail})`;
}
