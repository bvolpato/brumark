"""Model pricing helpers."""

import json
from pathlib import Path
from typing import Any

from .results_store import default_data_dir

MODEL_PRICING_FILE = Path(__file__).with_name("model_pricing.json")


def load_model_pricing_data() -> dict[str, dict[str, Any]]:
    data: dict[str, dict[str, Any]] = {}
    if MODEL_PRICING_FILE.exists():
        with MODEL_PRICING_FILE.open() as f:
            data.update(json.load(f))
    user_pricing = default_data_dir() / "model_pricing.json"
    if user_pricing.is_file():
        try:
            with user_pricing.open() as f:
                overlay = json.load(f)
            if isinstance(overlay, dict):
                data.update(overlay)
        except (OSError, json.JSONDecodeError):
            pass
    return data


def estimate_usage_cost(
    model: str,
    usage: dict[str, Any],
    pricing_data: dict[str, dict[str, Any]],
) -> float:
    """Estimate cost from token usage when provider omits cost fields."""
    model_pricing = pricing_data.get(model)
    if not model_pricing:
        return 0.0

    input_tokens = usage.get("prompt_tokens", 0) or 0
    # A long prompt tier reprices the whole request, so `usage` must be one request.
    long_prompt = model_pricing.get("long_prompt")
    if long_prompt and input_tokens > long_prompt["threshold_tokens"]:
        model_pricing = {**model_pricing, **long_prompt}
    cached_input_tokens = min(
        usage.get("cached_input_tokens", 0) or 0,
        input_tokens,
    )
    input_rate = model_pricing.get("input_cost_per_m", 0)
    uncached_input_tokens = input_tokens - cached_input_tokens
    cache_write_cost = 0.0
    for duration in ("5m", "1h", "30m", "12h"):
        write_tokens = min(
            usage.get(f"cache_write_{duration}_input_tokens", 0) or 0,
            uncached_input_tokens,
        )
        uncached_input_tokens -= write_tokens
        cache_write_cost += write_tokens * model_pricing.get(
            f"cache_write_{duration}_cost_per_m", input_rate
        )
    uncached_input_rate = input_rate
    if model_pricing.get("uncached_input_writes_to_cache"):
        uncached_input_rate = model_pricing.get(
            "cache_write_30m_cost_per_m",
            model_pricing.get("cache_write_5m_cost_per_m", input_rate),
        )
    cached_input_cost_per_m = model_pricing.get(
        "cached_input_cost_per_m",
        model_pricing.get("input_cost_per_m", 0),
    )
    return (
        uncached_input_tokens * uncached_input_rate
        + cached_input_tokens * cached_input_cost_per_m
        + cache_write_cost
        + (usage.get("completion_tokens", 0) or 0)
        * model_pricing.get("output_cost_per_m", 0)
    ) / 1_000_000
