import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from './api';

afterEach(() => vi.unstubAllGlobals());

describe('suite scoped API requests', () => {
  it('hides answerless V2 reservations while retaining actual zero scores and V1 history', async () => {
    const rows = [
      { model_name: 'reserved', question_count: 0, total_problems: 0, avg_score: 0, score: 0 },
      { model_name: 'answered', question_count: 1, total_problems: 1, avg_score: 0, score: 0 },
    ];
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => rows }));
    expect((await api.getRanking('v2')).map(row => row.model_name)).toEqual(['answered']);
    expect((await api.getRuns('v2')).map(row => row.model_name)).toEqual(['answered']);
    expect((await api.getRanking('v1')).map(row => row.model_name)).toEqual(['reserved', 'answered']);
    expect((await api.getRuns('v1')).map(row => row.model_name)).toEqual(['reserved', 'answered']);
  });

  it('scopes deletes and grading changes to the selected suite', async () => {
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) });
    vi.stubGlobal('fetch', fetch);
    await api.deleteRun('run-b', 'v2');
    await api.updateResult('run-b', 'question', true, 1, 'v2');
    expect(fetch.mock.calls.map(call => call[0])).toEqual([
      '/api/runs/run-b?suite=v2',
      '/api/runs/run-b/results/question?suite=v2',
    ]);
    expect(fetch.mock.calls.map(call => call[1].method)).toEqual(['DELETE', 'PATCH']);
  });

  it('scopes ranking, comparison, problem history, and detail requests to selected suite', async () => {
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => [] });
    vi.stubGlobal('fetch', fetch);
    await api.getRanking('v2');
    await api.getRuns('v2');
    await api.getProblemStats('v2');
    await api.getProblemHistory('Fresh question', 'v2');
    await api.compareRuns('run-a', 'run-b', 'v2');
    await api.getRun('run-a', 'v2');
    await api.getRunResults('run-a', 'v2');
    await api.getRunCategories('run-a', 'v2');
    await api.getResultBySlug('run-a', 'question', 'v2');
    expect(fetch.mock.calls.map(call => call[0])).toEqual([
      '/api/ranking?suite=v2', '/api/runs?suite=v2', '/api/problems/stats?suite=v2',
      '/api/problems/Fresh%20question/history?suite=v2', '/api/compare/run-a/run-b?suite=v2',
      '/api/runs/run-a?suite=v2', '/api/runs/run-a/results?suite=v2',
      '/api/runs/run-a/categories?suite=v2', '/api/runs/run-a/results/question?suite=v2',
    ]);
  });

  it('reuses cached object reference on 304 Not Modified and clears cache on mutation', async () => {
    const payload = [{ model_name: 'openai/test', question_count: 1 }];
    const fetch = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ ETag: '"v1-abc"' }),
        json: async () => payload,
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 304,
        headers: new Headers({ ETag: '"v1-abc"' }),
      })
      .mockResolvedValueOnce({ ok: true, status: 200 })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ ETag: '"v2-def"' }),
        json: async () => [],
      });
    vi.stubGlobal('fetch', fetch);

    const first = await api.getProblemStatsSummary('v1');
    const second = await api.getProblemStatsSummary('v1');
    expect(second).toBe(first);
    expect(fetch.mock.calls[1][1]).toEqual({ headers: { 'If-None-Match': '"v1-abc"' } });

    await api.deleteRun('run-a', 'v1');
    const third = await api.getProblemStatsSummary('v1');
    expect(third).toEqual([]);
    expect(fetch.mock.calls[3][1]).toBeUndefined();
  });
});
