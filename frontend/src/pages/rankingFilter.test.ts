import { describe, expect, it } from 'vitest';
import { filterModels } from './rankingFilter';

const models = [
  { model_name: 'openai/gpt-5.6-luna:high' },
  { model_name: 'anthropic/sonnet-5:low' },
  { model_name: 'google/gemini-3.5-flash' },
];

describe('ranking model filter', () => {
  it('matches aliased IDs, friendly chart labels, and original IDs', () => {
    const aliased = [
      { model_name: 'openai/gpt-6.2-astra:max' },
      { model_name: 'codex/gpt-5.4:high' },
      { model_name: 'anthropic/fable-5.2:high' },
    ];
    for (const query of ['^openai/gpt-6\\.2-astra:max$', '^GPT 6\\.2 Astra$', 'gpt-6\\.2-astra']) {
      expect(filterModels(aliased, query).models).toEqual([aliased[0]]);
    }
    for (const query of ['^anthropic/fable-5\\.2:high$', '^Fable 5\\.2$']) {
      expect(filterModels(aliased, query).models).toEqual([aliased[2]]);
    }
    expect(filterModels(aliased, '^openai/').models).toEqual(aliased.slice(0, 2));
    expect(filterModels(aliased, '^openai/gpt-5\\.4:high$').models).toEqual([aliased[1]]);
  });

  it('matches a provider name', () => {
    expect(filterModels(models, 'openai').models).toEqual([models[0]]);
  });

  it('supports regex alternatives', () => {
    expect(filterModels(models, 'openai|sonnet').models).toEqual([
      models[0],
      models[1],
    ]);
  });

  it('supports regex wildcards', () => {
    expect(filterModels(models, 'openai.*5\\.6').models).toEqual([models[0]]);
  });

  it('matches case-insensitively', () => {
    expect(filterModels(models, 'LUNA').models).toEqual([models[0]]);
  });

  it('returns all models for an empty filter', () => {
    expect(filterModels(models, '  ').models).toEqual(models);
  });

  it('reports invalid regular expressions', () => {
    const result = filterModels(models, '(');

    expect(result.models).toEqual([]);
    expect(result.error).toContain('regular expression');
  });
});
