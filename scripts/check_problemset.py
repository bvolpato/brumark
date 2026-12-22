#!/usr/bin/env python3
import sys
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.problem_loader import ProblemLoader
from src.results_store import load_results_database


def main():
    db = load_results_database()
    conn = db._get_connection()
    cursor = conn.cursor()

    corpus_names = {problem.name for problem in ProblemLoader().load_all_problems()}
    if not corpus_names:
        print("No problems found in corpus")
        return

    # Get active results joined with generic run info. Invalidated rows include
    # old/deleted problems and superseded attempts, so they should not drive QA.
    try:
        cursor.execute("""
            WITH latest AS (
                SELECT MAX(r.id) AS id
                FROM results r
                JOIN runs run ON r.run_id = run.id
                WHERE r.metadata IS NOT NULL
                  AND r.invalidated_at IS NULL
                GROUP BY run.model_name, r.problem_name
            )
            SELECT r.problem_name, run.model_name, r.metadata, r.passed
            FROM latest
            JOIN results r ON r.id = latest.id
            JOIN runs run ON r.run_id = run.id
        """)
        rows = [row for row in cursor.fetchall() if row["problem_name"] in corpus_names]
    except sqlite3.OperationalError as e:
        print(f"Database error: {e}")
        return

    # Data structures
    # problem_name -> set(model_names)
    problem_models = defaultdict(set)

    # problem_name -> test_case_identifier -> list of failures (model, input, expected, actual)
    test_case_failures = defaultdict(lambda: defaultdict(list))

    # Track known test cases structure: problem_name -> test_case_identifier -> (input, expected)
    test_case_info = defaultdict(dict)

    print(f"Analyzing {len(rows)} results...")

    for row in rows:
        problem_name = row["problem_name"]
        model_name = row["model_name"]
        problem_models[problem_name].add(model_name)

        try:
            metadata = json.loads(row["metadata"])
            details_list = []

            if isinstance(metadata, list):
                details_list = metadata
            elif isinstance(metadata, dict):
                details_list = metadata.get("test_case_details_list", [])

            if not details_list and row["metadata"]:
                # Fallback for some old runs might vary, but currently consistent
                pass

            for tc in details_list or []:
                # Use name or input signature as identifier
                tc_name = tc.get("case_name") or tc.get("name") or "Unknown"
                tc_input = tc.get("input", "")
                tc_expected = tc.get("expected", "")

                # Create a unique key for the test case
                # Using input signature is safer than name alone
                tc_id = f"{tc_name}::{str(tc_input)[:100]}"

                test_case_info[problem_name][tc_id] = {
                    "name": tc_name,
                    "input": tc_input,
                    "expected": tc_expected,
                }

                if not tc.get("passed", False):
                    tc_actual = tc.get("actual", "")
                    test_case_failures[problem_name][tc_id].append(
                        {"model": model_name, "actual": tc_actual}
                    )

        except json.JSONDecodeError:
            continue

    db.close()

    print("\n" + "=" * 80)
    print("UNIVERSALLY FAILED TEST CASES (Failed by ALL models attempted)")
    print("=" * 80)

    found_any = False

    # Sort by problem name
    for problem_name in sorted(problem_models.keys()):
        models = problem_models[problem_name]
        total_models = len(models)
        failures = test_case_failures[problem_name]

        # Check identifying test cases that failed for ALL models
        universal_failures = []
        for tc_id, failed_list in failures.items():
            # Count unique models that failed this test case
            failed_models = set(f["model"] for f in failed_list)

            if len(failed_models) >= total_models:
                universal_failures.append(tc_id)

        if universal_failures:
            found_any = True
            print(f"\nPROBLEM: {problem_name}")
            print(f"Evaluated on {total_models} models: {', '.join(sorted(models))}")

            for tc_id in universal_failures:
                tc_info = test_case_info[problem_name].get(tc_id, {})
                print(f"\n  FAILED TEST CASE: {tc_info.get('name', 'Unknown')}")
                print(f"  Input: {tc_info.get('input')}")
                print(f"  Expected: {tc_info.get('expected')}")
                print("  Failures:")

                # Group by actual output to show patterns
                actuals = defaultdict(list)
                for f in failures[tc_id]:
                    # Truncate long actuals
                    act = str(f["actual"])
                    if len(act) > 100:
                        act = act[:100] + "..."
                    actuals[act].append(f["model"])

                for actual, mods in actuals.items():
                    mod_str = ", ".join(mods[:3])
                    if len(mods) > 3:
                        mod_str += f" and {len(mods)-3} others"
                    print(f"    - Got '{actual}' [Models: {mod_str}]")

    if not found_any:
        print("\nNo universally failed test cases found!")


if __name__ == "__main__":
    main()
