#!/usr/bin/env python3
"""Cleanup and manage benchmark results in the database."""

import argparse
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.database import BenchmarkDatabase
from src.results_store import DEFAULT_RESULTS_DIR, export_results, load_results_database


def list_runs(db: BenchmarkDatabase):
    """List all runs with their IDs for reference."""
    runs = db.get_all_runs()
    
    if not runs:
        print("No runs found in database.")
        return
    
    print("\n" + "=" * 100)
    print(f"{'ID':<6} {'Model':<40} {'Date':<20} {'Score':<10} {'Status':<12}")
    print("=" * 100)
    
    for run in runs:
        run_id = run['id']
        model = run['model_name'][:38] if len(run['model_name']) > 38 else run['model_name']
        date = datetime.fromisoformat(run['started_at']).strftime('%Y-%m-%d %H:%M')
        score = f"{run['score']:.1f}%" if run['score'] is not None else "N/A"
        status = "Complete" if run['completed_at'] else "Incomplete"
        
        print(f"{run_id:<6} {model:<40} {date:<20} {score:<10} {status:<12}")
    
    print("=" * 100)
    print(f"Total runs: {len(runs)}")


def delete_run(db: BenchmarkDatabase, run_id: int, force: bool = False):
    """Delete a specific run and its results."""
    conn = db._get_connection()
    cursor = conn.cursor()
    
    # Check if run exists
    cursor.execute("SELECT model_name, started_at FROM runs WHERE id = ?", (run_id,))
    run = cursor.fetchone()
    
    if not run:
        print(f"Run {run_id} not found.")
        return False
    
    if not force:
        print(f"About to delete run {run_id}:")
        print(f"  Model: {run['model_name']}")
        print(f"  Date: {run['started_at']}")
        confirm = input("Are you sure? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return False
    
    # Delete results first (foreign key)
    cursor.execute("DELETE FROM results WHERE run_id = ?", (run_id,))
    results_deleted = cursor.rowcount
    
    # Delete run
    cursor.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    conn.commit()
    
    print(f"Deleted run {run_id} and {results_deleted} results.")
    return True


def delete_model_runs(db: BenchmarkDatabase, model_name: str, force: bool = False):
    """Delete all runs for a specific model."""
    conn = db._get_connection()
    cursor = conn.cursor()
    
    # Find matching runs
    cursor.execute("SELECT id, started_at, score FROM runs WHERE model_name = ?", (model_name,))
    runs = cursor.fetchall()
    
    if not runs:
        print(f"No runs found for model: {model_name}")
        return False
    
    if not force:
        print(f"About to delete {len(runs)} run(s) for model: {model_name}")
        for run in runs:
            score = f"{run['score']:.1f}%" if run['score'] else "N/A"
            print(f"  Run {run['id']}: {run['started_at']} (score: {score})")
        confirm = input("Are you sure? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return False
    
    total_results = 0
    for run in runs:
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run['id'],))
        total_results += cursor.rowcount
    
    cursor.execute("DELETE FROM runs WHERE model_name = ?", (model_name,))
    conn.commit()
    
    print(f"Deleted {len(runs)} run(s) and {total_results} results for model: {model_name}")
    return True


def delete_incomplete_runs(db: BenchmarkDatabase, force: bool = False):
    """Delete all incomplete runs (no completed_at timestamp)."""
    conn = db._get_connection()
    cursor = conn.cursor()
    
    # Find incomplete runs
    cursor.execute("SELECT id, model_name, started_at FROM runs WHERE completed_at IS NULL")
    runs = cursor.fetchall()
    
    if not runs:
        print("No incomplete runs found.")
        return False
    
    if not force:
        print(f"About to delete {len(runs)} incomplete run(s):")
        for run in runs:
            print(f"  Run {run['id']}: {run['model_name']} ({run['started_at']})")
        confirm = input("Are you sure? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return False
    
    total_results = 0
    for run in runs:
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run['id'],))
        total_results += cursor.rowcount
    
    cursor.execute("DELETE FROM runs WHERE completed_at IS NULL")
    conn.commit()
    
    print(f"Deleted {len(runs)} incomplete run(s) and {total_results} results.")
    return True


def delete_old_runs(db: BenchmarkDatabase, days: int, force: bool = False):
    """Delete runs older than specified number of days."""
    conn = db._get_connection()
    cursor = conn.cursor()
    
    cutoff = datetime.now() - timedelta(days=days)
    cutoff_str = cutoff.isoformat()
    
    # Find old runs
    cursor.execute("SELECT id, model_name, started_at, score FROM runs WHERE started_at < ?", (cutoff_str,))
    runs = cursor.fetchall()
    
    if not runs:
        print(f"No runs older than {days} days found.")
        return False
    
    if not force:
        print(f"About to delete {len(runs)} run(s) older than {days} days (before {cutoff.strftime('%Y-%m-%d')}):")
        for run in runs[:10]:  # Show first 10
            score = f"{run['score']:.1f}%" if run['score'] else "N/A"
            print(f"  Run {run['id']}: {run['model_name']} ({run['started_at'][:10]}, score: {score})")
        if len(runs) > 10:
            print(f"  ... and {len(runs) - 10} more")
        confirm = input("Are you sure? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return False
    
    total_results = 0
    for run in runs:
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run['id'],))
        total_results += cursor.rowcount
    
    cursor.execute("DELETE FROM runs WHERE started_at < ?", (cutoff_str,))
    conn.commit()
    
    print(f"Deleted {len(runs)} run(s) and {total_results} results older than {days} days.")
    return True


