#!/usr/bin/env python3
"""View and analyze benchmark results from the database."""

import argparse
import subprocess
import sys
import os
import webbrowser
import time
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.database import BenchmarkDatabase
from src.results_store import (
    default_results_dir,
    hydrate_results,
    hydrate_results_sources,
)


def list_runs(db: BenchmarkDatabase):
    """List all runs."""
    runs = db.get_all_runs()

    if not runs:
        print("No runs found in database.")
        return

    print("\n" + "=" * 100)
    print(
        f"{'ID':<6} {'Model':<40} {'Date':<20} {'Score':<8} {'Passed':<8} {'Total':<8}"
    )
    print("=" * 100)

    for run in runs:
        run_id = run["id"]
        model = run["model_name"][:28]
        date = datetime.fromisoformat(run["started_at"]).strftime("%Y-%m-%d %H:%M")
        score = f"{run['score']:.1f}%" if run["score"] is not None else "N/A"
        passed = run["total_passed"] or 0
        total = run["total_problems"] or 0

        print(f"{run_id:<6} {model:<40} {date:<20} {score:<8} {passed:<8} {total:<8}")

    print("=" * 100)


def show_run_details(db: BenchmarkDatabase, run_id: int):
    """Show detailed results for a specific run."""
    # Get run info
    cursor = db.conn.cursor()
    cursor.execute("SELECT * FROM runs WHERE id = ?", (run_id,))
    run = cursor.fetchone()

    if not run:
        print(f"Run {run_id} not found.")
        return

    print("\n" + "=" * 80)
    print(f"RUN #{run_id} DETAILS")
    print("=" * 80)
    print(f"Model: {run['model_name']}")
    print(f"Started: {run['started_at']}")
    print(f"Completed: {run['completed_at']}")
    print(f"Total Problems: {run['total_problems']}")
    print(
        f"Passed: {run['total_passed']} ({run['total_passed'] / run['total_problems'] * 100:.1f}%)"
    )
    print(
        f"Failed: {run['total_failed']} ({run['total_failed'] / run['total_problems'] * 100:.1f}%)"
    )
    print(f"Overall Score: {run['score']:.2f}%")

    # Get results
    results = db.get_run_results(run_id)

    # Group by type
    by_type = {}
    for result in results:
        ptype = result["problem_type"]
        if ptype not in by_type:
            by_type[ptype] = []
        by_type[ptype].append(result)

    # Print breakdown
    print("\n" + "-" * 80)
    print("BREAKDOWN BY TYPE:")
    print("-" * 80)

    for ptype, results_list in sorted(by_type.items()):
        passed = sum(1 for r in results_list if r["passed"])
        total = len(results_list)
        print(f"\n{ptype.upper()}: {passed}/{total} ({passed / total * 100:.1f}%)")

        # Show failed problems
        failed = [r for r in results_list if not r["passed"]]
        if failed:
            print("  Failed problems:")
            for r in failed:
                score_str = (
                    f" (score: {r['score'] * 100:.1f}%)" if r["score"] > 0 else ""
                )
                print(f"    - {r['problem_name']}{score_str}: {r['error_message']}")


def show_failed_details(db: BenchmarkDatabase, run_id: int):
    """Show detailed information about failed tests."""
    results = db.get_run_results(run_id)
    failed = [r for r in results if not r["passed"]]

    if not failed:
        print(f"\nNo failed tests in run {run_id}!")
        return

    print("\n" + "=" * 80)
    print(f"FAILED TESTS - Run #{run_id}")
    print("=" * 80)

    for r in failed:
        print(f"\n{'=' * 80}")
        print(f"Problem: {r['problem_name']} ({r['problem_type']}/{r['category']})")
        if r["score"] > 0:
            print(f"Partial Score: {r['score'] * 100:.1f}%")
        print(f"Error: {r['error_message']}")
        print(f"\nPrompt:\n{r['prompt'][:200]}...")
        print(f"\nResponse:\n{r['response'][:300] if r['response'] else 'None'}...")
        print(f"\nExpected:\n{r['expected'][:200]}...")


def compare_models(db: BenchmarkDatabase):
    """Compare results across different models."""
    runs = db.get_all_runs()

    if len(runs) < 2:
        print("Need at least 2 runs to compare.")
        return

    # Group by model
    by_model = {}
    for run in runs:
        model = run["model_name"]
        if model not in by_model:
            by_model[model] = []
        by_model[model].append(run)

    print("\n" + "=" * 80)
    print("MODEL COMPARISON")
    print("=" * 80)

    for model, model_runs in sorted(by_model.items()):
        if not model_runs:
            continue

        # Calculate average score
        scores = [r["score"] for r in model_runs if r["score"] is not None]
        avg_score = sum(scores) / len(scores) if scores else 0

        # Latest run
        latest = max(model_runs, key=lambda r: r["started_at"])

        print(f"\n{model}:")
        print(f"  Runs: {len(model_runs)}")
        print(f"  Average Score: {avg_score:.2f}%")
        latest_score = (
            f"{latest['score']:.2f}%" if latest["score"] is not None else "N/A"
        )
        print(f"  Latest Score: {latest_score}")
        print(f"  Latest Run: {latest['started_at']}")


