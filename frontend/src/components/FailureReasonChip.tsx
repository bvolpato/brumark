import type { FailureReason } from './failureReason';

export function FailureReasonChip({
  reason,
  className = '',
}: {
  reason: FailureReason | null;
  className?: string;
}) {
  if (!reason) return null;
  const toneClass = reason.tone === 'warning' ? 'status-chip-warning' : 'status-chip-error';
  return (
    <span
      className={`${toneClass} whitespace-nowrap ${className}`}
      title={reason.detail}
      data-failure-kind={reason.kind}
    >
      {reason.label}
    </span>
  );
}