def keep_best_per_model(db: BenchmarkDatabase, force: bool = False):
    """Keep only the best scoring run for each model, delete the rest."""
    conn = db._get_connection()
    cursor = conn.cursor()
    
    # Get best run per model
    cursor.execute("""
        SELECT model_name, id, score
        FROM runs
        WHERE score = (
            SELECT MAX(score) FROM runs r2 
            WHERE r2.model_name = runs.model_name AND r2.score IS NOT NULL
        )
        GROUP BY model_name
    """)
    best_runs = {row['model_name']: row['id'] for row in cursor.fetchall()}
    
    # Find runs to delete
    cursor.execute("SELECT id, model_name, started_at, score FROM runs WHERE score IS NOT NULL")
    all_runs = cursor.fetchall()
    
    to_delete = [r for r in all_runs if r['id'] != best_runs.get(r['model_name'])]
    
    if not to_delete:
        print("No duplicate runs to delete (each model has at most one run).")
        return False
    
    if not force:
        print(f"About to delete {len(to_delete)} run(s), keeping only best per model:")
        for run in to_delete[:10]:
            score = f"{run['score']:.1f}%" if run['score'] else "N/A"
            print(f"  Run {run['id']}: {run['model_name'][:30]} (score: {score})")
        if len(to_delete) > 10:
            print(f"  ... and {len(to_delete) - 10} more")
        confirm = input("Are you sure? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return False
    
    total_results = 0
    for run in to_delete:
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run['id'],))
        total_results += cursor.rowcount
        cursor.execute("DELETE FROM runs WHERE id = ?", (run['id'],))
    
    conn.commit()
    
    print(f"Deleted {len(to_delete)} run(s) and {total_results} results. Kept best run per model.")
    return True


def purge_all(db: BenchmarkDatabase, force: bool = False):
    """Delete ALL data from the database."""
    if not force:
        print("WARNING: This will delete ALL benchmark data!")
        confirm = input("Type 'DELETE ALL' to confirm: ")
        if confirm != 'DELETE ALL':
            print("Cancelled.")
            return False
    
    conn = db._get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM runs")
    run_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM results")
    result_count = cursor.fetchone()['count']
    
    cursor.execute("DELETE FROM results")
    cursor.execute("DELETE FROM runs")
    conn.commit()
    
    print(f"Purged {run_count} runs and {result_count} results.")
    return True


def vacuum_db(db: BenchmarkDatabase):
    """Reclaim disk space after deletions."""
    conn = db._get_connection()
    conn.execute("VACUUM")
    print("Database vacuumed. Disk space reclaimed.")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Cleanup benchmark results")
    parser.add_argument(
        '--results-dir',
        type=str,
        default=DEFAULT_RESULTS_DIR,
        help=f'Path to JSON result snapshots (default: {DEFAULT_RESULTS_DIR})'
    )
    parser.add_argument(
        '--force', '-f',
        action='store_true',
        help='Skip confirmation prompts'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # List command
    subparsers.add_parser('list', help='List all runs')
    
    # Delete run command
    delete_parser = subparsers.add_parser('delete', help='Delete a specific run by ID')
    delete_parser.add_argument('run_id', type=int, help='Run ID to delete')
    
    # Delete model command
    model_parser = subparsers.add_parser('delete-model', help='Delete all runs for a model')
    model_parser.add_argument('model_name', type=str, help='Model name to delete')
    
    # Delete incomplete command
    subparsers.add_parser('delete-incomplete', help='Delete all incomplete runs')
    
    # Delete old command
    old_parser = subparsers.add_parser('delete-old', help='Delete runs older than N days')
    old_parser.add_argument('days', type=int, help='Delete runs older than this many days')
    
    # Keep best command
    subparsers.add_parser('keep-best', help='Keep only best scoring run per model')
    
    # Purge command
    subparsers.add_parser('purge', help='Delete ALL data (use with caution!)')
    
    # Vacuum command
    subparsers.add_parser('vacuum', help='Reclaim disk space after deletions')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    db = load_results_database(args.results_dir)
    
    try:
        if args.command == 'list':
            list_runs(db)
        elif args.command == 'delete':
            delete_run(db, args.run_id, args.force)
        elif args.command == 'delete-model':
            delete_model_runs(db, args.model_name, args.force)
        elif args.command == 'delete-incomplete':
            delete_incomplete_runs(db, args.force)
        elif args.command == 'delete-old':
            delete_old_runs(db, args.days, args.force)
        elif args.command == 'keep-best':
            keep_best_per_model(db, args.force)
        elif args.command == 'purge':
            purge_all(db, args.force)
        elif args.command == 'vacuum':
            vacuum_db(db)
        if args.command not in {'list', 'vacuum'}:
            stats = export_results(db, args.results_dir)
            print(
                f"Exported JSON snapshots: {stats['runs']} run(s), "
                f"{stats['results']} result(s)"
            )
    finally:
        db.close()


if __name__ == '__main__':
    main()
