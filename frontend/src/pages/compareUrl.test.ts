import { describe, expect, it } from 'vitest';
import {
  BASE_RUN_PARAM,
  COMPARE_RUN_PARAM,
  removeInvalidCompareRuns,
  updateCompareParam,
} from './compareUrl';

describe('Compare URL state', () => {
  it('updates one selected run while preserving the other', () => {
    const current = new URLSearchParams(
      `${BASE_RUN_PARAM}=run-a&${COMPARE_RUN_PARAM}=run-b`,
    );

    expect(
      updateCompareParam(current, BASE_RUN_PARAM, 'run-c').toString(),
    ).toBe(`${BASE_RUN_PARAM}=run-c&${COMPARE_RUN_PARAM}=run-b`);
    expect(current.get(BASE_RUN_PARAM)).toBe('run-a');
  });

  it('removes a cleared selection', () => {
    const current = new URLSearchParams(
      `${BASE_RUN_PARAM}=run-a&${COMPARE_RUN_PARAM}=run-b`,
    );

    expect(
      updateCompareParam(current, COMPARE_RUN_PARAM, null).toString(),
    ).toBe(`${BASE_RUN_PARAM}=run-a`);
  });

  it('removes unknown run slugs from shared links', () => {
    const current = new URLSearchParams(
      `${BASE_RUN_PARAM}=missing&${COMPARE_RUN_PARAM}=run-b`,
    );

    expect(
      removeInvalidCompareRuns(current, new Set(['run-a', 'run-b']))?.toString(),
    ).toBe(`${COMPARE_RUN_PARAM}=run-b`);
  });
});
