import { Braces, Code2 } from 'lucide-react';
import {
  modelVariant,
  reasoningEffortFromMetadata,
  type ReasoningEffort,
} from './modelVariant';

interface ModelVariantBadgeProps {
  modelName: string;
  metadata?: string | null;
  reasoningEffort?: ReasoningEffort;
}

export function ModelVariantBadge({
  modelName,
  metadata,
  reasoningEffort,
}: ModelVariantBadgeProps) {
  const variant = modelVariant(modelName);
  const effort = reasoningEffort ?? reasoningEffortFromMetadata(modelName, metadata);
  if (!variant && !effort) {
    return null;
  }

  return (
    <>
      {variant === 'code-ptc' && (
        <span
          className="model-variant-ptc inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide"
          title="OpenAI Code Interpreter orchestrated through Programmatic Tool Calling"
        >
          <Braces className="h-3 w-3" />
          PTC
        </span>
      )}
      {variant === 'code' && (
        <span
          className="model-variant-code inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide"
          title="OpenAI Code Interpreter enabled"
        >
          <Code2 className="h-3 w-3" />
          CODE
        </span>
      )}
      {effort && (
        <span
          className="text-xs text-surface-400"
          title={`Reasoning effort: ${effort}`}
        >
          ({effort})
        </span>
      )}
    </>
  );
}
