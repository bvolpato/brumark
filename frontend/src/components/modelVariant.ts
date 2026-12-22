export type ModelVariant = 'code' | 'code-ptc' | null;
export type ReasoningEffort =
  | 'none'
  | 'minimal'
  | 'low'
  | 'medium'
  | 'high'
  | 'xhigh'
  | 'max'
  | null;

const REASONING_EFFORT_MODELS = new Set([
  'anthropic/fable-5.2',
  'anthropic/haiku-5.5',
  'anthropic/mythos-5.2',
  'anthropic/opus-5',
  'anthropic/opus-5.5',
  'anthropic/sonnet-5',
  'anthropic/sonnet-5.5',
  'baseten/deepseek-ai/DeepSeek-V4.1-Flash',
  'baseten/zai-org/GLM-5.3',
  'baseten/zai-org/GLM-5.3-Flash',
  'cerebras/gemma-4-31b',
  'codex/gpt-5.4',
  'codex/gpt-5.4-mini',
  'codex/gpt-5.5',
  'deepseek/deepseek-v4-flash-0731',
  'deepseek/deepseek-v4.1-flash',
  'deepseek/deepseek-v4-pro-0813',
  'google/gemini-4-argon',
  'google/gemini-4-carbon',
  'google/gemini-4-hydrogen',
  'google/gemini-4-neon',
  'meta/muse-spark-1.1',
  'meta/muse-spark-1.3',
  'openai/gpt-5-mini',
  'openai/gpt-5.4-mini',
  'openai/gpt-5.4-nano',
  'openai/gpt-5.5',
  'openai/gpt-5.6-luna',
  'openai/gpt-5.6-sol',
  'openai/gpt-5.6-terra',
  'openai/gpt-6-luna',
  'openai/gpt-6-sol',
  'openai/gpt-6.1-sol',
  'openai/gpt-6.1-terra',
  'openai/gpt-6.2-astra',
  'openai/gpt-6.2-sol',
  'tencent/hy3',
  'xai/grok-4.5',
  'xai/grok-4.6',
  'xai/grok-4.7',
]);

const DEFAULT_REASONING_EFFORTS = new Map<string, ReasoningEffort>();

export function modelVariant(modelName: string): ModelVariant {
  if (modelName.endsWith(':code-ptc')) return 'code-ptc';
  return modelName.endsWith(':code') ? 'code' : null;
}

export function baseModelName(modelName: string): string {
  return modelName
    .replace(/:code-ptc$/, '')
    .replace(/:code$/, '')
    .replace(/:(?:none|minimal|low|medium|high|xhigh|max)$/, '')
    .replace(/:free$/, '');
}

const LOCAL_MODEL_NAMES = new Map([
  ['kevala/laya-q8', 'Laya 421M'],
  ['kevala/kev-0.8b-q8', 'Kev 0.8B'],
  ['kevala/semif-qwen3.5-0.8b-q8', 'SemIf 0.8B'],
  ['kevala/kev-4b-q8', 'Kev 4B'],
  ['kevala/semif-qwen3.5-4b-q8', 'SemIf 4B'],
  ['kevala/semif-qwen3.5-2b-q8', 'SemIf 2B'],
  ['kevala/kev-9b-q8', 'Kev 9B'],
  ['kevala/semif-qwen3.5-9b-q8', 'SemIf 9B'],
]);

export function modelNameAlias(modelName: string): string {
  const localName = LOCAL_MODEL_NAMES.get(modelName);
  if (localName) return localName;
  return modelName
    .replace(/^codex\//, 'openai/')
    .replace(/^baseten\/zai-org\//, 'baseten/')
    .replace(/^baseten\/deepseek-ai\//, 'baseten/');
}

export function displayModelName(modelName: string): string {
  return modelNameAlias(baseModelName(modelName));
}

export interface ModelComposition {
  head?: string | null;
  scouts?: string[] | null;
}

export function compositionFromMetadata(
  rawMetadata: string | null | undefined,
): ModelComposition | null {
  if (!rawMetadata) return null;
  try {
    const composition = JSON.parse(rawMetadata)?.composition;
    return composition && typeof composition === 'object' ? composition : null;
  } catch {
    return null;
  }
}

// Ensemble runs record their head and scout models, so the hover text shows them.
export function modelHoverTitle(
  modelName: string,
  composition?: ModelComposition | null,
): string {
  const name = modelNameAlias(modelName);
  if (!composition?.head) return name;
  const scouts = composition.scouts?.length ? composition.scouts.join(' + ') : 'none';
  return `${name}\nHead: ${composition.head}\nScouts: ${scouts}`;
}

const CHART_WORDS = new Map([
  ['gpt', 'GPT'],
  ['glm', 'GLM'],
  ['oss', 'OSS'],
  ['ptc', 'PTC'],
  ['deepseek', 'DeepSeek'],
  ['minimax', 'MiniMax'],
  ['semif', 'SemIf'],
]);

export function chartModelName(modelName: string): string {
  return displayModelName(modelName)
    .replace(/^[^/]+\//, '')
    .replace(/^claude-/, '')
    .split(/[-_\s]+/)
    .map(word => CHART_WORDS.get(word.toLowerCase())
      ?? (/^\d+[a-z]/i.test(word) ? word.toUpperCase() : word.charAt(0).toUpperCase() + word.slice(1)))
    .join(' ');
}

export function reasoningEffortFromMetadata(
  modelName: string,
  rawMetadata: string | null | undefined,
): ReasoningEffort {
  const namedEffort = modelName
    .replace(/:code(?:-ptc)?$/, '')
    .match(/:(none|minimal|low|medium|high|xhigh|max)$/);
  if (namedEffort) return namedEffort[1] as ReasoningEffort;

  const baseModel = baseModelName(modelName);
  if (!REASONING_EFFORT_MODELS.has(baseModel)) return null;
  if (!rawMetadata) return DEFAULT_REASONING_EFFORTS.get(baseModel) ?? null;

  try {
    const metadata = JSON.parse(rawMetadata) as Record<string, unknown>;
    const effort = metadata.reasoning_effort;
    return effort === 'none' ||
      effort === 'minimal' ||
      effort === 'low' ||
      effort === 'medium' ||
      effort === 'high' ||
      effort === 'xhigh' ||
      effort === 'max'
      ? effort
      : null;
  } catch {
    return null;
  }
}

export function modelNameWithVariant(modelName: string, metadata?: string | null): string {
  const effort = reasoningEffortFromMetadata(modelName, metadata);
  const variant = modelVariant(modelName);
  return [
    displayModelName(modelName),
    effort ? `(${effort})` : '',
    variant === 'code-ptc' ? '(Code + PTC)' : variant === 'code' ? '(Code)' : '',
  ].filter(Boolean).join(' ');
}
