import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkBreaks from 'remark-breaks';
import { decisionLabel, decisionValueText, isRecord } from './decisionPresentation';
import type { DecisionMetrics, DecisionPrompt } from './decisionPresentation';

function fieldLabel(key: string): string {
  const histogram = /^cumulative_le_(\d+)_(us|ms)$/.exec(key);
  if (histogram) {
    return `≤ ${Number(histogram[1]).toLocaleString('en-US')} ${histogram[2] === 'us' ? 'µs' : 'ms'} (cumulative)`;
  }
  const words = key.replaceAll('_', ' ').replace(/\b(sha|slo|http|id)\b/gi, word => word.toUpperCase());
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function isScalar(value: unknown): boolean {
  return value === null || ['string', 'number', 'boolean'].includes(typeof value);
}

function EvidenceValue({ value }: { value: unknown }) {
  if (Array.isArray(value)) {
    if (value.length && value.every(isRecord) && value.some(row => Object.keys(row).length) && value.every(row => Object.values(row).every(isScalar))) {
      const columns = [...new Set(value.flatMap(row => Object.keys(row)))];
      return (
        <div className="overflow-x-auto rounded-lg border border-surface-800">
          <table className="w-full text-left text-xs">
            <thead className="bg-surface-900 text-surface-400">
              <tr>
                {columns.map(key => (
                  <th key={key} title={key} className="px-3 py-2 font-medium whitespace-nowrap">{fieldLabel(key)}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-800">
              {value.map((row, index) => (
                <tr key={index}>
                  {columns.map(key => (
                    <td key={key} className="px-3 py-2 align-top whitespace-pre-wrap break-words">
                      {key in row ? decisionValueText(row[key]) : <span className="text-surface-500">Not supplied</span>}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    }
    if (value.length && value.every(item => typeof item === 'string')) {
      return (
        <ol className="list-decimal pl-5 space-y-2 text-surface-300">
          {value.map((item, index) => <li key={index} className="whitespace-pre-wrap break-words pl-1">{item}</li>)}
        </ol>
      );
    }
    return <pre className="whitespace-pre-wrap break-words font-mono text-xs text-surface-300">{decisionValueText(value)}</pre>;
  }
  if (isRecord(value)) {
    return (
      <dl className="space-y-3">
        {Object.entries(value).map(([key, item]) => (
          <div key={key} className={isScalar(item) ? 'grid gap-1 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] sm:gap-4' : 'space-y-2'}>
            <dt title={key} className="text-surface-400 break-words">{fieldLabel(key)}</dt>
            <dd className="min-w-0"><EvidenceValue value={item} /></dd>
          </div>
        ))}
      </dl>
    );
  }
  return <div className="whitespace-pre-wrap break-words text-surface-200">{decisionValueText(value)}</div>;
}

export function DecisionPromptContent({ prompt }: { prompt: DecisionPrompt }) {
  return (
    <div className="space-y-5 text-sm">
      <section>
        <div className="flex items-center gap-2 mb-2">
          <h3 className="font-semibold text-surface-100">Question</h3>
          <span className="badge badge-info capitalize">{prompt.type}</span>
        </div>
        <p className="whitespace-pre-wrap text-surface-200 leading-relaxed">{prompt.instructions}</p>
      </section>
      {prompt.type !== 'predicate' && (
        <details className="rounded-lg border border-surface-800" open>
          <summary className="px-4 py-3 cursor-pointer font-medium text-surface-200">{prompt.type === 'score' ? 'Scoring levels' : 'Options'}</summary>
          <dl className="px-4 pb-4 grid gap-3 sm:grid-cols-2">
            {prompt.options.map(option => (
              <div key={option.value} className="rounded-lg bg-surface-900 p-3">
                <dt className="font-medium text-surface-100">{option.label}</dt>
                {option.description && <dd className="mt-1 whitespace-pre-wrap text-xs leading-relaxed text-surface-400">{option.description}</dd>}
              </div>
            ))}
          </dl>
        </details>
      )}
      <section className="space-y-3">
        <h3 className="font-semibold text-surface-100">Supplied evidence</h3>
        {isRecord(prompt.state) ? Object.entries(prompt.state).map(([key, value]) => (
          <section key={key} className="min-w-0 rounded-lg border border-surface-800 p-4">
            <h4 title={key} className="mb-3 font-medium text-surface-100 capitalize">{fieldLabel(key)}</h4>
            <EvidenceValue value={value} />
          </section>
        )) : typeof prompt.state === 'string' ? (
          <div className="prose prose-invert max-w-none text-sm break-words">
            <ReactMarkdown remarkPlugins={[remarkGfm, remarkBreaks]}>{prompt.state}</ReactMarkdown>
          </div>
        ) : <EvidenceValue value={prompt.state} />}
      </section>
    </div>
  );
}

function DecisionSummaryItem({ label, value, hint, tone = 'text-surface-100' }: { label: string; value: string; hint?: string; tone?: string }) {
  return (
    <div className="rounded-lg bg-surface-900 p-3">
      <dt className="text-xs text-surface-400">{label}</dt>
      <dd className={`mt-1 text-lg font-semibold break-words ${tone}`}>{value}</dd>
      {hint && <p className="mt-1 text-xs text-surface-500">{hint}</p>}
    </div>
  );
}

export function DecisionAnswerSection({ prompt, metrics, rationale }: { prompt: DecisionPrompt; metrics: DecisionMetrics; rationale: string | null }) {
  const selected = String(metrics.predicted);
  const expected = String(metrics.expected);
  return (
    <section className="card">
      <div className="p-4 border-b border-surface-800">
        <h2 className="font-display font-semibold">Decision result</h2>
      </div>
      <div className="p-4 space-y-5">
        <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <DecisionSummaryItem label={prompt.type === 'score' ? 'Most likely level' : 'Selected answer'} value={decisionLabel(prompt, metrics.predicted)} tone="text-brand-300" />
          <DecisionSummaryItem label={`Expected ${metrics.expectedProbabilities ? 'modal label' : 'answer'}`} value={decisionLabel(prompt, metrics.expected)} tone="text-green-300" />
          {prompt.type === 'score' && typeof metrics.value === 'number' && (
            <DecisionSummaryItem label="Mean score" value={metrics.value.toFixed(2)} hint="Probability-weighted level" />
          )}
          {metrics.confidence !== null && (
            <DecisionSummaryItem label="Provider confidence" value={`${(metrics.confidence * 100).toFixed(1)}%`} hint="Separate from option probabilities" />
          )}
        </dl>
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-surface-200">Answer probabilities</h3>
          {prompt.options.map(option => {
            const probability = metrics.probabilities[option.value];
            const isExpected = option.value === expected;
            const isSelected = option.value === selected;
            return (
              <div key={option.value} className="space-y-1.5">
                <div className="flex items-start justify-between gap-3 text-sm">
                  <div className="flex min-w-0 flex-wrap items-center gap-2">
                    <span className="break-words text-surface-200">{option.label}</span>
                    {isSelected && <span className="badge badge-info">{prompt.type === 'score' ? 'Most likely' : 'Selected'}</span>}
                    {isExpected && <span className="badge badge-success">Expected</span>}
                  </div>
                  <span className="shrink-0 font-mono text-surface-300">{(probability * 100).toFixed(1)}%</span>
                </div>
                <div role="meter" aria-label={`${option.label} probability`} aria-valuenow={probability * 100} aria-valuemin={0} aria-valuemax={100} className="h-2 overflow-hidden rounded-full bg-surface-800">
                  <div className={`h-full rounded-full ${isExpected ? 'bg-green-500' : isSelected ? 'bg-brand-400' : 'bg-surface-500'}`} style={{ width: `${probability * 100}%` }} />
                </div>
                {metrics.expectedProbabilities && <p className="text-xs text-green-300">Gold probability: {(metrics.expectedProbabilities[option.value] * 100).toFixed(1)}%</p>}
              </div>
            );
          })}
        </div>
        {rationale && (
          <details className="rounded-lg border border-surface-800" open>
            <summary className="px-4 py-3 cursor-pointer text-sm font-medium text-surface-200">Ground-truth explanation</summary>
            <p className="px-4 pb-4 whitespace-pre-wrap text-sm text-surface-300 leading-relaxed">{rationale}</p>
          </details>
        )}
      </div>
    </section>
  );
}
