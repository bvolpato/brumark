import { useSuite } from '../useSuite';
import type { BenchmarkSuiteId } from '../suiteSelection';

export function SuiteSelector() {
  const { suite, suites, setSuite } = useSuite();
  const current = suites.find(item => item.id === suite);
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-500/30 bg-surface-900 px-4 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <label htmlFor="benchmark-suite" className="text-sm font-semibold text-surface-200">Benchmark suite</label>
        <select id="benchmark-suite" value={suite} onChange={event => setSuite(event.target.value as BenchmarkSuiteId)}
          className="rounded-lg border border-surface-600 bg-surface-800 px-3 py-2 text-sm font-semibold focus:ring-2 focus:ring-brand-500">
          {suites.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <span className="text-sm text-surface-400">{current?.problem_count ?? 0} problems</span>
      </div>
      <p className="text-xs text-surface-400">{suite === 'decisions_v1' ? 'Score gives equal weight to label accuracy and probability quality (1 − Brier). Higher is better.' : `Scores and coverage compare within ${current?.name ?? suite} only.`}</p>
    </div>
  );
}
