#!/usr/bin/env -S uv run
"""Benchmark pinned local models on the frozen Decisions V1 corpus."""

import argparse
import json
from pathlib import Path

from src.decisions.corpus import load_decision_cases
from src.decisions.local import LOCAL_MANIFEST, LocalDecisionAdapter
from src.decisions.local_report import write_local_comparison
from src.decisions.runner import corpus_digest, run_provider
from src.results_store import (
    acquire_results_lock,
    default_results_dir,
    load_results_database,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", choices=("all", *LOCAL_MANIFEST["models"]), default="all"
    )
    parser.add_argument("--endpoint", default="http://127.0.0.1:8766")
    parser.add_argument("--results-dir", default=default_results_dir())
    parser.add_argument("--continue", dest="continue_run", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    cases = load_decision_cases()
    if args.report_only:
        with load_results_database(args.results_dir) as db:
            write_local_comparison(db, cases)
        return
    names = LOCAL_MANIFEST["models"] if args.model == "all" else [args.model]
    context_path = Path("reports/decisions_v1_local_context.json")
    context = json.loads(context_path.read_text()) if context_path.exists() else None
    if context and context.get("corpus_sha256") != corpus_digest(cases):
        raise SystemExit(
            "The context audit uses a different corpus. Run scripts/audit_decision_context.mjs before inference."
        )
    with (
        acquire_results_lock(args.results_dir),
        load_results_database(args.results_dir) as db,
    ):
        for name in names:
            adapter = LocalDecisionAdapter(name, args.endpoint)
            if context:
                adapter.run_settings["local_inference"]["context_audit"] = context[
                    "models"
                ][name]["summary"]
            run_id = run_provider(
                db,
                args.results_dir,
                adapter,
                cases,
                continue_run=args.continue_run,
                max_workers=1,
            )
            if (
                json.loads(db.get_run(run_id)["metadata"])["decision_status"]
                != "complete"
            ):
                raise SystemExit(
                    "Some cases lack valid answers. Check the worker before using --continue."
                )
        write_local_comparison(db, cases)


if __name__ == "__main__":
    main()
