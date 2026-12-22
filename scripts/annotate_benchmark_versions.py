#!/usr/bin/env -S uv run --script
"""Annotate model snapshots with current or stale benchmark corpus versions."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.benchmark_version import annotate_run_versions
from src.results_store import (
    DEFAULT_RESULTS_DIR,
    acquire_results_lock,
    export_results,
    load_results_database,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument(
        "--current-model",
        action="append",
        required=True,
        help="Model snapshot produced against current corpus; repeat for each model",
    )
    args = parser.parse_args()

    with acquire_results_lock(args.results_dir):
        with load_results_database(args.results_dir) as db:
            versions = annotate_run_versions(db, args.current_model)
            exported = export_results(db, args.results_dir)

    print(
        f"Annotated {versions['current']} current and {versions['stale']} stale "
        f"model snapshot(s); exported {exported['runs']} run(s), "
        f"{exported['results']} result(s), and {exported['chunks']} chunk(s)"
    )


if __name__ == "__main__":
    main()
