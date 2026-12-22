#!/usr/bin/env python3
"""Rank live benchmark problems by model-miss signal."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.problem_loader import ProblemLoader
from src.evaluators.qa_evaluator import QAEvaluator
from src.results_store import DEFAULT_RESULTS_DIR, load_results_database


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Audit active benchmark results for likely problem-quality suspects."
    )
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--problems-dir", default="problems")
    parser.add_argument("--models", type=int, default=5)
    parser.add_argument(
        "--all-models",
        action="store_true",
        help="Inspect every model, including partial runs",
    )
    parser.add_argument(
        "--model",
        action="append",
        dest="model_names",
        help="Inspect this model instead of auto-selecting top full runs; repeat as needed",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=30,
        help="Maximum problems to show; use 0 for all",
    )
    parser.add_argument("--problem", help="Show detailed misses for one problem")
    return parser.parse_args()


def _load_corpus(problems_dir):
    problems = ProblemLoader(problems_dir).load_all_problems()
    return {problem.name: problem for problem in problems}


def _top_full_models(conn, limit, expected_problem_count):
    rows = conn.execute(
        """
        SELECT model_name, total_problems, score
        FROM runs
        WHERE total_problems = ?
          AND completed_at IS NOT NULL
        ORDER BY score DESC, model_name
        LIMIT ?
        """,
        (expected_problem_count, limit),
    ).fetchall()
    return [row["model_name"] for row in rows]


def _all_models(conn):
    rows = conn.execute(
        "SELECT DISTINCT model_name FROM runs ORDER BY model_name"
    ).fetchall()
    return [row["model_name"] for row in rows]


def _limit_summaries(summaries, limit):
    return summaries if limit <= 0 else summaries[:limit]


def _active_rows(conn, model_names, corpus_names):
    placeholders = ",".join("?" for _ in model_names)
    rows = conn.execute(
        f"""
        WITH latest AS (
            SELECT MAX(r.id) AS id
            FROM results r
            JOIN runs run ON run.id = r.run_id
            WHERE r.invalidated_at IS NULL
              AND run.model_name IN ({placeholders})
            GROUP BY run.model_name, r.problem_name
        )
        SELECT run.model_name, r.problem_name, r.problem_type, r.category,
               r.passed, r.score, r.metadata, r.error_message
        FROM latest
        JOIN results r ON r.id = latest.id
        JOIN runs run ON run.id = r.run_id
        """,
        model_names,
    ).fetchall()
    return [row for row in rows if row["problem_name"] in corpus_names]


def _metadata_details(row):
    try:
        metadata = json.loads(row["metadata"] or "{}")
    except json.JSONDecodeError:
        return []
    if isinstance(metadata, dict):
        return metadata.get("test_case_details_list") or []
    if isinstance(metadata, list):
        return metadata
    return []


def _first_expected_line(expected):
    if not isinstance(expected, str):
        return str(expected)
    return expected.strip().split("\n")[0].strip()


def _expected_lines(expected):
    if not isinstance(expected, str):
        return [str(expected)]
    return [line.strip() for line in expected.strip().split("\n") if line.strip()]


def _find_current_test_case(problem, detail):
    if not problem or not problem.test_cases:
        return None

    target_input = detail.get("input")
    target_name = detail.get("name") or detail.get("case_name")
    for index, test_case in enumerate(problem.test_cases):
        if target_name and target_name == f"Test {index + 1}":
            return test_case
        if target_name and target_name == test_case.name:
            return test_case

    for test_case in problem.test_cases:
        if target_input and str(test_case.input) == str(target_input):
            return test_case
    return None


def _current_expected(problem, detail):
    test_case = _find_current_test_case(problem, detail)
    if test_case is None:
        return detail.get("expected")
    lines = _expected_lines(test_case.expected_output)
    if len(lines) <= 5:
        return " | ".join(lines)
    return " | ".join(lines[:5]) + " | ..."


def _qa_actual_now_passes(problem, detail, qa_evaluator):
    actual = str(detail.get("actual", ""))
    if not actual or not problem.test_cases:
        return False

    target_index = None
    for index, test_case in enumerate(problem.test_cases):
        if _find_current_test_case(problem, detail) is test_case:
            target_index = index
            break
    if target_index is None:
        return False

    answers = [
        (
            actual
            if index == target_index
            else _first_expected_line(test_case.expected_output)
        )
        for index, test_case in enumerate(problem.test_cases)
    ]
    passed, _error, _score, details = qa_evaluator.evaluate(problem, "\n".join(answers))
    if passed:
        return True
    if not details or target_index >= len(details):
        return False
    return bool(details[target_index].get("passed"))


def _current_failed_details(row, problem, qa_evaluator):
    failed_details = []
    for detail in _metadata_details(row):
        if detail.get("passed"):
            continue
        if (
            problem
            and problem.type == "qa"
            and _qa_actual_now_passes(problem, detail, qa_evaluator)
        ):
            continue
        failed_details.append(detail)
    return failed_details


def _summarize(rows, problems_by_name, selected_problem=None):
    qa_evaluator = QAEvaluator()
    qa_evaluator._judge_response = lambda *_args, **_kwargs: None
    qa_evaluator._judge_response_direct = lambda *_args, **_kwargs: None

    by_problem = defaultdict(list)
    for row in rows:
        if selected_problem and row["problem_name"] != selected_problem:
            continue
        problem = problems_by_name.get(row["problem_name"])
        failed_details = _current_failed_details(row, problem, qa_evaluator)
        current_passed = bool(row["passed"]) or (
            row["problem_type"] == "qa"
            and bool(_metadata_details(row))
            and not failed_details
        )
        row_info = {
            "row": row,
            "current_passed": current_passed,
            "failed_details": failed_details,
        }
        by_problem[row["problem_name"]].append(row_info)

    summaries = []
    for problem_name, row_infos in by_problem.items():
        model_count = len(row_infos)
        passed_count = sum(1 for info in row_infos if info["current_passed"])
        failed_count = model_count - passed_count
        if failed_count == 0 and not selected_problem:
            continue
        avg_score = (
            sum(float(info["row"]["score"] or 0.0) for info in row_infos) / model_count
        )
        first = row_infos[0]["row"]
        summaries.append(
            {
                "problem_name": problem_name,
                "problem_type": first["problem_type"],
                "category": first["category"],
                "model_count": model_count,
                "passed_count": passed_count,
                "failed_count": failed_count,
                "avg_score": avg_score,
                "rows": row_infos,
            }
        )

    return sorted(
        summaries,
        key=lambda item: (
            item["passed_count"],
            item["avg_score"],
            item["problem_type"],
            item["problem_name"],
        ),
    )


def _case_failure_summary(problem, row_infos):
    cases = defaultdict(
        lambda: {"expected": None, "stale_expected": set(), "models": Counter()}
    )
    for info in row_infos:
        row = info["row"]
        if info["current_passed"]:
            continue
        for detail in info["failed_details"]:
            key = detail.get("name") or detail.get("case_name") or detail.get("input")
            if key is None:
                key = "problem"
            item = cases[str(key)]
            item["expected"] = _current_expected(problem, detail)
            old_expected = detail.get("expected")
            current_case = _find_current_test_case(problem, detail)
            current_lines = (
                set(_expected_lines(current_case.expected_output))
                if current_case is not None
                else {str(item["expected"])}
            )
            if old_expected is not None and str(old_expected) not in current_lines:
                item["stale_expected"].add(str(old_expected))
            actual = str(detail.get("actual", ""))
            if len(actual) > 120:
                actual = actual[:117] + "..."
            item["models"][(row["model_name"], actual)] += 1
    return cases


def main():
    args = _parse_args()
    db = load_results_database(args.results_dir)
    conn = db._get_connection()
    problems_by_name = _load_corpus(args.problems_dir)
    if args.model_names:
        model_names = args.model_names
    elif args.all_models:
        model_names = _all_models(conn)
    else:
        model_names = _top_full_models(conn, args.models, len(problems_by_name))
    rows = _active_rows(conn, model_names, set(problems_by_name))
    summaries = _summarize(rows, problems_by_name, args.problem)

    print(f"Models: {', '.join(model_names)}")
    print(f"Active corpus results inspected: {len(rows)}")
    if args.problem and not summaries:
        print(f"No active results found for problem: {args.problem}")
        db.close()
        return

    displayed_summaries = _limit_summaries(summaries, args.limit)
    for summary in displayed_summaries:
        print(
            f"\n{summary['problem_name']} "
            f"({summary['problem_type']}/{summary['category']}) "
            f"pass={summary['passed_count']}/{summary['model_count']} "
            f"avg={summary['avg_score']:.3f}"
        )
        problem = problems_by_name.get(summary["problem_name"])
        cases = _case_failure_summary(problem, summary["rows"])
        for case_name, case in list(cases.items())[:8]:
            print(f"  {case_name}: expected={case['expected']!r}")
            if case["stale_expected"]:
                stale_values = ", ".join(sorted(case["stale_expected"])[:2])
                print(f"    stale_db_expected={stale_values!r}")
            for (model_name, actual), _count in case["models"].most_common(3):
                print(f"    {model_name}: actual={actual!r}")
    db.close()


if __name__ == "__main__":
    main()
