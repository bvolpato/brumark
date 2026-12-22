"""Execution guardrails for benchmark model runs."""

from __future__ import annotations

import json
from typing import Any, Optional

from .benchmark_suite import SUITES, suite_from_metadata
from .benchmark_version import (
    BENCHMARK_VERSION_METADATA_KEY,
    load_metadata,
)

DEFAULT_BENCHMARK_MODEL = "xai/grok-4.7:high"
DEFAULT_JUDGE_MODEL = "openai/gpt-6-luna:low"
EXPERIMENTAL_OPENAI_TOOL_VARIANTS: frozenset[str] = frozenset()

DIRECT_OPENAI_BENCHMARK_MODELS = frozenset(
    {
        "openai/gpt-5-mini:minimal",
        "openai/gpt-5-mini:low",
        "openai/gpt-5-mini:medium",
        "openai/gpt-5-mini:high",
        "openai/gpt-5.4",
        "openai/gpt-5.4-mini:none",
        "openai/gpt-5.4-mini:low",
        "openai/gpt-5.4-mini:medium",
        "openai/gpt-5.4-mini:high",
        "openai/gpt-5.4-mini:xhigh",
        "openai/gpt-5.4-nano:none",
        "openai/gpt-5.4-nano:low",
        "openai/gpt-5.4-nano:medium",
        "openai/gpt-5.4-nano:high",
        "openai/gpt-5.4-nano:xhigh",
        "openai/gpt-5.5",
        *(
            f"openai/{model}:{effort}"
            for model in ("gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna")
            for effort in ("low", "medium", "high", "xhigh", "max")
        ),
        *(
            f"openai/{model}:{effort}"
            for model in ("gpt-6-sol", "gpt-6-luna")
            for effort in ("none", "low", "medium", "high", "xhigh", "max")
        ),
        *(
            f"openai/{model}:{effort}"
            for model in ("gpt-6.1-sol", "gpt-6.1-terra")
            for effort in ("none", "low", "medium", "high", "xhigh", "max")
            if model != "gpt-6.1-sol" or effort != "none"
        ),
        *(
            f"openai/{model}:{effort}"
            for model in ("gpt-6.2-astra", "gpt-6.2-sol")
            for effort in ("low", "medium", "high", "xhigh", "max")
        ),
    }
)
DIRECT_ANTHROPIC_BENCHMARK_MODELS = frozenset(
    {
        *(
            f"anthropic/{model}:{effort}"
            for model in (
                "sonnet-5",
                "opus-5",
                "sonnet-5.5",
                "opus-5.5",
                "haiku-5.5",
                "mythos-5.2",
                "fable-5.2",
            )
            for effort in ("low", "medium", "high", "xhigh", "max")
        ),
        "anthropic/haiku-4.5",
    }
)
XAI_BENCHMARK_MODELS = frozenset(
    {
        "xai/grok-4.7",
        *(f"xai/grok-4.7:{effort}" for effort in ("low", "medium", "high", "xhigh")),
        "xai/grok-4.6",
        *(f"xai/grok-4.6:{effort}" for effort in ("low", "medium", "high", "xhigh")),
        "xai/grok-4.5",
        *(
            f"xai/grok-4.5:{effort}"
            for effort in ("minimal", "low", "medium", "high", "xhigh", "max")
        ),
        "xai/grok-4.20",
        "xai/grok-4.3",
    }
)
DEEPSEEK_REASONING_BENCHMARK_MODELS = frozenset(
    f"deepseek/{model}:{effort}"
    for model in (
        "deepseek-v4-flash-0731",
        "deepseek-v4-pro-0813",
        "deepseek-v4.1-flash",
    )
    for effort in ("low", "high", "max")
)
OPENROUTER_BENCHMARK_MODELS = frozenset(
    {
        "cohere/north-mini-code:free",
        "deepseek/deepseek-v4-flash",
        "deepseek/deepseek-v4-pro",
        *DEEPSEEK_REASONING_BENCHMARK_MODELS,
        "google/gemma-4-26b-a4b-it:free",
        "google/gemma-4-31b-it:free",
        "dots-studio/dots-3-note-preview:free",
        "liquid/lfm-2.5-2.6b:free",
        "nex-agi/nex-n2-pro:free",
        "nvidia/nemotron-3-nano-30b-a3b:free",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "nvidia/nemotron-3.5-lightning:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "nvidia/nemotron-3-super-120b-a12b:free",
        "openai/gpt-oss-120b:free",
        "openai/gpt-oss-20b:free",
        "poolside/laguna-m.1:free",
        "poolside/laguna-xs.2:free",
        "recursive/flint-v1.0:free",
        "tencent/hy3:free",
        "tencent/hy3:low",
        "tencent/hy3:high",
        "xingchen-agi/xing4.0-29b-a4b:free",
        "z-ai/glm-4.5-air:free",
    }
)
FIREWORKS_BENCHMARK_MODELS = frozenset({"moonshotai/kimi-k2.6"})
CEREBRAS_BENCHMARK_MODELS = frozenset({"cerebras/gemma-4-31b"})
META_BENCHMARK_MODELS = frozenset(
    {
        "meta/muse-spark-1.1:minimal",
        "meta/muse-spark-1.1:low",
        "meta/muse-spark-1.1:medium",
        "meta/muse-spark-1.1:high",
        "meta/muse-spark-1.1:xhigh",
        "meta/muse-spark-1.3:low",
        "meta/muse-spark-1.3:medium",
        "meta/muse-spark-1.3:high",
        "meta/muse-spark-1.3:xhigh",
    }
)
CODEX_BENCHMARK_MODELS = frozenset(
    {
        *(f"codex/gpt-5.4:{effort}" for effort in ("low", "medium", "high", "xhigh")),
        *(
            f"codex/gpt-5.4-mini:{effort}"
            for effort in ("low", "medium", "high", "xhigh")
        ),
        *(f"codex/gpt-5.5:{effort}" for effort in ("low", "medium", "high", "xhigh")),
    }
)
GEMINI_BENCHMARK_MODELS = frozenset(
    {
        *(
            f"google/{model}:{effort}"
            for model in ("gemini-4-neon", "gemini-4-carbon", "gemini-4-argon")
            for effort in ("low", "medium", "high")
        ),
        *(
            f"google/gemini-4-hydrogen:{effort}"
            for effort in ("low", "medium", "high", "xhigh")
        ),
        "google/gemini-3.1-pro-preview",
        "google/gemini-2.5-pro",
    }
)
VERTEX_FLASH_EFFORTS_BY_MODEL = {
    "google/gemini-4-hydrogen": ("low", "medium", "high", "xhigh"),
}
VERTEX_BENCHMARK_MODELS = frozenset(
    f"{model}:{effort}"
    for model, efforts in VERTEX_FLASH_EFFORTS_BY_MODEL.items()
    for effort in efforts
)
BASETEN_DIRECT_BENCHMARK_MODELS = frozenset(
    {
        "baseten/deepseek-ai/DeepSeek-V4.1-Flash:max",
        "baseten/zai-org/GLM-5.3:max",
        "baseten/zai-org/GLM-5.3-Flash:max",
    }
)
ALLOWED_BENCHMARK_MODELS = frozenset(
    DIRECT_OPENAI_BENCHMARK_MODELS
    | DIRECT_ANTHROPIC_BENCHMARK_MODELS
    | XAI_BENCHMARK_MODELS
    | CODEX_BENCHMARK_MODELS
    | FIREWORKS_BENCHMARK_MODELS
    | CEREBRAS_BENCHMARK_MODELS
    | META_BENCHMARK_MODELS
    | OPENROUTER_BENCHMARK_MODELS
    | GEMINI_BENCHMARK_MODELS
    | VERTEX_BENCHMARK_MODELS
    | BASETEN_DIRECT_BENCHMARK_MODELS
)
REASONING_EFFORT_BENCHMARK_MODELS = frozenset(
    DIRECT_OPENAI_BENCHMARK_MODELS
    | DIRECT_ANTHROPIC_BENCHMARK_MODELS
    | XAI_BENCHMARK_MODELS
    | CODEX_BENCHMARK_MODELS
    | CEREBRAS_BENCHMARK_MODELS
    | META_BENCHMARK_MODELS
    | DEEPSEEK_REASONING_BENCHMARK_MODELS
    | GEMINI_BENCHMARK_MODELS
    | VERTEX_BENCHMARK_MODELS
    | BASETEN_DIRECT_BENCHMARK_MODELS
    | frozenset({"tencent/hy3", "tencent/hy3:low", "tencent/hy3:high"})
)
ALLOWED_JUDGE_MODELS = frozenset(
    {
        "anthropic/sonnet-5:low",
        "anthropic/sonnet-5:xhigh",
        "codex/gpt-5.4-mini:low",
        "codex/gpt-5.6-luna:low",
        "codex/gpt-6-luna:low",
        "google/gemini-3.1-pro-preview",
        "openai/gpt-5.4-mini:low",
        "openai/gpt-6-luna:low",
        "openai/gpt-6-luna:high",
        "openai/gpt-6-sol:low",
        "openai/gpt-5.6-luna:low",
        "openai/gpt-5.6-luna:high",
        "openai/gpt-5.6-sol:low",
        "openrouter/openai/gpt-6-luna:low",
        "xai/grok-4.7:low",
        "xai/grok-4.6:low",
    }
)
MAX_FRESH_RUNS_PER_MODEL = 10
POLICY_METADATA_KEY = "benchmark_policy"
FRESH_RUN_COUNT_KEY = "fresh_runs"


