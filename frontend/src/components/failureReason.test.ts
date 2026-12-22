import { describe, expect, it } from 'vitest';
import { failureReason, isInfrastructureFailure, noResponsePlaceholder } from './failureReason';

describe('failureReason', () => {
  it('returns null for passed results', () => {
    expect(failureReason({ passed: true, errorMessage: 'Passed 3/3 test cases.' })).toBeNull();
  });

  it('classifies output-cap rows before their test summary line', () => {
    const reason = failureReason({
      passed: false,
      response: '',
      errorMessage: "Incomplete response: max_output_tokens\nPassed 0/4 test cases.\nTest 1: expected 'x', got ''",
      metadata: JSON.stringify({ incomplete_reason: 'max_output_tokens' }),
      outputTokens: 128000,
    });
    expect(reason?.kind).toBe('output_limit');
    expect(reason?.label).toBe('Output limit reached');
    expect(reason?.detail).toContain('128,000-token output cap');
    expect(isInfrastructureFailure(reason)).toBe(false);
  });

  it('uses pre-extracted incomplete reason from the compare API', () => {
    const reason = failureReason({ passed: false, incompleteReason: 'max_output_tokens' });
    expect(reason?.kind).toBe('output_limit');
  });

  it.each(['metadata', 'compare', 'error'])('identifies terminal OpenAI provider failures from %s', source => {
    const detail = 'OpenAI provider failed: server_error: Please include request ID wfr_example';
    const reason = failureReason({
      passed: false,
      errorMessage: `Incomplete response: ${detail}\nPassed 0/3 test cases.`,
      metadata: source === 'metadata' ? { incomplete_reason: detail } : undefined,
      incompleteReason: source === 'compare' ? detail : undefined,
    });
    expect(reason?.kind).toBe('provider_error');
    expect(reason?.label).toBe('Provider error');
    expect(reason?.detail).toBe(detail);
    expect(isInfrastructureFailure(reason)).toBe(true);
  });

  it.each([
    'OpenAI stream ended before a terminal response (request_id=req_example)',
    'OpenAI stream interrupted (RemoteProtocolError): Too little data for declared Content-Length',
  ])('retains transport details without misclassifying them: %s', detail => {
    const reason = failureReason({ passed: false, errorMessage: `Incomplete response: ${detail}` });
    expect(reason?.kind).toBe('run_error');
    expect(reason?.detail).toContain(detail);
  });

  it('classifies harness timeouts with the configured limit', () => {
    const reason = failureReason({
      passed: false,
      errorMessage: 'Timeout after 3 attempts (3600s each)',
      executionTime: 3600,
    });
    expect(reason?.kind).toBe('timeout');
    expect(reason?.detail).toBe('No response within the 3600s problem time limit (3 attempts)');
  });

  it('classifies provider failures and strips wrapper prefixes', () => {
    const reason = failureReason({
      passed: false,
      errorMessage: 'Unexpected error: Failed after 1 attempts: openrouter HTTP 402: {"error":"credits"}',
    });
    expect(reason?.kind).toBe('provider_error');
    expect(reason?.label).toBe('Provider error');
    expect(reason?.detail).toBe('openrouter HTTP 402: {"error":"credits"}');
  });

  it('keeps internal exceptions separate from provider errors', () => {
    const reason = failureReason({
      passed: false,
      errorMessage: 'Unexpected error: the JSON object must be str, bytes or bytearray, not NoneType',
    });
    expect(reason?.kind).toBe('run_error');
  });

  it('reports wrong answers with their test summary', () => {
    const reason = failureReason({
      passed: false,
      response: 'def f(): ...',
      errorMessage: "Passed 2/3 test cases.\nTest 3: expected '1', got '2'",
    });
    expect(reason?.kind).toBe('wrong_answer');
    expect(reason?.label).toBe('2/3 tests passed');
    expect(isInfrastructureFailure(reason)).toBe(false);
  });

  it('flags unparseable Datadog/markdown output as invalid output', () => {
    expect(
      failureReason({ passed: false, errorMessage: 'DDSQL must contain one read-only SELECT statement' })?.kind,
    ).toBe('invalid_output');
    expect(
      failureReason({ passed: false, errorMessage: 'Response is not a valid standalone Markdown table' })?.kind,
    ).toBe('invalid_output');
  });

  it('labels empty responses without an error as empty', () => {
    expect(failureReason({ passed: false, response: '' })?.kind).toBe('empty_response');
  });

  it('labels provider refusals with their classification', () => {
    const reason = failureReason({
      passed: false,
      response: '',
      errorMessage: "Refusal (category: bio)\nPassed 0/5 test cases.\nTest 1: expected 'x', got ''",
      metadata: JSON.stringify({
        provider_response: {
          stop_reason: 'refusal',
          stop_details: { type: 'refusal', category: 'bio', explanation: 'declined' },
        },
      }),
    });
    expect(reason?.kind).toBe('refusal');
    expect(reason?.label).toBe('Refused: bio');
    expect(reason?.detail).toBe('Provider declined to answer: declined');
    expect(isInfrastructureFailure(reason)).toBe(true);
  });

  it('reports empty answers with a test summary as empty, not wrong', () => {
    const legacy = failureReason({
      passed: false,
      response: '',
      errorMessage: "Passed 0/3 test cases.\nTest 1: expected '1', got ''",
      outputTokens: 96597,
    });
    expect(legacy?.kind).toBe('empty_response');
    expect(legacy?.detail).toBe('No answer text after 96,597 output tokens; stop reason was not recorded');

    const recorded = failureReason({
      passed: false,
      response: '',
      errorMessage: "Passed 0/3 test cases.\nTest 1: expected '1', got ''",
      metadata: { provider_response: { stop_reason: 'end_turn' } },
      outputTokens: 0,
    });
    expect(recorded?.detail).toBe('No answer text (stop reason: end_turn)');
  });

  it('builds an explanatory placeholder for empty responses', () => {
    const reason = failureReason({ passed: false, incompleteReason: 'max_output_tokens', outputTokens: 128000 });
    expect(noResponsePlaceholder(reason)).toBe(
      '(no response — output limit reached: Response was cut off at the 128,000-token output cap before the answer was complete)',
    );
    expect(noResponsePlaceholder(null)).toBe('(no response)');
    expect(
      noResponsePlaceholder(
        failureReason({ passed: false, response: '', errorMessage: 'Refusal (category: cyber)' }),
      ),
    ).toBe('(no response — refused: cyber: Provider declined to answer)');
  });
});
