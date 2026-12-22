import { describe, expect, it } from 'vitest';
import { parseAnswerList } from './compareResponses';

describe('parseAnswerList', () => {
  it('extracts string answers from structured responses', () => {
    expect(parseAnswerList('{"answers":["one","two"]}')).toEqual([
      'one',
      'two',
    ]);
  });

  it('serializes non-string answers for display', () => {
    expect(parseAnswerList('{"answers":[42,{"value":"x"}]}')).toEqual([
      '42',
      '{"value":"x"}',
    ]);
  });

  it('returns null for unstructured responses', () => {
    expect(parseAnswerList('plain text')).toBeNull();
    expect(parseAnswerList('{"result":"ok"}')).toBeNull();
    expect(parseAnswerList(null)).toBeNull();
  });
});
