import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { DecisionAnswerSection, DecisionPromptContent } from './DecisionResult';
import { parseDecisionMetrics, parseDecisionPrompt } from './decisionPresentation';

function promptFor(type: 'score' | 'choice' | 'predicate') {
  const question = type === 'score'
    ? { type, instructions: 'Count the gates.', levels: Array.from({ length: 7 }, (_, i) => ({ label: `${i} gates pass`, description: `Exactly ${i}.` })) }
    : type === 'choice'
      ? { type, instructions: 'Pick the handler.', choices: [{ value: 'technical', description: 'Product failures.' }, { value: 'billing', description: 'Payments.' }] }
      : { type, instructions: 'Does this help?' };
  const prompt = parseDecisionPrompt(JSON.stringify({
    question,
    state: { checks: [{ name: 'unit', enabled: false, count: 0, sha: null }, { name: 'build', sha: 'abc' }], gate_rules: ['Use the exact SHA.'], empty_rows: [{}], empty_values: [] },
  }));
  if (!prompt) throw new Error('Invalid fixture');
  return prompt;
}

describe('decision presentation', () => {
  it('separates the modal score level, mean score, expected level, and confidence', () => {
    const prompt = promptFor('score');
    const metrics = parseDecisionMetrics({
      predicted: 2, expected: 3, value: 2.5, confidence: 0.69,
      probabilities: { 0: 0, 1: 0.02, 2: 0.5, 3: 0.44, 4: 0.04, 5: 0, 6: 0 },
    }, prompt);
    expect(metrics).not.toBeNull();
    const html = renderToStaticMarkup(<DecisionAnswerSection prompt={prompt} metrics={metrics!} rationale="Three gates pass." />);
    expect(html).toContain('Most likely level</dt><dd');
    expect(html).toContain('>2 gates pass</dd>');
    expect(html).toContain('>3 gates pass</dd>');
    expect(html).toContain('>2.50</dd>');
    expect(html).toContain('>69.0%</dd>');
    expect(html).toContain('aria-label="2 gates pass probability" aria-valuenow="50"');
    expect(html).toContain('aria-label="3 gates pass probability" aria-valuenow="44"');
    expect(html).toContain('Three gates pass.');
  });

  it('renders supplied records as tables without losing false, zero, null, or absent fields', () => {
    const html = renderToStaticMarkup(<DecisionPromptContent prompt={promptFor('score')} />);
    expect(html).toContain('<table');
    expect(html).toContain('>false</td>');
    expect(html).toContain('>0</td>');
    expect(html).toContain('>null</td>');
    expect(html).toContain('Not supplied');
    expect(html).toContain('Use the exact SHA.');
    expect(html).toContain('>[\n  {}\n]</pre>');
    expect(html).toContain('>[]</pre>');
  });

  it.each(['choice', 'predicate'] as const)('renders %s probabilities in rubric order and preserves zero confidence', type => {
    const prompt = promptFor(type);
    const metrics = parseDecisionMetrics(type === 'choice'
      ? { predicted: 'billing', expected: 'technical', value: 'billing', confidence: 0, probabilities: { billing: 0.7, technical: 0.3 }, expected_probabilities: { billing: 0.4, technical: 0.6 } }
      : { predicted: false, expected: true, value: 0.2, confidence: 0, probabilities: { true: 0.2, false: 0.8 } }, prompt);
    const html = renderToStaticMarkup(<DecisionAnswerSection prompt={prompt} metrics={metrics!} rationale={null} />);
    expect(html).toContain('>0.0%</dd>');
    expect(html).not.toContain('Mean score');
    const first = type === 'choice' ? 'technical' : 'No';
    const second = type === 'choice' ? 'billing' : 'Yes';
    expect(html.indexOf(`aria-label="${first} probability"`)).toBeLessThan(html.indexOf(`aria-label="${second} probability"`));
    if (type === 'choice') {
      expect(html).toContain('Expected modal label');
      expect(html).toContain('Gold probability: 60.0%');
    }
  });

  it('leaves malformed prompts and incomplete distributions to the raw view', () => {
    expect(parseDecisionPrompt('not JSON')).toBeNull();
    expect(parseDecisionPrompt('{"question":null}')).toBeNull();
    const prompt = promptFor('predicate');
    expect(parseDecisionMetrics({ predicted: true, expected: false, value: 0.8, probabilities: { true: 0.8 } }, prompt)).toBeNull();
  });
});
