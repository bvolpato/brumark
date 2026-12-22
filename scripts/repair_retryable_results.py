#!/usr/bin/env -S uv run
"""Retry only benchmark rows with missing or retryable system terminations."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from src.benchmark_policy import DEFAULT_JUDGE_MODEL
from src.results_store import DEFAULT_RESULTS_DIR, load_results_database
from src.runner import BenchmarkRunner


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def retryable_snapshot(model: str, results_dir: str) -> dict[str, object]:
    with load_results_database(results_dir, allow_missing=False) as db:
        run = db.get_latest_run_for_model(model)
        if run is None:
            raise RuntimeError(f"No run found for {model}")
        active = db.get_active_result_map(run["id"])
        problems = sorted(
            name
            for name, row in active.items()
            if BenchmarkRunner._result_needs_retry(row)
        )
        return {
            "model": model,
            "run_id": run["id"],
            "retryable": len(problems),
            "problems": problems,
        }


def command_for_snapshot(
    snapshot: dict[str, object],
    *,
    results_dir: str,
    max_workers: int,
    retries: int,
    retry_delay: int,
    judge_model: str,
) -> list[str]:
    model = str(snapshot["model"])
    effort = model.rsplit(":", 1)[-1]
    command = [
        "uv",
        "run",
        "./run_benchmark.py",
        "--model",
        model,
        "--reasoning-effort",
        effort,
        "--results-dir",
        results_dir,
        "--run-id",
        str(snapshot["run_id"]),
        "--max-workers",
        str(max_workers),
        "--timeout",
        "1800",
        "--retries",
        str(retries),
        "--retry-delay",
        str(retry_delay),
        "--judge-model",
        judge_model,
        "--continue",
        "--quiet",
    ]
    for problem in snapshot["problems"]:
        command.extend(["--problem", str(problem)])
    return command


def write_status(path: Path, payload: dict[str, object]) -> None:
    value = {**payload, "updated_at": now()}
    temporary = path.with_suffix(f"{path.suffix}.tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="append", required=True, dest="models")
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument(
        "--status-file",
        default="/tmp/brumark-retryable-repair.json",
    )
    parser.add_argument("--max-passes", type=int, default=3)
    parser.add_argument("--stable-passes", type=int, default=3)
    parser.add_argument("--max-workers", type=int, default=8)
    parser.add_argument("--retries", type=int, default=0)
    parser.add_argument("--retry-delay", type=int, default=15)
    parser.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    args = parser.parse_args()

    if args.max_passes < 1:
        parser.error("--max-passes must be positive")
    if args.stable_passes < 1:
        parser.error("--stable-passes must be positive")
    if not 1 <= args.max_workers <= BenchmarkRunner.DEFAULT_MAX_WORKERS:
        parser.error(
            f"--max-workers must be between 1 and "
            f"{BenchmarkRunner.DEFAULT_MAX_WORKERS}"
        )
    if args.retries < 0:
        parser.error("--retries must be non-negative")
    if args.retry_delay < 0:
        parser.error("--retry-delay must be non-negative")

    status_path = Path(args.status_file)
    stable_count = 0
    previous_signature: tuple[tuple[str, tuple[str, ...]], ...] | None = None

    for pass_number in range(1, args.max_passes + 1):
        before = [
            retryable_snapshot(model, args.results_dir) for model in args.models
        ]
        pending = [snapshot for snapshot in before if snapshot["retryable"]]
        if not pending:
            write_status(
                status_path,
                {
                    "state": "complete",
                    "pass": pass_number - 1,
                    "snapshots": before,
                },
            )
            return 0

        write_status(
            status_path,
            {
                "state": "running",
                "pass": pass_number,
                "snapshots": before,
            },
        )
        for snapshot in pending:
            command = command_for_snapshot(
                snapshot,
                results_dir=args.results_dir,
                max_workers=args.max_workers,
                retries=args.retries,
                retry_delay=args.retry_delay,
                judge_model=args.judge_model,
            )
            print(f"[{now()}] running: {' '.join(command)}", flush=True)
            result = subprocess.run(command, check=False)
            if result.returncode != 0:
                write_status(
                    status_path,
                    {
                        "state": "failed",
                        "pass": pass_number,
                        "model": snapshot["model"],
                        "returncode": result.returncode,
                        "snapshots": [
                            retryable_snapshot(model, args.results_dir)
                            for model in args.models
                        ],
                    },
                )
                return result.returncode

        after = [
            retryable_snapshot(model, args.results_dir) for model in args.models
        ]
        signature = tuple(
            (str(snapshot["model"]), tuple(snapshot["problems"]))
            for snapshot in after
        )
        if signature == previous_signature:
            stable_count += 1
        else:
            stable_count = 1
        previous_signature = signature

        if not any(snapshot["retryable"] for snapshot in after):
            write_status(
                status_path,
                {
                    "state": "complete",
                    "pass": pass_number,
                    "snapshots": after,
                },
            )
            return 0
        if stable_count >= args.stable_passes:
            write_status(
                status_path,
                {
                    "state": "complete_with_retryables",
                    "pass": pass_number,
                    "stable_passes": stable_count,
                    "snapshots": after,
                },
            )
            return 0

        write_status(
            status_path,
            {
                "state": "running",
                "pass": pass_number,
                "stable_passes": stable_count,
                "snapshots": after,
            },
        )

    final = [
        retryable_snapshot(model, args.results_dir) for model in args.models
    ]
    write_status(
        status_path,
        {
            "state": (
                "complete"
                if not any(snapshot["retryable"] for snapshot in final)
                else "complete_with_retryables"
            ),
            "pass": args.max_passes,
            "stable_passes": stable_count,
            "snapshots": final,
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
