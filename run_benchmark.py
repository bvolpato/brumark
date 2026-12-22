#!/usr/bin/env python3
"""Main entry point for running benchmarks."""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.runner import BenchmarkRunner
from src.benchmark_suite import validate_execution_suite
from src.llm_client import OPENAI_RESPONSES_REASONING_EFFORTS
from src.benchmark_policy import (
    ALLOWED_BENCHMARK_MODELS,
    ALLOWED_JUDGE_MODELS,
    DEFAULT_BENCHMARK_MODEL,
    DEFAULT_JUDGE_MODEL,
)
from src.results_store import (
    acquire_results_lock,
    default_extra_problems_dirs,
    default_results_dir,
    export_results,
    hydrate_results,
    load_results_database,
)


import os


def load_api_key_file(path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        api_key = path.read_text().strip()
    except OSError as error:
        raise ValueError(f"Unable to read --api-key-file: {error}") from error
    if not api_key:
        raise ValueError("--api-key-file is empty")
    return api_key


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Run LLM benchmark")
    parser.add_argument(
        "--suite",
        choices=["v1"],
        default="v1",
        help="Benchmark suite (default: v1)",
    )
    parser.add_argument(
        "--model",
        type=str,
        choices=sorted(ALLOWED_BENCHMARK_MODELS),
        default=DEFAULT_BENCHMARK_MODEL,
        help=f"Benchmark model (default: {DEFAULT_BENCHMARK_MODEL})",
    )
    parser.add_argument(
        "--problems-dir",
        type=str,
        default="problems",
        help="Directory containing problem files (default: problems)",
    )
    parser.add_argument(
        "--extra-problems-dir",
        action="append",
        default=[],
        help="Additional drop-in problems directory (repeatable; ~/.brumark/problems and BRUMARK_PROBLEMS_DIR are also loaded when present)",
    )
    parser.add_argument(
        "--results-dir",
        type=str,
        default=default_results_dir(),
        help="Path to JSON result snapshots (default: ~/.brumark/results or BRUMARK_RESULTS_DIR)",
    )
    parser.add_argument(
        "--api-key-file",
        type=Path,
        default=None,
        help="Read benchmark model API key from this file without changing provider environment variables",
    )
    parser.add_argument(
        "--types",
        type=str,
        nargs="+",
        choices=[
            "qa",
            "coding",
            "analysis",
            "writing",
            "tools",
            "exact",
            "datadog_query",
        ],
        help="Problem types to run (default: all)",
    )
    parser.add_argument(
        "--categories", type=str, nargs="+", help="Categories to run (default: all)"
    )
    parser.add_argument(
        "--problem",
        action="append",
        dest="problem_names",
        metavar="PROBLEM_NAME",
        help="Run only this exact problem name; repeat to select multiple problems",
    )
    parser.add_argument(
        "--limit", type=int, help="Maximum number of problems to run (default: all)"
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (default: 0.0)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=BenchmarkRunner.DEFAULT_MAX_TOKENS,
        help=f"Maximum tokens for responses (default: {BenchmarkRunner.DEFAULT_MAX_TOKENS})",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress verbose output")
    parser.add_argument(
        "--checkpoint-every", type=int, default=None,
        help="Export progress after this many results (default: 1 for continue repairs, 10 for fresh runs)",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=BenchmarkRunner.DEFAULT_MAX_WORKERS,
        help=f"Maximum number of parallel workers (default: {BenchmarkRunner.DEFAULT_MAX_WORKERS})",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="Seconds per problem; 0 disables request/read and problem deadlines "
        "(default: unlimited for direct OpenAI, 1800 for other providers)",
    )
    parser.add_argument(
        "--openai-background",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Submit direct OpenAI requests in the background and poll the same response ID "
        "(default with no timeout); use --no-openai-background for foreground SSE",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=BenchmarkRunner.DEFAULT_PROBLEM_RETRIES,
        help=f"Number of retries on timeout (default: {BenchmarkRunner.DEFAULT_PROBLEM_RETRIES})",
    )
    parser.add_argument(
        "--retry-delay",
        type=int,
        default=5,
        help="Seconds to wait between retries (default: 5)",
    )
    parser.add_argument(
        "--request-delay",
        type=float,
        default=BenchmarkRunner.DEFAULT_REQUEST_DELAY,
        help=f"Minimum seconds between problem starts (default: {BenchmarkRunner.DEFAULT_REQUEST_DELAY})",
    )
    parser.add_argument(
        "--judge-model",
        type=str,
        choices=sorted(ALLOWED_JUDGE_MODELS),
        default=None,
        help=f"Model to use as LLM judge (default: {DEFAULT_JUDGE_MODEL})",
    )
    parser.add_argument(
        "--reasoning-effort",
        choices=sorted(OPENAI_RESPONSES_REASONING_EFFORTS),
        default=BenchmarkRunner.DEFAULT_REASONING_EFFORT,
        help=f"OpenAI Responses reasoning effort (default: {BenchmarkRunner.DEFAULT_REASONING_EFFORT})",
    )
    parser.add_argument(
        "--anthropic-task-budget",
        type=int,
        default=None,
        help="Model-visible Anthropic task budget in tokens (minimum: 20000)",
    )
    parser.add_argument(
        "--continue",
        action="store_true",
        dest="continue_run",
        help="Repair canonical run, retrying missing, invalidated, content-changed, timeout, and other bad-termination results",
    )
    parser.add_argument(
        "--keep-output-limited",
        action="store_true",
        help="During --continue, keep output-limited scores for unchanged problems.",
    )
    parser.add_argument(
        "--missing-only",
        action="store_true",
        help="When used with --continue, retry only missing, invalidated, or content-changed results",
    )
    parser.add_argument(
        "--output-limited-only",
        action="store_true",
        help="With --continue, retry only active results that reached the output limit.",
    )
    parser.add_argument(
        "--run-id",
        type=int,
        default=None,
        help="Explicit canonical run ID to repair or mark (default: latest run for --model)",
    )
    parser.add_argument(
        "--mark-incorrect",
        action="append",
        default=[],
        metavar="PROBLEM_NAME",
        help="Invalidate one problem result in the target run so --continue retries it; repeat for multiple problems",
    )
    parser.add_argument(
        "--reason",
        type=str,
        default="Marked incorrect manually",
        help="Reason stored when using --mark-incorrect",
    )

    args = parser.parse_args()
    try:
        validate_execution_suite(args.suite)
    except ValueError as error:
        parser.error(str(error))
    if args.checkpoint_every is not None and args.checkpoint_every < 1:
        parser.error("--checkpoint-every must be positive")

    if args.timeout is not None and args.timeout < 0:
        parser.error("--timeout must be non-negative (0 disables it)")
    if args.missing_only and not args.continue_run:
        parser.error("--missing-only requires --continue")
    if args.keep_output_limited and not args.continue_run:
        parser.error("--keep-output-limited requires --continue")
    if args.output_limited_only and not args.continue_run:
        parser.error("--output-limited-only requires --continue")
    if args.output_limited_only and (args.missing_only or args.keep_output_limited):
        parser.error(
            "--output-limited-only cannot be combined with --missing-only or --keep-output-limited"
        )
    if args.output_limited_only and args.mark_incorrect:
        parser.error("--output-limited-only cannot be combined with --mark-incorrect")
    if args.anthropic_task_budget is not None and args.anthropic_task_budget < 20_000:
        parser.error("--anthropic-task-budget must be at least 20000")
    try:
        model_api_key = load_api_key_file(args.api_key_file)
    except ValueError as error:
        parser.error(str(error))

    try:
        results_lock = acquire_results_lock(args.results_dir)
    except RuntimeError as e:
        parser.error(str(e))

    if args.run_id is not None and (args.continue_run or args.mark_incorrect):
        with load_results_database(args.results_dir, allow_missing=True) as db:
            run_row = db.get_run(args.run_id)
            if run_row is None:
                print(f"\n✗ Run {args.run_id} not found")
                sys.exit(1)
            args.model = run_row["model_name"]
            if run_row["benchmark_suite"] != args.suite:
                parser.error(
                    f"Run {args.run_id} belongs to suite {run_row['benchmark_suite']}, not {args.suite}"
                )

    extra_problems_dirs = [*default_extra_problems_dirs(), *args.extra_problems_dir]

    # Create runner
    runner = BenchmarkRunner(
        model=args.model,
        suite=args.suite,
        api_key=model_api_key,
        problems_dir=args.problems_dir,
        extra_problems_dirs=extra_problems_dirs,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        max_workers=args.max_workers,
        problem_timeout=args.timeout,
        problem_retries=args.retries,
        retry_delay=args.retry_delay,
        request_delay=args.request_delay,
        judge_model=args.judge_model,
        reasoning_effort=args.reasoning_effort,
        anthropic_task_budget=args.anthropic_task_budget,
        openai_background=args.openai_background,
    )

    try:
        hydrated = hydrate_results(runner.db, args.results_dir, allow_missing=True)
        if hydrated["runs"]:
            print(
                f"Loaded JSON snapshots: "
                f"{hydrated['runs']} run(s), {hydrated['results']} result(s)"
            )

        if args.mark_incorrect:
            target_run = (
                runner.db.get_run(args.run_id)
                if args.run_id is not None
                else runner.db.get_latest_run_for_model(args.model, args.suite)
            )
            if target_run is None:
                print("\n✗ No target run found for --mark-incorrect")
                exit_code = 1
                return

            target_run_id = target_run["id"]
            for problem_name in args.mark_incorrect:
                count = runner.db.invalidate_results(
                    target_run_id, problem_name, args.reason
                )
                if count:
                    print(
                        f"Marked '{problem_name}' invalid in run {target_run_id} ({count} row(s))"
                    )
                else:
                    print(
                        f"No active result found for '{problem_name}' in run {target_run_id}"
                    )

            stats = runner.db.recompute_run(target_run_id)
            print(
                f"Recomputed run {target_run_id}: "
                f"{stats['passed']}/{stats['total']} passed, score={stats['score']:.2f}%"
            )

            if not args.continue_run:
                exit_code = 0
                return

        # Run benchmark
        def checkpoint_fresh_run(run_id):
            exported = export_results(runner.db, args.results_dir)
            print(
                f"Reserved fresh execution for run {run_id} in JSON snapshots: "
                f"{exported['runs']} run(s), {exported['results']} result(s)"
            )

        def checkpoint_progress(run_id, completed):
            interval = args.checkpoint_every or (1 if args.continue_run else 10)
            if completed % interval:
                return
            runner.db.recompute_run(run_id, completed=False)
            exported = export_results(runner.db, args.results_dir)
            print(
                f"Checkpointed run {run_id} after {completed} result(s): "
                f"{exported['runs']} run(s), {exported['results']} result(s)"
            )

        run_id = runner.run_benchmark(
            problem_types=args.types,
            categories=args.categories,
            problem_names=args.problem_names,
            limit=args.limit,
            continue_run=args.continue_run,
            missing_only=args.missing_only,
            keep_output_limited=args.keep_output_limited,
            output_limited_only=args.output_limited_only,
            run_id=args.run_id,
            verbose=not args.quiet,
            on_fresh_run_reserved=checkpoint_fresh_run,
            on_result_recorded=checkpoint_progress,
        )

        if run_id > 0:
            print(f"\n✓ Benchmark completed successfully! Run ID: {run_id}")
            print(f"Results saved to: {args.results_dir}")
            exit_code = 0
        else:
            print("\n✗ Benchmark failed!")
            exit_code = 1
    finally:
        try:
            exported = export_results(runner.db, args.results_dir)
            print(
                f"Exported JSON snapshots: "
                f"{exported['runs']} run(s), {exported['results']} result(s)"
            )
        finally:
            runner.close()
            results_lock.close()

    # Force exit to ensure we don't hang on lingering threads from user code execution
    sys.stdout.flush()
    os._exit(exit_code)


if __name__ == "__main__":
    main()
