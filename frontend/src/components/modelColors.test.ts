import { describe, expect, it } from 'vitest';
import { modelColors } from './modelColors';

describe('comparison model colors', () => {
  it('gives any two model families strongly contrasting colors', () => {
    function luminance(color: string): number {
      const channels = color.match(/[a-f\d]{2}/gi)!.map(channel => {
        const value = parseInt(channel, 16) / 255;
        return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
    }

    for (const names of [['Grok 4.7', 'GPT 6 Luna'], ['GPT 6.1 Sol', 'Grok 4.7'], ['Opus 5.5', 'GPT 6 Sol']]) {
      const colors = modelColors(names);
      const lightness = names.map(name => luminance(colors.get(name)!)).sort((first, second) => first - second);
      expect((lightness[1] + 0.05) / (lightness[0] + 0.05)).toBeGreaterThanOrEqual(3);
      expect(modelColors([...names].reverse())).toEqual(colors);
    }
  });

  it('keeps distinct colors across effort variants of two models', () => {
    const names = ['Opus 5.5', 'GPT 6 Luna', 'Opus 5.5', 'GPT 6 Luna'];
    const colors = modelColors(names);
    expect(colors.size).toBe(2);
    expect(colors.get(names[0])).not.toBe(colors.get(names[1]));
    expect(modelColors([...names].reverse())).toEqual(colors);
  });

  it('assigns distinct colors when more families are selected than the palette holds', () => {
    const names = Array.from({ length: 16 }, (_, index) => `Model ${index}`);
    const colors = modelColors(names);
    expect(new Set(colors.values()).size).toBe(names.length);
  });
});
