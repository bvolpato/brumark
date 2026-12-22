#!/usr/bin/env -S uv run
"""Run Decisions V1 against native decision APIs, one provider at a time."""

import argparse

from src.database import BenchmarkDatabase
from src.decisions.adapters import DecisionAdapter
from src.decisions.clef import (
    ClefDecisionAdapter,
    CloudflareWorkersAIDecisionAdapter,
)
from src.decisions.corpus import load_decision_cases
from src.decisions.report import write_comparison
from src.decisions.runner import run_provider
from src.results_store import (
    acquire_results_lock,
    default_results_dir,
    hydrate_results_sources,
    load_results_database,
)


def write_report(args, cases):
    with BenchmarkDatabase() as db:
        hydrate_results_sources(db, [*args.reference_results_dir, args.results_dir])
        return write_comparison(db, cases, args.report_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--provider",
        choices=("both", "typesafe", "openai", "clef", "cloudflare"),
        default="both",
    )
    parser.add_argument("--typesafe-key-file")
    parser.add_argument("--openai-key-file")
    parser.add_argument(
        "--clef-model",
        choices=("clef", "clef-flash"),
        default="clef-flash",
        help="Cloudflare Clef checkpoint, hosted or locally served",
    )
    parser.add_argument(
        "--clef-endpoint",
        default="http://127.0.0.1:8768",
        help="Base URL of the local Clef server",
    )
    parser.add_argument(
        "--clef-revision",
        help="Expected 40-character Hugging Face commit hash; required for --provider clef",
    )
    parser.add_argument("--clef-quantization", choices=("nf4", "bf16"), default="nf4")
    parser.add_argument(
        "--cloudflare-env-file",
        help="Plain KEY=value file for CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID; never executed",
    )
    parser.add_argument("--results-dir", default=default_results_dir())
    parser.add_argument(
        "--reference-results-dir",
        action="append",
        default=[],
        help="Read this additional snapshot store for comparisons; never write to it",
    )
    parser.add_argument("--report-dir")
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--continue", dest="continue_run", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.max_workers <= 16 or args.timeout <= 0:
        parser.error("Use 1 to 16 workers and a positive request timeout")
    if args.provider == "clef" and not args.report_only and not args.clef_revision:
        parser.error("--clef-revision is required with --provider clef")
    if args.report_dir is None:
        report_dirs = {
            "clef": "reports/decisions_v1_clef",
            "cloudflare": "reports/decisions_v1_cloudflare",
        }
        args.report_dir = report_dirs.get(args.provider, "reports")
    cases = load_decision_cases()
    if args.report_only:
        write_report(args, cases)
        return
    providers = ("typesafe", "openai") if args.provider == "both" else (args.provider,)
    # Check both credentials before reserving or starting the first model.
    adapters = [
        (
            ClefDecisionAdapter(
                args.clef_model,
                args.clef_revision,
                endpoint=args.clef_endpoint,
                quantization=args.clef_quantization,
                timeout=args.timeout,
            )
            if provider == "clef"
            else CloudflareWorkersAIDecisionAdapter(
                args.clef_model,
                env_file=args.cloudflare_env_file,
                timeout=args.timeout,
            )
            if provider == "cloudflare"
            else DecisionAdapter(
                provider,
                key_file=(
                    args.typesafe_key_file
                    if provider == "typesafe"
                    else args.openai_key_file
                ),
                timeout=args.timeout,
            )
        )
        for provider in providers
    ]
    with (
        acquire_results_lock(args.results_dir),
        load_results_database(args.results_dir, allow_missing=True) as db,
    ):
        for adapter in adapters:
            run_provider(
                db,
                args.results_dir,
                adapter,
                cases,
                continue_run=args.continue_run,
                max_workers=args.max_workers,
            )
        report = write_report(args, cases)
        if any(
            summary["status"] != "complete"
            for model, summary in report["models"].items()
            if model in {adapter.model for adapter in adapters}
        ):
            raise SystemExit(
                "Some cases lack valid answers. Use --continue to repair provider failures."
            )


if __name__ == "__main__":
    main()