def show_ranking(db: BenchmarkDatabase):
    """Show model ranking sorted by average score with cost analysis."""
    ranking = db.get_model_ranking()

    if not ranking:
        print("No completed runs found in database.")
        return

    print("\n" + "=" * 130)
    print("MODEL RANKING (sorted by average score)")
    print("=" * 130)

    # Header
    print(
        f"{'#':<4} {'Model':<45} {'Passed':<10} {'Score':<12} {'Avg Cost':<12} {'Score/$':<14} {'Latest Run':<20}"
    )
    print("-" * 130)

    for rank, row in enumerate(ranking, 1):
        model = row["model_name"]
        # Truncate model name if too long
        if len(model) > 43:
            model = model[:40] + "..."

        question_count = row["question_count"] or 0
        passed_count = row["passed_count"] or 0
        avg_score = row["avg_score"] if row["avg_score"] is not None else 0.0
        avg_cost = row["avg_cost"] if row["avg_cost"] is not None else 0.0

        # Calculate cost/benefit (score per dollar spent)
        # Higher is better - more score points per dollar
        if avg_cost > 0:
            score_per_dollar = avg_score / avg_cost
            cost_benefit = f"{score_per_dollar:.1f}"
        else:
            cost_benefit = "N/A"

        # Format cost
        if avg_cost > 0:
            cost_str = f"${avg_cost:.6f}"
        else:
            cost_str = "N/A"

        # Format latest run
        latest_run = (
            datetime.fromisoformat(row["latest_run"]).strftime("%Y-%m-%d %H:%M")
            if row["latest_run"]
            else "N/A"
        )

        passed_str = f"{passed_count}/{question_count}"
        print(
            f"{rank:<4} {model:<45} {passed_str:<10} {avg_score:<12.2f} {cost_str:<12} {cost_benefit:<14} {latest_run:<20}"
        )

    print("=" * 130)

    # Show summary
    total_models = len(ranking)
    avg_all_scores = (
        sum(r["avg_score"] or 0 for r in ranking) / total_models
        if total_models > 0
        else 0
    )

    # Find models with cost data
    models_with_cost = [r for r in ranking if r["avg_cost"] and r["avg_cost"] > 0]

    print("\nSummary:")
    print(f"  Total Models: {total_models}")
    print(f"  Average Score (all models): {avg_all_scores:.2f}%")
    if models_with_cost:
        avg_cost_all = sum(r["avg_cost"] for r in models_with_cost) / len(
            models_with_cost
        )
        print(f"  Average Cost (models with data): ${avg_cost_all:.6f}")
        # Best value model (highest score per dollar)
        best_value = max(
            models_with_cost, key=lambda r: (r["avg_score"] or 0) / r["avg_cost"]
        )
        print(
            f"  Best Value: {best_value['model_name']} ({(best_value['avg_score'] or 0) / best_value['avg_cost']:.1f} score/$)"
        )
    else:
        print("  Cost data: Not available (run benchmarks to collect cost data)")


