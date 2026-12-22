import { describe, expect, it } from 'vitest';
import { selectedModelsForPlot, setModelsSelected } from './rankingSelection';

describe('ranking plot selection', () => {
  it('selects and deselects filtered rows without losing hidden selections', () => {
    const original = new Set(['hidden', 'visible-a']);
    const selected = setModelsSelected(original, ['visible-a', 'visible-b'], true);
    expect([...selected]).toEqual(['hidden', 'visible-a', 'visible-b']);
    expect([...original]).toEqual(['hidden', 'visible-a']);
    expect([...setModelsSelected(selected, ['visible-a', 'visible-b'], false)]).toEqual(['hidden']);
  });

  it('keeps aliased IDs and reasoning modes distinct and plots selected scores descending', () => {
    const models = [
      { model_name: 'codex/gpt-5.4:high', avg_score: 80 },
      { model_name: 'openai/gpt-5.4:high', avg_score: 85 },
      { model_name: 'openai/gpt-6.2-astra:high', avg_score: 96 },
      { model_name: 'openai/gpt-6.2-astra:low', avg_score: 73 },
      { model_name: 'unselected', avg_score: 100 },
    ];
    const selection = new Set([...models.slice(0, 4).map(model => model.model_name), 'removed-model']);
    expect(selectedModelsForPlot(models, selection)).toEqual([models[2], models[1], models[0], models[3]]);
    expect(models[0].model_name).toBe('codex/gpt-5.4:high');
    expect(selectedModelsForPlot(models, new Set())).toEqual([]);
  });
});
