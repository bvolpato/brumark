import json
from collections import defaultdict

from src.problem_loader import ProblemLoader
from src.evaluators.qa_evaluator import QAEvaluator
from src.results_store import load_results_database


def main():
    db = load_results_database()
    loader = ProblemLoader()
    problems = loader.load_all_problems()
    problems_by_name = {p.name: p for p in problems}

    qa_evaluator = QAEvaluator()
    qa_evaluator._judge_response = lambda *_args, **_kwargs: None
    qa_evaluator._judge_response_direct = lambda *_args, **_kwargs: None

    conn = db._get_connection()
    cursor = conn.cursor()

    # Get all results
    cursor.execute("""
        WITH latest AS (
            SELECT MAX(r.id) AS id
            FROM results r
            JOIN runs run ON r.run_id = run.id
            WHERE r.metadata IS NOT NULL
              AND r.invalidated_at IS NULL
            GROUP BY run.model_name, r.problem_name
        )
        SELECT r.problem_name, run.model_name as model_name, r.metadata, r.passed
        FROM latest
        JOIN results r ON r.id = latest.id
        JOIN runs run ON r.run_id = run.id
    """)
    rows = [row for row in cursor.fetchall() if row["problem_name"] in problems_by_name]

    test_case_failures = defaultdict(lambda: defaultdict(list))
    test_case_info = defaultdict(dict)

    for row in rows:
        problem_name = row["problem_name"]
        model_name = row["model_name"]

        try:
            metadata = json.loads(row["metadata"])
            details_list = (
                metadata.get("test_case_details_list", [])
                if isinstance(metadata, dict)
                else (metadata if isinstance(metadata, list) else [])
            )

            for tc in details_list:
                tc_name = tc.get("case_name") or tc.get("name") or "Unknown"
                tc_input = tc.get("input", "")
                tc_id = f"{tc_name}::{str(tc_input)[:100]}"

                # Only check failed ones
                if not tc.get("passed", False):
                    tc_actual = tc.get("actual", "")
                    test_case_failures[problem_name][tc_id].append(
                        {"model": model_name, "actual": tc_actual}
                    )
                    test_case_info[problem_name][tc_id] = {
                        "name": tc_name,
                        "input": tc_input,
                        "expected": tc.get("expected", ""),
                        "actual": tc_actual,
                    }
        except Exception:
            pass

    db.close()

    still_failing = 0
    for prob_name, failures in test_case_failures.items():
        prob = problems_by_name.get(prob_name)
        if not prob:
            continue

        for tc_id, fails in failures.items():
            # Only consider universally failing cases for ALL models for this tc
            # wait, test_case_failures already contains failures. Let's just evaluate the actual output again
            tc_info = test_case_info[prob_name][tc_id]
            actual = fails[0]["actual"]  # just take the first model's failing actual

            if prob.type == "qa":
                # find the correct test case object
                tc_obj = next(
                    (t for t in prob.test_cases if t.name == tc_info["name"]), None
                )
                if not tc_obj:
                    continue

                # Format a mocked response where only this test case has the actual string
                mock_lines = []
                for t in prob.test_cases:
                    if t.name == tc_obj.name:
                        mock_lines.append(actual)
                    else:
                        mock_lines.append(
                            t.expected_output.split("\\n")[0]
                            if isinstance(t.expected_output, str)
                            else str(t.expected_output)
                        )

                mock_response = "\\n".join(mock_lines)
                passed, error, score, details = qa_evaluator.evaluate(
                    prob, mock_response
                )

                # Check if this specific test case passed now
                for d in details or []:
                    if d["name"] == tc_obj.name:
                        if not d["passed"]:
                            print(f"Still failing {prob_name} / {tc_obj.name}")
                            print(f"Input: {repr(tc_obj.input)}")
                            print(f"Expected: {repr(tc_obj.expected_output)}")
                            print(f"Actual: {repr(actual)}")
                            print(
                                f"Score: {d.get('score')} | Error: {d.get('judge_details')}"
                            )
                            print("-" * 40)
                            still_failing += 1
                        break

    print(f"Total test cases STILL failing: {still_failing}")


if __name__ == "__main__":
    main()
