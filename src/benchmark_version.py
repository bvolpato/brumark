"""Benchmark corpus version metadata helpers."""

from __future__ import annotations

import json
from typing import Any, Iterable, Optional
from .benchmark_suite import SUITES, suite_from_metadata, validate_suite

# Keep this stable while iterating on a problem set. Bump only when freezing a
# corpus for coordinated multi-model reruns.
CURRENT_BENCHMARK_VERSION = "v10"
LEGACY_BENCHMARK_VERSION = "v2"
RETIRED_BENCHMARK_VERSION = "retired"
BENCHMARK_VERSION_METADATA_KEY = "benchmark_version"
RETIRED_BENCHMARK_MODELS: frozenset[str] = frozenset()


def load_metadata(raw_metadata: Optional[str]) -> dict[str, Any]:
    """Decode run metadata while tolerating legacy snapshots."""
    if not raw_metadata:
        return {}
    try:
        metadata = json.loads(raw_metadata)
    except json.JSONDecodeError:
        return {}
    return metadata if isinstance(metadata, dict) else {}


def benchmark_version(raw_metadata: Optional[str]) -> str:
    """Return explicit corpus version or legacy fallback for old snapshots."""
    metadata = load_metadata(raw_metadata)
    version = metadata.get(BENCHMARK_VERSION_METADATA_KEY)
    return version if isinstance(version, str) and version else LEGACY_BENCHMARK_VERSION


def benchmark_version_status(
    raw_metadata: Optional[str], model_name: Optional[str] = None
) -> dict[str, Any]:
    """Build API fields describing corpus-version freshness."""
    current_version = SUITES[suite_from_metadata(raw_metadata)]["corpus_revision"]
    if model_name in RETIRED_BENCHMARK_MODELS:
        return {
            "corpus_revision": benchmark_version(raw_metadata),
            "benchmark_version": RETIRED_BENCHMARK_VERSION,
            "current_benchmark_version": current_version,
            "is_stale": True,
        }

    version = benchmark_version(raw_metadata)
    return {
        "corpus_revision": version,
        "benchmark_version": version,
        "current_benchmark_version": current_version,
        "is_stale": version != current_version,
    }


def with_benchmark_version(raw_metadata: Optional[str], version: str) -> str:
    """Merge explicit corpus version into serialized run metadata."""
    metadata = load_metadata(raw_metadata)
    metadata[BENCHMARK_VERSION_METADATA_KEY] = version
    return json.dumps(metadata, sort_keys=True)


def annotate_run_versions(
    db, current_models: Iterable[str], suite: str = "v1"
) -> dict[str, int]:
    """Set selected models to current corpus version and all others to legacy."""
    selected = set(current_models)
    conn = db._get_connection()
    current_version = SUITES[validate_suite(suite)]["corpus_revision"]
    rows = conn.execute(
        "SELECT id, model_name, metadata FROM runs WHERE benchmark_suite = ?", (suite,)
    ).fetchall()
    known_models = {row["model_name"] for row in rows}
    unknown_models = selected - known_models
    if unknown_models:
        unknown = ", ".join(sorted(unknown_models))
        raise ValueError(f"Cannot annotate unknown model(s): {unknown}")

    current_count = 0
    stale_count = 0
    for row in rows:
        version = (
            current_version
            if row["model_name"] in selected
            else LEGACY_BENCHMARK_VERSION
        )
        conn.execute(
            "UPDATE runs SET metadata = ? WHERE id = ?",
            (with_benchmark_version(row["metadata"], version), row["id"]),
        )
        if version == current_version:
            current_count += 1
        else:
            stale_count += 1
    conn.commit()
    return {"current": current_count, "stale": stale_count}