class BenchmarkPolicyError(ValueError):
    """Raised when benchmark execution violates configured guardrails."""


class BenchmarkRunLimitError(BenchmarkPolicyError):
    """Raised when model exhausted fresh benchmark execution budget."""


def validate_allowed_model(model: str, *, role: str = "benchmark") -> str:
    """Reject model executions outside explicitly allowed calibration set."""
    allowed_models = (
        ALLOWED_JUDGE_MODELS if role == "judge" else ALLOWED_BENCHMARK_MODELS
    )
    if model not in allowed_models:
        allowed = ", ".join(sorted(allowed_models))
        raise BenchmarkPolicyError(
            f"Model '{model}' is not allowed for {role} execution. Allowed: {allowed}"
        )
    return model


def fresh_run_count(raw_metadata: Optional[str]) -> int:
    """Return persisted fresh-run count for one canonical model run."""
    metadata = load_metadata(raw_metadata)
    policy = metadata.get(POLICY_METADATA_KEY)
    if not isinstance(policy, dict):
        return 0
    count = policy.get(FRESH_RUN_COUNT_KEY, 0)
    if not isinstance(count, int) or count < 0:
        raise BenchmarkPolicyError("Invalid persisted benchmark fresh-run count")
    return count


def build_run_metadata(
    raw_metadata: Optional[str],
    settings: dict[str, Any],
    *,
    consume_fresh_run: bool,
    fresh_run_count_floor: int = 0,
) -> str:
    """Merge runner settings and persist fresh-run budget consumption."""
    metadata = load_metadata(raw_metadata)
    if type(fresh_run_count_floor) is not int or fresh_run_count_floor < 0:
        raise BenchmarkPolicyError("Invalid benchmark fresh-run count floor")
    count = max(fresh_run_count(raw_metadata), fresh_run_count_floor)
    if consume_fresh_run:
        if count >= MAX_FRESH_RUNS_PER_MODEL:
            raise BenchmarkRunLimitError(
                f"Fresh benchmark run limit reached: {count}/{MAX_FRESH_RUNS_PER_MODEL}"
            )
        count += 1

    metadata.update(settings)
    metadata[BENCHMARK_VERSION_METADATA_KEY] = SUITES[
        suite_from_metadata(metadata)
    ]["corpus_revision"]
    metadata[POLICY_METADATA_KEY] = {
        FRESH_RUN_COUNT_KEY: count,
        "max_fresh_runs": MAX_FRESH_RUNS_PER_MODEL,
    }
    return json.dumps(metadata, sort_keys=True)
