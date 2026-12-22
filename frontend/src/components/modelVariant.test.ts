import { describe, expect, it } from 'vitest';
import {
  chartModelName,
  displayModelName,
  modelHoverTitle,
  modelNameAlias,
  modelNameWithVariant,
  modelVariant,
  reasoningEffortFromMetadata,
} from './modelVariant';

describe('model variants', () => {
  it.each([
    ['provider/future-checkpoint:high', null, 'provider/future-checkpoint (high)'],
    ['codex/gpt-5.4:xhigh', null, 'openai/gpt-5.4 (xhigh)'],
    ['openai/gpt-6.2-astra:max', null, 'openai/gpt-6.2-astra (max)'],
    ['openai/gpt-6.1-sol:max', null, 'openai/gpt-6.1-sol (max)'],
    ['openai/gpt-6-luna:none', null, 'openai/gpt-6-luna (none)'],
    ['openai/gpt-6-sol:max', null, 'openai/gpt-6-sol (max)'],
    ['anthropic/opus-5.5:high', null, 'anthropic/opus-5.5 (high)'],
    ['anthropic/fable-5.2:high', null, 'anthropic/fable-5.2 (high)'],
    ['xai/grok-4.7:high', null, 'xai/grok-4.7 (high)'],
    ['xai/grok-4.6:xhigh', null, 'xai/grok-4.6 (xhigh)'],
    ['baseten/zai-org/GLM-5.3:max', null, 'baseten/GLM-5.3 (max)'],
    ['baseten/zai-org/GLM-5.3-Flash:max', null, 'baseten/GLM-5.3-Flash (max)'],
    [
      'baseten/deepseek-ai/DeepSeek-V4.1-Flash:max',
      null,
      'baseten/DeepSeek-V4.1-Flash (max)',
    ],
    ['cerebras/gemma-4-31b', '{"reasoning_effort":"high"}', 'cerebras/gemma-4-31b (high)'],
    ['openai/gpt-5.6-sol:code', '{"reasoning_effort":"xhigh"}', 'openai/gpt-5.6-sol (xhigh) (Code)'],
    ['openai/gpt-5.6-sol:code-ptc', '{"reasoning_effort":"xhigh"}', 'openai/gpt-5.6-sol (xhigh) (Code + PTC)'],
    ['nvidia/nemotron-3-ultra-550b-a55b', '{"reasoning_effort":"xhigh"}', 'nvidia/nemotron-3-ultra-550b-a55b'],
  ] as const)('formats %s for text-only controls without losing its variant', (model, metadata, expected) => {
    expect(modelNameWithVariant(model, metadata)).toBe(expected);
  });

  it.each(['none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max'] as const)(
    'displays explicit %s effort without a model allowlist or metadata',
    effort => {
      const model = `provider/future-checkpoint:${effort}`;
      expect(reasoningEffortFromMetadata(model, undefined)).toBe(effort);
      expect(reasoningEffortFromMetadata(model, 'not json')).toBe(effort);
      expect(reasoningEffortFromMetadata(model, '{"reasoning_effort":"xhigh"}')).toBe(effort);
    },
  );

  it.each(['cerebras/gemma-4-31b', 'openai/gpt-5.6-sol', 'xai/grok-4.7'])(
    'displays recorded effort for %s in run views',
    model => {
      expect(reasoningEffortFromMetadata(model, '{"reasoning_effort":"high"}')).toBe('high');
      expect(reasoningEffortFromMetadata(model, '{"reasoning_effort":"invalid"}')).toBeNull();
    },
  );

  it('aliases display IDs without dropping reasoning or tool variants', () => {
    expect(modelNameAlias('codex/gpt-5.4:code-ptc')).toBe('openai/gpt-5.4:code-ptc');
    expect(modelNameAlias('baseten/zai-org/GLM-5.3:max')).toBe('baseten/GLM-5.3:max');
    expect(modelNameAlias('baseten/deepseek-ai/DeepSeek-V4.1-Flash:max')).toBe('baseten/DeepSeek-V4.1-Flash:max');
    expect(modelNameAlias('xai/grok-4.7:high')).toBe('xai/grok-4.7:high');
  });

  it.each([
    ['openai/gpt-6.2-astra:high', 'GPT 6.2 Astra'],
    ['openai/gpt-6.1-sol:max', 'GPT 6.1 Sol'],
    ['openai/gpt-6-sol:high', 'GPT 6 Sol'],
    ['openai/gpt-6-luna:none', 'GPT 6 Luna'],
    ['anthropic/opus-5.5:max', 'Opus 5.5'],
    ['xai/grok-4.7:high', 'Grok 4.7'],
    ['openai/gpt-5.6-sol', 'GPT 5.6 Sol'],
    ['codex/gpt-5.4-mini:xhigh', 'GPT 5.4 Mini'],
    ['anthropic/claude-opus-5:max', 'Opus 5'],
    ['anthropic/opus-5:low', 'Opus 5'],
    ['anthropic/fable-5.2:medium', 'Fable 5.2'],
    ['deepseek/deepseek-v4-pro-0813:max', 'DeepSeek V4 Pro 0813'],
    ['baseten/zai-org/GLM-5.3:max', 'GLM 5.3'],
    ['baseten/zai-org/GLM-5.3-Flash:max', 'GLM 5.3 Flash'],
    ['baseten/deepseek-ai/DeepSeek-V4.1-Flash:max', 'DeepSeek V4.1 Flash'],
    ['minimax/minimax-m2.5', 'MiniMax M2.5'],
    ['openai/gpt-oss-120b:free', 'GPT OSS 120B'],
    ['openai/gpt-5.6-sol:code-ptc', 'GPT 5.6 Sol'],
    ['example/constructor', 'Constructor'],
    ['kevala/laya-q8', 'Laya 421M'],
    ['kevala/kev-0.8b-q8', 'Kev 0.8B'],
    ['kevala/semif-qwen3.5-0.8b-q8', 'SemIf 0.8B'],
    ['kevala/kev-4b-q8', 'Kev 4B'],
    ['kevala/semif-qwen3.5-4b-q8', 'SemIf 4B'],
    ['kevala/semif-qwen3.5-2b-q8', 'SemIf 2B'],
    ['kevala/kev-9b-q8', 'Kev 9B'],
    ['kevala/semif-qwen3.5-9b-q8', 'SemIf 9B'],
  ])('formats %s for charts', (model, label) => {
    expect(chartModelName(model)).toBe(label);
  });

  it('separates the code-interpreter variant from its display name', () => {
    expect(modelVariant('openai/gpt-5.6-sol:code')).toBe('code');
    expect(displayModelName('openai/gpt-5.6-sol:code')).toBe(
      'openai/gpt-5.6-sol',
    );
  });

  it('keeps free-tier normalization independent', () => {
    expect(modelVariant('nvidia/model:free')).toBeNull();
    expect(displayModelName('nvidia/model:free')).toBe('nvidia/model');
  });

  it('labels code interpreter plus programmatic tool calling separately', () => {
    expect(modelVariant('openai/gpt-5.6-sol:code-ptc')).toBe('code-ptc');
    expect(displayModelName('openai/gpt-5.6-sol:code-ptc')).toBe(
      'openai/gpt-5.6-sol',
    );
  });

  it('reads supported reasoning effort from run metadata', () => {
    expect(
      reasoningEffortFromMetadata(
        'openai/gpt-5.6-sol',
        '{"reasoning_effort":"xhigh"}',
      ),
    ).toBe('xhigh');
    expect(
      reasoningEffortFromMetadata(
        'openai/gpt-5.6-sol',
        '{"reasoning_effort":"high"}',
      ),
    ).toBe('high');
    expect(
      reasoningEffortFromMetadata(
        'nvidia/nemotron-3-ultra-550b-a55b',
        '{"reasoning_effort":"xhigh"}',
      ),
    ).toBeNull();
    expect(
      reasoningEffortFromMetadata('openai/gpt-5.6-sol', 'not json'),
    ).toBeNull();
  });

  it.each(['low', 'medium', 'high', 'xhigh'] as const)(
    'keeps xAI Grok 4.7 %s distinct and labels reasoning',
    (effort) => {
      expect(displayModelName(`xai/grok-4.7:${effort}`)).toBe('xai/grok-4.7');
      expect(
        reasoningEffortFromMetadata(
          `xai/grok-4.7:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['low', 'medium', 'high', 'xhigh'] as const)(
    'keeps xAI Grok 4.6 %s distinct and labels reasoning',
    (effort) => {
      expect(displayModelName(`xai/grok-4.6:${effort}`)).toBe('xai/grok-4.6');
      expect(
        reasoningEffortFromMetadata(
          `xai/grok-4.6:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['minimal', 'low', 'medium', 'high', 'xhigh', 'max'] as const)(
    'keeps xAI Grok 4.5 %s distinct and labels reasoning',
    (effort) => {
      expect(displayModelName(`xai/grok-4.5:${effort}`)).toBe('xai/grok-4.5');
      expect(
        reasoningEffortFromMetadata(
          `xai/grok-4.5:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['low', 'medium', 'high', 'xhigh', 'max'] as const)(
    'labels GPT 5.6 Sol %s reasoning',
    (effort) => {
      expect(displayModelName(`openai/gpt-5.6-sol:${effort}`)).toBe('openai/gpt-5.6-sol');
      expect(
        reasoningEffortFromMetadata(
          `openai/gpt-5.6-sol:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['none', 'low', 'medium', 'high', 'xhigh'] as const)(
    'labels GPT-5.4 mini %s reasoning',
    (effort) => {
      expect(displayModelName(`openai/gpt-5.4-mini:${effort}`)).toBe('openai/gpt-5.4-mini');
      expect(
        reasoningEffortFromMetadata(
          `openai/gpt-5.4-mini:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['low', 'medium', 'high', 'xhigh'] as const)(
    'keeps Codex GPT-5.4 %s distinct and labels reasoning',
    (effort) => {
      expect(displayModelName(`codex/gpt-5.4:${effort}`)).toBe('openai/gpt-5.4');
      expect(
        reasoningEffortFromMetadata(
          `codex/gpt-5.4:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['low', 'medium', 'high', 'xhigh', 'max'] as const)(
    'labels Anthropic Opus 5 %s reasoning',
    (effort) => {
      expect(displayModelName(`anthropic/opus-5:${effort}`)).toBe('anthropic/opus-5');
      expect(
        reasoningEffortFromMetadata(
          `anthropic/opus-5:${effort}`,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );

  it.each(['none', 'low', 'high'] as const)(
    'labels Tencent Hy3 %s reasoning',
    (effort) => {
      const modelName = effort === 'none' ? 'tencent/hy3' : `tencent/hy3:${effort}`;
      expect(displayModelName(modelName)).toBe('tencent/hy3');
      expect(
        reasoningEffortFromMetadata(
          modelName,
          `{"reasoning_effort":"${effort}"}`,
        ),
      ).toBe(effort);
    },
  );
});

describe('model hover title', () => {
  it('adds the recorded head and scouts of an ensemble', () => {
    expect(
      modelHoverTitle('example/ensemble:xhigh', {
        head: 'openai/gpt-6-luna',
        scouts: ['baseten/zai-org/GLM-5.3-Flash', 'deepseek/deepseek-v4.1-flash'],
      }),
    ).toBe(
      'example/ensemble:xhigh\nHead: openai/gpt-6-luna\nScouts: baseten/zai-org/GLM-5.3-Flash + deepseek/deepseek-v4.1-flash',
    );
  });

  it('shows only the model name when no composition is recorded', () => {
    expect(modelHoverTitle('xai/grok-4.7', null)).toBe('xai/grok-4.7');
  });
});
