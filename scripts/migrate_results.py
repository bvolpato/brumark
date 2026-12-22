#!/usr/bin/env -S uv run --script
"""Export committed JSON snapshots or hydrate disposable SQLite runtime cache."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.results_store import (
    DEFAULT_RESULTS_DIR,
    export_database,
    hydrate_database,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--db",
        required=True,
        help="File-backed SQLite path for legacy export or container hydration",
    )
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("export", help="Export SQLite contents into JSON snapshots")
    subparsers.add_parser("hydrate", help="Rebuild SQLite cache from JSON snapshots")
    args = parser.parse_args()

    if args.command == "export":
        stats = export_database(args.db, args.results_dir)
        action = "Exported"
    else:
        stats = hydrate_database(args.db, args.results_dir)
        action = "Hydrated"

    print(
        f"{action} {stats['runs']} run(s) and {stats['results']} result(s) "
        f"across {stats['chunks']} chunk(s)"
    )


if __name__ == "__main__":
    main()
