#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Backfill result costs from stored token usage and model pricing."""

import argparse
from contextlib import nullcontext
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pricing import estimate_usage_cost, load_model_pricing_data  # noqa: E402
from src.results_store import acquire_results_lock  # noqa: E402

DEFAULT_RESULTS_DIR = "benchmark_results"
# A row for one of these problem types sums the usage of several requests.
MULTI_REQUEST_PROBLEM_TYPES = frozenset({"tools"})


@dataclass
class BackfillStats:
    rows: int = 0
    changed: int = 0
    runs_changed: int = 0
    before_cost: float = 0.0
    after_cost: float = 0.0


def usage_from_row(row) -> dict[str, int]:
    return {
        "prompt_tokens": int(row.get("prompt_tokens") or 0),
        "cached_input_tokens": int(row.get("cached_input_tokens") or 0),
        "cache_write_5m_input_tokens": int(row.get("cache_write_5m_input_tokens") or 0),
        "cache_write_1h_input_tokens": int(row.get("cache_write_1h_input_tokens") or 0),
        "completion_tokens": int(row.get("completion_tokens") or 0),
    }


def row_cost(model_name: str, row, pricing_data) -> float:
    """Price one stored row.

    A multi-request row does not record the prompt length of each request. If a
    long prompt tier can apply, keep a stored cost that the two tiers can
    produce. Otherwise use the lower tier.
    """
    usage = usage_from_row(row)
    model_pricing = pricing_data.get(model_name) or {}
    long_prompt = model_pricing.get("long_prompt")
    if not (
        long_prompt
        and row.get("problem_type") in MULTI_REQUEST_PROBLEM_TYPES
        and usage["prompt_tokens"] > long_prompt["threshold_tokens"]
    ):
        return estimate_usage_cost(model_name, usage, pricing_data)
    base = {k: v for k, v in model_pricing.items() if k != "long_prompt"}
    lower = estimate_usage_cost(model_name, usage, {model_name: base})
    upper = estimate_usage_cost(model_name, usage, {model_name: base | long_prompt})
    stored = float(row.get("cost") or 0.0)
    return stored if lower - 1e-12 <= stored <= upper + 1e-12 else lower


def read_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, value) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def backfill_result_costs(
    *,
    results_dir: str = DEFAULT_RESULTS_DIR,
    model_names: Sequence[str] | None = None,
    write: bool = False,
) -> BackfillStats:
    with acquire_results_lock(results_dir) if write else nullcontext():
        return _backfill_result_costs(
            results_dir=results_dir, model_names=model_names, write=write
        )


def _backfill_result_costs(
    *, results_dir: str, model_names: Sequence[str] | None, write: bool
) -> BackfillStats:
    pricing_data = load_model_pricing_data()
    stats = BackfillStats()
    snapshot_dir = Path(results_dir)
    manifest = read_json(snapshot_dir / "manifest.json")
    requested_models = set(model_names or [])

    for model_snapshot in manifest["models"]:
        model_name = model_snapshot["model_name"]
        if requested_models and model_name not in requested_models:
            continue
        if model_name not in pricing_data:
            continue

        run_file = snapshot_dir / model_snapshot["run_file"]
        run_snapshot = read_json(run_file)
        run_cost = 0.0
        model_changed = False

        for chunk_meta in model_snapshot["result_chunks"]:
            chunk_file = snapshot_dir / chunk_meta["path"]
            rows = read_json(chunk_file)
            chunk_changed = False
            for row in rows:
                if row.get("invalidated_at") is not None:
                    continue
                stats.rows += 1
                old_cost = float(row.get("cost") or 0.0)
                new_cost = row_cost(model_name, row, pricing_data)
                stats.before_cost += old_cost
                stats.after_cost += new_cost
                run_cost += new_cost
                if abs(old_cost - new_cost) <= 1e-12:
                    continue
                stats.changed += 1
                chunk_changed = True
                model_changed = True
                row["cost"] = new_cost
            if write and chunk_changed:
                write_json(chunk_file, rows)

        old_run_cost = float(run_snapshot.get("total_cost") or 0.0)
        if abs(old_run_cost - run_cost) > 1e-12:
            model_changed = True
            if write:
                run_snapshot["total_cost"] = run_cost
                write_json(run_file, run_snapshot)
        if model_changed:
            stats.runs_changed += 1

    if write and stats.runs_changed:
        # Running dashboards use manifest modification time to refresh their cache.
        (snapshot_dir / "manifest.json").touch()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--model", action="append", dest="models")
    parser.add_argument("--write", action="store_true", help="Export updated JSON")
    args = parser.parse_args()

    stats = backfill_result_costs(
        results_dir=args.results_dir,
        model_names=args.models,
        write=args.write,
    )
    mode = "write" if args.write else "dry-run"
    print(
        f"{mode}: {stats.changed}/{stats.rows} result cost(s) changed across "
        f"{stats.runs_changed} run(s); total ${stats.before_cost:.6f} -> "
        f"${stats.after_cost:.6f}"
    )
    if not args.write:
        print("Pass --write to export updated JSON snapshots.")


if __name__ == "__main__":
    main()
