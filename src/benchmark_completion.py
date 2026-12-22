"""Benchmark run completion helpers."""

from __future__ import annotations

from functools import lru_cache
import re
from typing import Any, Optional

from .problem_loader import ProblemLoader

OUTPUT_LIMIT_REASONS = ("max_output_tokens", "max_tokens", "length")


def is_output_limited(error_message: Optional[str]) -> bool:
    return bool(
        re.match(
            rf"^incomplete response: (?:{'|'.join(OUTPUT_LIMIT_REASONS)})(?:$|[:\s])",
            error_message or "",
            re.IGNORECASE,
        )
    )


@lru_cache(maxsize=3)
def current_problem_count(suite: str = "v1") -> int:
    """Return current benchmark corpus size."""
    return len(ProblemLoader(suite=suite).load_all_problems())


def benchmark_completion_status(
    total_problems: int,
    completed_at: Any,
    *,
    is_stale: bool,
    expected_problem_count: Optional[int] = None,
    retryable_problem_count: int = 0,
    incomplete_problem_count: int = 0,
    output_limited_problem_count: int = 0,
    suite: str = "v1",
) -> dict[str, Any]:
    """Describe whether a run covered its corpus without unresolved failures."""
    total = int(total_problems or 0)
    expected = (
        total
        if is_stale
        else (
            expected_problem_count
            if expected_problem_count is not None
            else current_problem_count(suite)
        )
    )
    return {
        "expected_problem_count": expected,
        "is_complete": bool(completed_at)
        and (
            is_stale
            or (
                total == expected
                and retryable_problem_count <= output_limited_problem_count
                and incomplete_problem_count == output_limited_problem_count
            )
        ),
    }
