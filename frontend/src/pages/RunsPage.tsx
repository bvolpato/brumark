import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { SuiteLink as Link } from '../components/SuiteLink';
import { useSuite } from '../useSuite';
import { Trash2, ExternalLink, History, AlertTriangle } from 'lucide-react';
import { api } from '../api';
import { ModelVariantBadge } from '../components/ModelVariantBadge';
import { RunCompletionBadge } from '../components/RunCompletionBadge';
import { compositionFromMetadata, displayModelName, modelHoverTitle } from '../components/modelVariant';
import { scoreBadgeClass, scoreTextClass } from '../components/scoreTone';
import { TokenCount } from '../components/TokenCount';

function StatusBadge({ passed, total }: { passed: number; total: number }) {
  const percentage = (passed / total) * 100;

  return (
    <div className="flex items-center gap-2">
      <span className={`badge ${scoreBadgeClass(percentage)}`}>
        {passed}/{total}
      </span>
    </div>
  );
}

export default function RunsPage() {
  const { suite } = useSuite();
  const queryClient = useQueryClient();

  const { data: runs, isLoading, error } = useQuery({
    queryKey: ['runs', suite],
    queryFn: () => api.getRuns(suite),
  });

  const deleteMutation = useMutation({
    mutationFn: (key: string | number) => api.deleteRun(key, suite),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['runs'] });
      queryClient.invalidateQueries({ queryKey: ['ranking'] });
    },
  });

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <div className="w-10 h-10 rounded-full border-2 border-brand-500/30 border-t-brand-400 animate-spin" />
        <div className="text-surface-400 text-sm">Loading runs...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card p-8 text-center">
        <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-rose-500/10 flex items-center justify-center">
          <AlertTriangle className="w-6 h-6 text-rose-400" />
        </div>
        <p className="text-rose-400 font-medium">Failed to load runs</p>
        <p className="text-surface-500 text-sm mt-1">Is the API running?</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="font-display text-3xl font-bold">Benchmark Runs</h1>
        <p className="text-surface-400 mt-2 text-sm">All {suite.toUpperCase()} benchmark execution history</p>
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full min-w-[1200px]">
          <thead>
            <tr className="border-b border-surface-700/50">
              <th className="table-header table-cell">Run</th>
              <th className="table-header table-cell min-w-[22rem]">Model</th>
              <th className="table-header table-cell">Score</th>
              <th className="table-header table-cell">Passed</th>
              <th className="table-header table-cell">Tokens</th>
              <th className="table-header table-cell">Cost</th>
              <th className="table-header table-cell">Duration</th>
              <th className="table-header table-cell">Date</th>
              <th className="table-header table-cell">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-800/50">
            {runs?.map((run) => {
              const fullDuration = run.completed_at && run.started_at
                ? (new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000
                : null;

              const formatDuration = (seconds: number) => {
                if (seconds >= 60) {
                  const mins = Math.floor(seconds / 60);
                  const secs = Math.round(seconds % 60);
                  return `${mins}m ${secs}s`;
                }
                return `${seconds.toFixed(1)}s`;
              };

              return (
                <tr key={run.slug} className="hover:bg-surface-800/30 transition-colors duration-150">
                  <td className="table-cell font-mono text-surface-500 text-xs">{run.slug}</td>
                  <td className="table-cell min-w-[22rem]">
                    <div className="flex flex-col items-start gap-1.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Link
                          to={`/runs/${run.slug}`}
                          className="font-medium hover:text-brand-400 transition-colors whitespace-normal break-words"
                          title={modelHoverTitle(run.model_name, compositionFromMetadata(run.metadata))}
                        >
                          {displayModelName(run.model_name)}
                        </Link>
                        <ModelVariantBadge
                          modelName={run.model_name}
                          metadata={run.metadata}
                        />
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <RunCompletionBadge
                          isComplete={run.is_complete}
                          recorded={run.total_problems}
                          expected={run.expected_problem_count}
                          incomplete={run.incomplete_problem_count}
                          outputLimited={run.output_limited_problem_count}
                        />
                      </div>
                    </div>
                  </td>
                  <td className="table-cell">
                    <span className={`font-mono font-bold ${scoreTextClass(run.score)}`}>
                      {run.score?.toFixed(1) || '—'}%
                    </span>
                  </td>
                  <td className="table-cell">
                    {run.total_problems > 0 && (
                      <StatusBadge
                        passed={run.total_passed}
                        total={run.is_complete
                          ? run.total_problems
                          : run.expected_problem_count}
                      />
                    )}
                  </td>
                  <td className="table-cell font-mono text-surface-400">
                    <TokenCount
                      totalTokens={run.total_tokens}
                      inputTokens={run.total_input_tokens}
                      cachedInputTokens={run.total_cached_input_tokens}
                      outputTokens={run.total_output_tokens}
                      reasoningTokens={run.total_reasoning_tokens}
                      detailsAvailable={run.token_details_available}
                      detailsComplete={run.token_details_complete}
                    />
                  </td>
                  <td className="table-cell font-mono text-surface-400">
                    {run.total_cost >= 0 ? `$${run.total_cost.toFixed(4)}` : '—'}
                  </td>
                  <td className="table-cell font-mono text-surface-400">
                    {fullDuration != null ? formatDuration(fullDuration) : '—'}
                  </td>
                  <td className="table-cell text-surface-500 text-sm">
                    {new Date(run.started_at).toLocaleString()}
                  </td>
                  <td className="table-cell">
                    <div className="flex items-center gap-1">
                      <Link
                        to={`/runs/${run.slug}`}
                        className="p-2 hover:bg-surface-700/50 rounded-lg transition-colors"
                        title="View details"
                      >
                        <ExternalLink className="w-4 h-4" />
                      </Link>
                      <button
                        onClick={() => {
                          if (confirm('Delete this run?')) {
                            deleteMutation.mutate(run.slug);
                          }
                        }}
                        className="p-2 hover:bg-rose-500/15 hover:text-rose-400 rounded-lg transition-colors"
                        title="Delete run"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>

        {runs?.length === 0 && (
          <div className="p-16 text-center">
            <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-surface-800 flex items-center justify-center">
              <History className="w-6 h-6 text-surface-500" />
            </div>
            <p className="text-surface-500 font-medium">No runs yet</p>
            <p className="text-surface-600 text-sm mt-1">Run a benchmark to see results here</p>
          </div>
        )}
      </div>
    </div>
  );
}