def start_web_interface(
    db_path: str,
    results_dir: str,
    additional_results_dirs: list[str],
    host: str = "127.0.0.1",
    port: int = 5000,
    dev: bool = False,
    hydrate_snapshot: bool = True,
    skip_frontend_build: bool = False,
    open_browser: bool = True,
):
    """Start the web interface with both backend and frontend."""
    project_root = Path(__file__).parent.absolute()
    frontend_dir = project_root / "frontend"

    if dev:
        # Development mode: run both servers
        print("\n🚀 Starting BruMark Web Interface (Development Mode)")
        print("=" * 50)

        # Start backend server
        print("\n📡 Starting backend server...")
        backend_env = os.environ.copy()
        backend_env["PYTHONPATH"] = str(project_root)

        backend_cmd = [
            sys.executable,
            "-c",
            f'''
import sys
sys.path.insert(0, "{project_root}")
from backend.api.routes import run_server
run_server(db_path="{db_path}", results_dir="{results_dir}", additional_results_dirs={additional_results_dirs!r}, hydrate_snapshot={hydrate_snapshot}, host="{host}", port={port}, open_browser=False)
''',
        ]
        backend_proc = subprocess.Popen(
            backend_cmd, cwd=str(project_root), env=backend_env
        )

        # Give backend time to start
        time.sleep(1)

        # Start frontend dev server
        print("🎨 Starting frontend dev server...")
        frontend_proc = subprocess.Popen(["pnpm", "run", "dev"], cwd=str(frontend_dir))

        # Open browser
        if open_browser:
            time.sleep(2)
            webbrowser.open("http://localhost:3000")

        print("\n✅ Development servers running:")
        print("   Frontend: http://localhost:3000")
        print(f"   Backend:  http://localhost:{port}")
        print("\n   Press Ctrl+C to stop\n")

        try:
            backend_proc.wait()
        except KeyboardInterrupt:
            print("\nShutting down...")
            backend_proc.terminate()
            frontend_proc.terminate()
    else:
        # Production mode: serve the frontend from Flask.
        if skip_frontend_build:
            if not (frontend_dir / "dist" / "index.html").is_file():
                raise FileNotFoundError("Prebuilt frontend not found at frontend/dist/index.html")
        else:
            print("\n🔨 Building frontend...")
            build_result = subprocess.run(
                ["pnpm", "run", "build"],
                cwd=str(frontend_dir),
                capture_output=True,
                text=True,
            )
            if build_result.returncode != 0:
                print(f"❌ Frontend build failed: {build_result.stderr}")
                print("\nTry running: cd frontend && pnpm install && pnpm run build")
                return

        # Start the Flask server with static files
        print("\n🚀 Starting BruMark Web Interface")
        print("=" * 50)

        # Import and run
        sys.path.insert(0, str(project_root))
        from backend.api.routes import run_server

        run_server(
            db_path=db_path,
            results_dir=results_dir,
            additional_results_dirs=additional_results_dirs,
            hydrate_snapshot=hydrate_snapshot,
            host=host,
            port=port,
            open_browser=open_browser,
        )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="View benchmark results")
    parser.add_argument(
        "--db",
        type=str,
        default=":memory:",
        help="Runtime SQLite cache; use a file path only inside container (default: :memory:)",
    )
    parser.add_argument(
        "--results-dir",
        type=str,
        default=default_results_dir(),
        help="Path to JSON result snapshots (default: ~/.brumark/results or BRUMARK_RESULTS_DIR)",
    )
    parser.add_argument(
        "--additional-results-dir",
        action="append",
        default=[],
        help="Additional JSON snapshot source. Repeat as needed; later sources win.",
    )
    parser.add_argument(
        "--skip-hydrate",
        action="store_true",
        help="Use already-warmed runtime cache instead of loading JSON snapshots",
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # List command
    subparsers.add_parser("list", help="List all runs")

    # Details command
    details_parser = subparsers.add_parser("details", help="Show run details")
    details_parser.add_argument("run_id", type=int, help="Run ID")

    # Failed command
    failed_parser = subparsers.add_parser("failed", help="Show failed tests")
    failed_parser.add_argument("run_id", type=int, help="Run ID")

    # Compare command
    subparsers.add_parser("compare", help="Compare models")

    # Ranking command
    subparsers.add_parser(
        "ranking", help="Show model ranking sorted by score with cost analysis"
    )

    # Web command
    web_parser = subparsers.add_parser("web", help="Open web interface")
    web_parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host for web server (default: 127.0.0.1)",
    )
    web_parser.add_argument(
        "--port", type=int, default=5000, help="Port for web server (default: 5000)"
    )
    web_parser.add_argument(
        "--dev", action="store_true", help="Run in development mode with hot reload"
    )
    web_parser.add_argument(
        "--skip-frontend-build",
        action="store_true",
        help="Serve an existing frontend/dist build without running pnpm",
    )
    web_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open a browser tab",
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Web command doesn't need database opened here
    if args.command == "web":
        start_web_interface(
            args.db,
            args.results_dir,
            args.additional_results_dir,
            args.host,
            args.port,
            args.dev,
            not args.skip_hydrate,
            args.skip_frontend_build,
            open_browser=not args.no_browser,
        )
        return

    db = BenchmarkDatabase(args.db)

    try:
        if not args.skip_hydrate:
            results_dirs = (args.results_dir, *args.additional_results_dir)
            if len(results_dirs) == 1:
                hydrate_results(db, args.results_dir, allow_missing=True)
            else:
                hydrate_results_sources(db, results_dirs, allow_missing=True)
        if args.command == "list":
            list_runs(db)
        elif args.command == "details":
            show_run_details(db, args.run_id)
        elif args.command == "failed":
            show_failed_details(db, args.run_id)
        elif args.command == "compare":
            compare_models(db)
        elif args.command == "ranking":
            show_ranking(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
