"""Suite identity is independent of corpus revision and model identity."""

import json
from pathlib import Path

SUITES = {
    "v1": {"id": "v1", "name": "V1", "corpus_revision": "v10"},
    "decisions_v1": {
        "id": "decisions_v1",
        "name": "Decisions V1",
        "corpus_revision": "decisions-v1.3",
        "problem_count": 211,
    },
}
ACTIVE_SUITES = tuple(
    suite for suite, info in SUITES.items() if info.get("active", True)
)
SUITE_METADATA_KEY = "benchmark_suite"


def validate_suite(suite: str) -> str:
    if suite not in SUITES:
        raise ValueError(f"Unknown benchmark suite: {suite}")
    return suite


def validate_execution_suite(suite: str) -> str:
    validate_suite(suite)
    if suite not in ACTIVE_SUITES:
        raise ValueError(
            f"Benchmark suite {suite} is retired. Its corpus and results remain available for read-only inspection."
        )
    return suite


def suite_from_metadata(raw_metadata) -> str:
    if isinstance(raw_metadata, dict):
        metadata = raw_metadata
    else:
        try:
            metadata = json.loads(raw_metadata or "{}")
        except (TypeError, ValueError):
            metadata = {}
    return (
        validate_suite(metadata.get(SUITE_METADATA_KEY, "v1"))
        if isinstance(metadata, dict)
        else "v1"
    )


def suite_fields(suite: str) -> dict:
    return {
        SUITE_METADATA_KEY: validate_suite(suite),
        "suite_name": SUITES[suite]["name"],
    }


def suite_problems_dir(problems_dir: str, suite: str) -> Path:
    root = Path(problems_dir)
    validate_suite(suite)
    if root.name == suite:
        return root
    if suite == "v1" and not (root / suite).exists():
        return root
    return root / suite


def snapshot_key(model_name: str, suite: str) -> str:
    return model_name if suite == "v1" else f"{suite}:{model_name}"
