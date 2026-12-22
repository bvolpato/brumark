export interface DecisionOption {
  value: string;
  label: string;
  description: string;
}

export interface DecisionPrompt {
  type: 'choice' | 'predicate' | 'score';
  instructions: string;
  options: DecisionOption[];
  state: unknown;
}

export interface DecisionMetrics {
  predicted: string | number | boolean;
  expected: string | number | boolean;
  value: string | number;
  confidence: number | null;
  probabilities: Record<string, number>;
  expectedProbabilities: Record<string, number> | null;
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function decisionValueText(value: unknown): string {
  return typeof value === 'string' ? value : JSON.stringify(value, null, 2) ?? '';
}

export function prettyJson(value: string): string {
  try {
    return JSON.stringify(JSON.parse(value), null, 2);
  } catch {
    return value;
  }
}

export function parseDecisionPrompt(value: string): DecisionPrompt | null {
  try {
    const root: unknown = JSON.parse(value);
    if (!isRecord(root) || !isRecord(root.question) || !('state' in root)) return null;
    const question = root.question;
    if (typeof question.instructions !== 'string') return null;
    let options: DecisionOption[];
    if (question.type === 'predicate') {
      options = [
        { value: 'false', label: 'No', description: '' },
        { value: 'true', label: 'Yes', description: '' },
      ];
    } else if (question.type === 'choice' && Array.isArray(question.choices)) {
      if (!question.choices.every(option => isRecord(option) && typeof option.value === 'string')) return null;
      options = question.choices.map(option => ({
        value: option.value,
        label: option.value,
        description: decisionValueText(option.description ?? ''),
      }));
    } else if (question.type === 'score' && Array.isArray(question.levels)) {
      if (!question.levels.every(isRecord)) return null;
      options = question.levels.map((level, index) => ({
        value: String(index),
        label: typeof level.label === 'string' ? level.label : `Level ${index}`,
        description: decisionValueText(level.description ?? ''),
      }));
    } else return null;
    if (options.length < 2 || new Set(options.map(option => option.value)).size !== options.length) return null;
    return { type: question.type, instructions: question.instructions, options, state: root.state };
  } catch {
    return null;
  }
}

function probabilityMap(value: unknown, options: DecisionOption[]): Record<string, number> | null {
  if (!isRecord(value) || Object.keys(value).length !== options.length) return null;
  const entries: [string, number][] = [];
  for (const option of options) {
    const probability = value[option.value];
    if (typeof probability !== 'number' || !Number.isFinite(probability) || probability < 0 || probability > 1) return null;
    entries.push([option.value, probability]);
  }
  return Object.fromEntries(entries);
}

function isDecisionLabel(value: unknown): value is string | number | boolean {
  return typeof value === 'string' || typeof value === 'boolean' || (typeof value === 'number' && Number.isFinite(value));
}

export function parseDecisionMetrics(value: unknown, prompt: DecisionPrompt): DecisionMetrics | null {
  if (!isRecord(value)) return null;
  const probabilities = probabilityMap(value.probabilities, prompt.options);
  const keys = new Set(prompt.options.map(option => option.value));
  if (!probabilities || !isDecisionLabel(value.predicted) || !isDecisionLabel(value.expected) || !keys.has(String(value.predicted)) || !keys.has(String(value.expected))) return null;
  if (typeof value.value !== 'string' && (typeof value.value !== 'number' || !Number.isFinite(value.value))) return null;
  return {
    predicted: value.predicted,
    expected: value.expected,
    value: value.value,
    confidence: typeof value.confidence === 'number' && Number.isFinite(value.confidence) && value.confidence >= 0 && value.confidence <= 1 ? value.confidence : null,
    probabilities,
    expectedProbabilities: probabilityMap(value.expected_probabilities, prompt.options),
  };
}

export function decisionLabel(prompt: DecisionPrompt, value: unknown): string {
  return prompt.options.find(option => option.value === String(value))?.label ?? decisionValueText(value);
}
