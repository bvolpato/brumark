#!/usr/bin/env python3
"""Re-score committed JSON snapshots against the current problem corpus."""

import argparse
import json
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Iterator, Sequence

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.evaluators import (  # noqa: E402
    AnalysisEvaluator,
    BugfixEvaluator,
    CodingEvaluator,
    DatadogQueryEvaluator,
    ExactEvaluator,
    QAEvaluator,
    ToolsEvaluator,
    WritingEvaluator,
)
from src.evaluators.answer_parsing import split_batched_response_lines  # noqa: E402
from src.evaluators.datadog_query_evaluator import (  # noqa: E402
    unwrap_query_artifact,
)
from src.evaluators.writing_evaluator import VerifierRegistry  # noqa: E402
from src.benchmark_policy import (  # noqa: E402
    ALLOWED_JUDGE_MODELS,
    DEFAULT_JUDGE_MODEL,
)
from src.problem_loader import Problem, ProblemLoader  # noqa: E402
from src.problem_hash import (  # noqa: E402
    load_result_metadata,
    metadata_with_problem_hash,
    problem_content_hash,
    problem_hash_from_metadata,
)
from src.results_store import (
    DEFAULT_RESULTS_DIR,
    acquire_results_lock,
    export_results,
    load_results_database,
)  # noqa: E402
from src.runner import BenchmarkRunner  # noqa: E402

LEGACY_RUBRIC_HASH_KEY = "legacy_rubric_source_hash"
LEGACY_QA_RUBRICS = json.loads(
    Path(__file__).with_name("legacy_qa_rubrics.json").read_text(encoding="utf-8")
)


@dataclass
class RegradeStats:
    runs: int = 0
    results: int = 0
    regraded: int = 0
    changed: int = 0
    weight_changed: int = 0
    skipped_judge: int = 0
    skipped_tools: int = 0
    skipped_evaluation: int = 0
    skipped_nonimproving: int = 0
    skipped_nonpassing: int = 0
    skipped_perfect: int = 0
    skipped_missing_response: int = 0
    missing_problem: int = 0


@dataclass
class EvaluationOutcome:
    passed: bool
    error: str | None
    score: float
    details: Any
    metadata: str | None = None


class JudgeCallRequired(RuntimeError):
    """Raised when local-only regrading reaches an LLM judge."""


NULL_CONTENT_EVALUATION_ERRORS = (
    "the JSON object must be str, bytes or bytearray, not NoneType",
    "'NoneType' object has no attribute 'strip'",
)


def _require_judge(*args, **kwargs):
    raise JudgeCallRequired


@contextmanager
def reject_judge_calls(evaluators: dict[str, Any]) -> Iterator[None]:
    original_verifier = VerifierRegistry.get("llm_judge")
    original_methods = []
    for evaluator in evaluators.values():
        for method_name in ("_judge_response", "_judge_response_direct"):
            if hasattr(evaluator, method_name):
                original_methods.append(
                    (evaluator, method_name, getattr(evaluator, method_name))
                )
                setattr(evaluator, method_name, _require_judge)
    VerifierRegistry._verifiers["llm_judge"] = _require_judge

    try:
        yield
    finally:
        for evaluator, method_name, method in original_methods:
            setattr(evaluator, method_name, method)
        if original_verifier is None:
            VerifierRegistry._verifiers.pop("llm_judge", None)
        else:
            VerifierRegistry._verifiers["llm_judge"] = original_verifier


def build_expected(problem: Problem) -> str:
    if problem.test_cases and problem.type in ("qa", "writing"):
        expected_parts = []
        for test_case in problem.test_cases:
            expected = test_case.expected_output
            if isinstance(expected, str):
                expected_parts.append(expected.strip().split("\n")[0].strip())
            else:
                expected_parts.append(str(expected))
        return "\n".join(expected_parts)
    return problem.solution or ""


def build_full_prompt(problem: Problem, evaluator: Any) -> str:
    if problem.type in ("coding", "bugfix"):
        system_prompt = evaluator.get_system_prompt(problem)
        return f"{system_prompt}\n\n---\n\n{problem.problem_text}"
    if problem.type == "writing":
        system_prompt = evaluator.get_system_prompt(problem)
        return f"=== SYSTEM PROMPT ===\n{system_prompt}\n\n=== USER PROMPT ===\n{problem.problem_text}"
    return problem.problem_text


def build_metadata(
    problem: Problem,
    evaluator: Any,
    response: str,
    details: Any,
    previous_metadata: str | None,
) -> str | None:
    if problem.type in ("coding", "bugfix"):
        return json.dumps(
            {
                "test_case_details_list": details,
                "raw_prompt": build_full_prompt(problem, evaluator),
            }
        )
    if problem.type == "writing":
        return json.dumps(
            {
                "test_case_details_list": details,
                "raw_prompt": build_full_prompt(problem, evaluator),
                "raw_response": response,
            }
        )
    if problem.type == "datadog_query":
        return json.dumps({"datadog_query_execution": details})
    if details:
        return json.dumps({"test_case_details_list": details})
    return previous_metadata


def normalize_eval_result(eval_result: tuple) -> tuple[bool, str | None, float, Any]:
    if len(eval_result) == 4:
        passed, error, score, details = eval_result
    elif len(eval_result) == 3:
        passed, error, score = eval_result
        details = None
    else:
        passed, error = eval_result
        score = 1.0 if passed else 0.0
        details = None
    return bool(passed), error, float(score or 0.0), details


def is_null_content_evaluation_error(row: dict) -> bool:
    if row.get("response") is not None:
        return False

    error_message = str(row.get("error_message") or "")
    if any(marker in error_message for marker in NULL_CONTENT_EVALUATION_ERRORS):
        return True
    if error_message.startswith("Passed ") and "got ''" in error_message:
        return True
    if error_message.startswith("Expected one of:") and error_message.endswith("Got: "):
        return True

    metadata = row.get("metadata")
    if not metadata:
        return False

    try:
        values = json.loads(metadata)
    except (json.JSONDecodeError, TypeError):
        return False

    return "raw_response" in values and values["raw_response"] is None


def parse_structured_answers(problem: Problem, response: str) -> dict[int, str] | None:
    if not problem.test_cases:
        return None

    try:
        parsed = json.loads(response.strip())
    except (json.JSONDecodeError, ValueError):
        return None

    if isinstance(parsed, dict):
        answers = parsed.get("answers")
    elif isinstance(parsed, list):
        answers = parsed
    else:
        return None

    if not isinstance(answers, list):
        return None

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    normalized = runner._normalize_batched_answer_list(problem, answers)
    if len(normalized) != len(problem.test_cases):
        return None
    return {index + 1: answer for index, answer in enumerate(normalized)}


def evaluate_stored_response(
    problem: Problem, evaluator: Any, response: str
) -> EvaluationOutcome:
    parsed_responses = parse_structured_answers(problem, response)
    if problem.type in ("qa", "writing") and parsed_responses is not None:
        runner = BenchmarkRunner.__new__(BenchmarkRunner)
        system_prompt = evaluator.get_system_prompt(problem)
        result = runner._evaluate_parsed_batched_responses(
            problem=problem,
            evaluator=evaluator,
            prompt=problem.problem_text,
            system_prompt=system_prompt,
            response=response,
            result={"usage": {}},
            parsed_responses=parsed_responses,
            start_time=time.time(),
            verbose=False,
        )
        return EvaluationOutcome(
            passed=bool(result["passed"]),
            error=result["error_message"],
            score=float(result["score"] or 0.0),
            details=None,
            metadata=result["metadata"],
        )

    passed, error, score, details = normalize_eval_result(
        evaluator.evaluate(problem, response)
    )
    return EvaluationOutcome(
        passed=passed,
        error=error,
        score=score,
        details=details,
    )


def _stored_case_answers(problem: Problem, response: str) -> dict[int, str]:
    parsed_responses = parse_structured_answers(problem, response)
    if parsed_responses is not None:
        return parsed_responses

    lines = split_batched_response_lines(response, len(problem.test_cases))[
        : len(problem.test_cases)
    ]
    return {index + 1: answer for index, answer in enumerate(lines)}


def _case_expected_answers(test_case: Any) -> list[str]:
    if test_case.all_expected_outputs:
        return [
            str(value).strip()
            for value in test_case.all_expected_outputs
            if str(value).strip()
        ]
    expected = test_case.expected_output
    if not isinstance(expected, str):
        return [str(expected)]
    return [line.strip() for line in expected.splitlines() if line.strip()]


def legacy_qa_problem(problem: Problem, row: dict) -> tuple[Problem, str | None]:
    """Accept audited legacy answers without relaxing new benchmark executions."""
    entry = LEGACY_QA_RUBRICS.get(problem.name)
    if problem.type != "qa" or not entry or not row.get("response"):
        return problem, None
    metadata = load_result_metadata(row.get("metadata"))
    source_hash = metadata.get(LEGACY_RUBRIC_HASH_KEY) or problem_hash_from_metadata(
        metadata
    )
    source = next(
        (
            candidate
            for candidate in (entry, *entry.get("additional_sources", ()))
            if candidate["problem_content_hash"] == source_hash
        ),
        None,
    )
    if source is None:
        return problem, None
    cases = problem.test_cases or []
    details = metadata.get("test_case_details_list")
    if not isinstance(details, list) or len(details) != len(cases):
        return problem, None
    if len(entry["expected"]) != len(cases):
        return problem, None
    if any(
        not isinstance(detail, dict)
        or detail.get("input") != str(case.input)
        or _case_expected_answers(case) != [expected]
        for case, detail, expected in zip(
            cases, details, entry["expected"], strict=True
        )
    ):
        return problem, None

    actuals = _stored_case_answers(problem, row["response"])
    legacy_cases = []
    for index, case in enumerate(cases):
        answers = _case_expected_answers(case)
        # Do not send all alternatives through fuzzy matching. Only an exact,
        # audit-proven saved answer may use this historical compatibility path.
        answers.extend(
            alternative
            for alternative in source["alternatives"][index]
            if actuals.get(index + 1, "").strip() == alternative
        )
        legacy_cases.append(
            replace(
                case, expected_output="\n".join(answers), all_expected_outputs=answers
            )
        )
    return replace(problem, test_cases=legacy_cases), source_hash


def _qa_case_matches_locally(
    evaluator: QAEvaluator,
    problem: Problem,
    *,
    test_case: Any,
    case_number: int,
    actual: str,
    expected_answers: Sequence[str],
) -> bool:
    metadata = problem.metadata or {}
    scoring_method = metadata.get("scoring")
    accepted_answers = evaluator._accepted_case_answers(test_case)
    local_expected_answers = [*expected_answers, *accepted_answers]
    actual_for_match = evaluator._strip_matching_answer_number(
        actual,
        case_number,
        scoring_method,
        local_expected_answers,
    )
    if scoring_method == "judge" or (test_case.metadata or {}).get(
        "semantic_equivalence"
    ):
        verdict = evaluator._local_judge_verdict(
            actual_for_match,
            test_case,
            expected_answers,
            bool(metadata.get("optional_period")),
        )
        return verdict is not None and verdict.passed
    constraint_result = evaluator._evaluate_case_constraints(
        actual_for_match,
        test_case.metadata,
        str(test_case.input),
    )
    if constraint_result is not None:
        # Constraint-backed cases are deterministic: a failed constraint must
        # not be rescued by an accepted semantic answer.
        return bool(constraint_result[0])

    for expected in local_expected_answers:
        if scoring_method in {"exact", "json", "yaml", "regex", "linked_list"}:
            if evaluator._matches_scoring_method(
                actual_for_match, expected, scoring_method
            ):
                return True
        elif metadata.get("case_insensitive"):
            if evaluator._matches_case_insensitive(actual_for_match, expected):
                return True
        elif evaluator._matches(actual_for_match, expected):
            return True
    return False


def evaluate_local_judge_improvements(
    problem: Problem,
    evaluator: QAEvaluator,
    response: str,
    previous_metadata: str | None,
) -> EvaluationOutcome | None:
    """Upgrade current local matches while retaining prior judge verdicts."""
    if problem.type != "qa" or not problem.test_cases or not previous_metadata:
        return None
    try:
        metadata = json.loads(previous_metadata)
    except (json.JSONDecodeError, TypeError):
        return None
    previous_details = metadata.get("test_case_details_list")
    if not isinstance(previous_details, list) or len(previous_details) != len(
        problem.test_cases
    ):
        return None

    actuals = _stored_case_answers(problem, response)
    details = [dict(detail) for detail in previous_details]
    # A rubric conversion can change the problem hash without changing the
    # stored verdict. Refresh those rows even when their judge detail was
    # already marked as skipped, so snapshots track the current rubric.
    current_problem_hash = problem_content_hash(problem)
    metadata_needs_refresh = (
        metadata.get("problem_content_hash") != current_problem_hash
    )
    improved = metadata_needs_refresh
    for index, test_case in enumerate(problem.test_cases):
        detail = details[index]
        judge_details = detail.get("judge_details")
        if (
            bool(detail.get("passed"))
            and float(detail.get("score") or 0.0) < 1.0
            and not (isinstance(judge_details, dict) and judge_details.get("skipped"))
        ):
            detail["score"] = 1.0
            detail["judge_details"] = {
                **(judge_details if isinstance(judge_details, dict) else {}),
                "normalized_semantic_pass": True,
            }
            improved = True

        expected_answers = _case_expected_answers(test_case)
        actual = actuals.get(index + 1, "")
        if metadata_needs_refresh:
            detail.update(
                {
                    "expected": str(test_case.expected_output),
                    "all_expected": "\n".join(expected_answers),
                    "actual": actual,
                }
            )
        if not _qa_case_matches_locally(
            evaluator,
            problem,
            test_case=test_case,
            case_number=index + 1,
            actual=actual,
            expected_answers=expected_answers,
        ):
            continue
        if not (
            isinstance(judge_details, dict) and judge_details.get("skipped")
        ):
            improved = True
        if not bool(detail.get("passed")) or float(detail.get("score") or 0.0) < 1.0:
            improved = True
        detail.update(
            {
                "expected": str(test_case.expected_output),
                "all_expected": "\n".join(expected_answers),
                "actual": actual,
                "passed": True,
                "score": 1.0,
                "judge_details": {
                    "reasoning": "Local matcher bypassing judge during regrade.",
                    "skipped": True,
                },
            }
        )

    if not improved:
        return None

    passed_count = sum(bool(detail.get("passed")) for detail in details)
    passed = passed_count == len(details)
    score = sum(float(detail.get("score") or 0.0) for detail in details) / len(details)
    failed = [
        (
            f"{detail.get('case_name') or detail.get('name') or f'Test {index + 1}'}: "
            f"expected '{detail.get('expected', '')}', got '{detail.get('actual', '')}' "
            f"(score: {float(detail.get('score') or 0.0) * 100:.1f}%)"
        )
        for index, detail in enumerate(details)
        if not bool(detail.get("passed"))
    ]
    error = None
    if failed:
        error = f"Passed {passed_count}/{len(details)} test cases.\n" + "\n".join(
            failed
        )
    metadata["test_case_details_list"] = details
    return EvaluationOutcome(
        passed=passed,
        error=error,
        score=score,
        details=details,
        metadata=json.dumps(metadata),
    )


def _stored_judge_verdict(
    problem: Problem, judge_details: dict[str, Any]
) -> tuple[bool, float, str | None] | None:
    judge_response = judge_details.get("response")
    if not isinstance(judge_response, dict):
        return None

    metadata = problem.metadata or {}
    threshold = float(metadata.get("judge_threshold", 0.6))
    accuracy_threshold = metadata.get("judge_accuracy_threshold", threshold)
    accuracy_threshold = (
        None if accuracy_threshold is None else float(accuracy_threshold)
    )
    weights = {
        "accuracy": 1.0,
        "completeness": 1.0,
        "grammar": 0.1,
        "formatting": 0.1,
    }

    total_weighted = 0.0
    total_weight = 0.0
    for criterion, weight in weights.items():
        try:
            raw_score = float(judge_response.get(criterion, 5))
        except (ValueError, TypeError):
            raw_score = 5.0
        total_weighted += (raw_score / 10.0) * weight
        total_weight += weight

    score = total_weighted / total_weight if total_weight else 0.0
    try:
        accuracy_score = float(judge_response.get("accuracy", 5)) / 10.0
    except (ValueError, TypeError):
        accuracy_score = 0.5

    accuracy_passed = accuracy_threshold is None or accuracy_score >= accuracy_threshold
    passed = score >= threshold and accuracy_passed
    error = None
    if not accuracy_passed:
        error = (
            f"stored judge accuracy {accuracy_score * 100:.0f}% < "
            f"{float(accuracy_threshold) * 100:.0f}% threshold"
        )
    elif not passed:
        error = (
            f"stored judge score {score * 100:.0f}% < {threshold * 100:.0f}% threshold"
        )
    return passed, score, error


def evaluate_stored_judge_downgrades(
    problem: Problem,
    evaluator: QAEvaluator,
    response: str,
    previous_metadata: str | None,
) -> EvaluationOutcome | None:
    """Apply current judge pass gates to stored judge details without new calls."""
    if problem.type != "qa" or not problem.test_cases or not previous_metadata:
        return None
    try:
        metadata = json.loads(previous_metadata)
    except (json.JSONDecodeError, TypeError):
        return None
    previous_details = metadata.get("test_case_details_list")
    if not isinstance(previous_details, list) or len(previous_details) != len(
        problem.test_cases
    ):
        return None

    try:
        actuals = _stored_case_answers(problem, response)
    except (json.JSONDecodeError, TypeError, ValueError):
        actuals = {}

    details = [dict(detail) for detail in previous_details]
    changed = False
    for index, test_case in enumerate(problem.test_cases):
        detail = details[index]
        if not bool(detail.get("passed")):
            continue
        judge_details = detail.get("judge_details")
        if not isinstance(judge_details, dict) or judge_details.get("skipped"):
            continue

        expected_answers = _case_expected_answers(test_case)
        actual = actuals.get(index + 1, str(detail.get("actual", "")))
        if _qa_case_matches_locally(
            evaluator,
            problem,
            test_case=test_case,
            case_number=index + 1,
            actual=actual,
            expected_answers=expected_answers,
        ):
            continue

        verdict = _stored_judge_verdict(problem, judge_details)
        if verdict is None:
            continue
        stored_passed, _stored_score, stored_error = verdict
        if stored_passed:
            continue

        changed = True
        updated_judge_details = dict(judge_details)
        updated_judge_details["stored_judge_regrade"] = {
            "reasoning": stored_error,
            "skipped_new_judge_call": True,
        }
        detail.update(
            {
                "expected": str(test_case.expected_output),
                "all_expected": "\n".join(expected_answers),
                "actual": actual,
                "passed": False,
                "score": 0.0,
                "judge_details": updated_judge_details,
            }
        )

    if not changed:
        return None

    passed_count = sum(bool(detail.get("passed")) for detail in details)
    passed = passed_count == len(details)
    score = sum(float(detail.get("score") or 0.0) for detail in details) / len(details)
    failed = [
        (
            f"{detail.get('case_name') or detail.get('name') or f'Test {index + 1}'}: "
            f"expected '{detail.get('expected', '')}', got '{detail.get('actual', '')}' "
            f"(score: {float(detail.get('score') or 0.0) * 100:.1f}%)"
        )
        for index, detail in enumerate(details)
        if not bool(detail.get("passed"))
    ]
    error = None
    if failed:
        error = f"Passed {passed_count}/{len(details)} test cases.\n" + "\n".join(
            failed
        )
    metadata["test_case_details_list"] = details
    return EvaluationOutcome(
        passed=passed,
        error=error,
        score=score,
        details=details,
        metadata=json.dumps(metadata),
    )


def needs_judge(problem: Problem) -> bool:
    metadata = problem.metadata or {}
    if problem.type == "qa":
        return bool(
            metadata.get("use_judge")
            or metadata.get("scoring") == "judge"
            or metadata.get("judge_weight")
            or any(
                (c.metadata or {}).get("semantic_equivalence")
                for c in problem.test_cases or []
            )
        )
    if problem.type == "writing":
        verifiers = metadata.get("verifiers")
        if not verifiers:
            return True
        return any(verifier.get("name") == "llm_judge" for verifier in verifiers)
    return False


def load_rows(db) -> list[dict]:
    conn = db._get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.*, runs.model_name
        FROM results r
        JOIN (
            SELECT run_id, problem_name, MAX(id) AS id
            FROM results
            WHERE invalidated_at IS NULL
            GROUP BY run_id, problem_name
        ) latest ON latest.id = r.id
        JOIN runs ON runs.id = r.run_id
        ORDER BY runs.model_name, r.problem_name
    """)
    return [dict(row) for row in cursor.fetchall()]


def update_run_judge_model(cursor, run_id: int, judge_model: str) -> None:
    row = cursor.execute("SELECT metadata FROM runs WHERE id = ?", (run_id,)).fetchone()
    try:
        metadata = json.loads(row["metadata"] or "{}") if row else {}
    except (json.JSONDecodeError, TypeError):
        metadata = {}

    previous_judge = metadata.get("judge_model")
    if previous_judge == judge_model:
        return
    if previous_judge and "original_judge_model" not in metadata:
        metadata["original_judge_model"] = previous_judge
    metadata["judge_model"] = judge_model
    cursor.execute(
        "UPDATE runs SET metadata = ? WHERE id = ?",
        (json.dumps(metadata, sort_keys=True), run_id),
    )


def update_result(cursor, row: dict, problem: Problem, values: dict) -> bool:
    changed = any(row.get(key) != value for key, value in values.items())
    if not changed:
        return False

    cursor.execute(
        """
        UPDATE results
        SET problem_type = ?,
            category = ?,
            prompt = ?,
            response = ?,
            expected = ?,
            passed = ?,
            score = ?,
            weight = ?,
            error_message = ?,
            metadata = ?
        WHERE id = ?
        """,
        (
            values["problem_type"],
            values["category"],
            values["prompt"],
            values["response"],
            values["expected"],
            values["passed"],
            values["score"],
            values["weight"],
            values["error_message"],
            values["metadata"],
            row["id"],
        ),
    )
    return True


def unchanged_values(row: dict) -> dict:
    return {
        "problem_type": row["problem_type"],
        "category": row["category"],
        "prompt": row["prompt"],
        "response": row["response"],
        "expected": row["expected"],
        "passed": bool(row["passed"]),
        "score": float(row["score"] or 0.0),
        "weight": float(row["weight"] or 0.0),
        "error_message": row["error_message"],
        "metadata": row["metadata"],
    }


def preserved_values(row: dict, problem: Problem) -> dict:
    return {
        "problem_type": problem.type,
        "category": problem.category,
        "prompt": row["prompt"],
        "response": row["response"],
        "expected": build_expected(problem),
        "passed": bool(row["passed"]),
        "score": float(row["score"] or 0.0),
        "weight": problem.weight,
        "error_message": row["error_message"],
        "metadata": row["metadata"],
    }


def preserve_regrade_metadata(
    metadata: str | None, previous_metadata: str | None
) -> str | None:
    if metadata is None:
        return previous_metadata
    if previous_metadata is None:
        return metadata

    values = load_result_metadata(metadata)
    previous_values = load_result_metadata(previous_metadata)
    merged = {**values, **previous_values}
    for key in ("test_case_details_list", "datadog_query_execution"):
        if key in values:
            merged[key] = values[key]
    return json.dumps(merged)


def preserve_incomplete_outcome(outcome: EvaluationOutcome, row: dict) -> EvaluationOutcome:
    reason = load_result_metadata(row["metadata"]).get("incomplete_reason")
    prior_error = str(row.get("error_message") or "")
    previous_incomplete = next(
        (
            line
            for line in prior_error.splitlines()
            if line.lower().startswith("incomplete response:")
        ),
        None,
    )
    if reason:
        incomplete_error = f"Incomplete response: {reason}"
    elif previous_incomplete:
        incomplete_error = previous_incomplete
    else:
        return outcome
    error = outcome.error or ""
    if not error.lower().startswith("incomplete response:"):
        error = f"{incomplete_error}\n{error}" if error else incomplete_error
    return replace(outcome, passed=False, error=error)


def evaluated_values(
    row: dict,
    problem: Problem,
    evaluator: Any,
    response: str,
    outcome: EvaluationOutcome,
) -> dict:
    metadata = outcome.metadata or build_metadata(
        problem, evaluator, response, outcome.details, row["metadata"]
    )
    metadata = preserve_regrade_metadata(metadata, row["metadata"])
    values = {
        "problem_type": problem.type,
        "category": problem.category,
        "prompt": row["prompt"],
        "response": response,
        "expected": build_expected(problem),
        "passed": outcome.passed,
        "score": outcome.score,
        "weight": problem.weight,
        "error_message": outcome.error,
        "metadata": metadata,
    }
    values["metadata"] = metadata_with_problem_hash(
        values["metadata"], problem_content_hash(problem)
    )
    return values


def regrade_results(
    *,
    results_dir: str = DEFAULT_RESULTS_DIR,
    problems_dir: str = "problems",
    write: bool = False,
    evaluate: bool = False,
    allow_judge: bool = False,
    local_passes_only: bool = False,
    nonperfect_only: bool = False,
    improvements_only: bool = False,
    local_match_improvements: bool = False,
    wrapped_datadog_only: bool = False,
    model_names: Sequence[str] | None = None,
    problem_names: Sequence[str] | None = None,
    problem_types: Sequence[str] | None = None,
    judge_model: str | None = None,
) -> RegradeStats:
    evaluate = evaluate or local_passes_only or local_match_improvements
    preserve_only_improvements = local_passes_only or local_match_improvements
    results_lock = acquire_results_lock(results_dir) if write else None
    try:
        db = load_results_database(results_dir)
    except BaseException:
        if results_lock is not None:
            results_lock.close()
        raise
    loader = ProblemLoader(problems_dir)
    problems_by_name = {problem.name: problem for problem in loader.load_all_problems()}
    effective_judge_model = judge_model or DEFAULT_JUDGE_MODEL
    evaluators = {
        "qa": QAEvaluator(judge_model=effective_judge_model),
        "coding": CodingEvaluator(),
        "analysis": AnalysisEvaluator(),
        "writing": WritingEvaluator(judge_model=effective_judge_model),
        "bugfix": BugfixEvaluator(),
        "exact": ExactEvaluator(),
        "datadog_query": DatadogQueryEvaluator(),
        "tools": ToolsEvaluator(),
    }
    stats = RegradeStats()

    try:
        conn = db._get_connection()
        cursor = conn.cursor()
        rows = load_rows(db)
        if model_names:
            rows = [row for row in rows if row["model_name"] in model_names]
        if problem_names:
            rows = [row for row in rows if row["problem_name"] in problem_names]
        if problem_types:
            requested_types = set(problem_types)
            rows = [row for row in rows if row["problem_type"] in requested_types]
        if wrapped_datadog_only:
            rows = [
                row
                for row in rows
                if row["problem_type"] == "datadog_query"
                and isinstance(row.get("response"), str)
                and unwrap_query_artifact(row["response"]) != row["response"].strip()
            ]
        if nonperfect_only:
            stats.skipped_perfect = sum(
                bool(row["passed"]) and float(row["score"] or 0.0) >= 1.0
                for row in rows
            )
            rows = [
                row
                for row in rows
                if not bool(row["passed"]) or float(row["score"] or 0.0) < 1.0
            ]
        stats.results = len(rows)
        stats.runs = cursor.execute("SELECT COUNT(*) FROM runs").fetchone()[0]

        touched_runs = set()
        for row in rows:
            problem = problems_by_name.get(row["problem_name"])
            if problem is None:
                stats.missing_problem += 1
                touched_runs.add(row["run_id"])
                if write and not preserve_only_improvements:
                    db.invalidate_results(
                        row["run_id"],
                        row["problem_name"],
                        "Problem removed from benchmark corpus",
                    )
                continue

            canonical_problem = problem
            legacy_source_hash = None
            if evaluate and not local_match_improvements:
                problem, legacy_source_hash = legacy_qa_problem(problem, row)

            if float(row["weight"] or 0.0) != float(problem.weight or 0.0):
                stats.weight_changed += 1

            response = row.get("response")
            if response is None and is_null_content_evaluation_error(row):
                response = ""

            if response is None:
                stats.skipped_missing_response += 1
                values = (
                    unchanged_values(row)
                    if preserve_only_improvements
                    else preserved_values(row, problem)
                )
            elif not evaluate:
                stats.skipped_evaluation += 1
                values = preserved_values(row, problem)
            elif local_match_improvements:
                if not needs_judge(problem) or problem.type != "qa":
                    stats.skipped_evaluation += 1
                    values = unchanged_values(row)
                else:
                    outcome = evaluate_local_judge_improvements(
                        problem,
                        evaluators["qa"],
                        response,
                        row["metadata"],
                    )
                    if outcome is not None:
                        outcome = preserve_incomplete_outcome(outcome, row)
                    improves_row = outcome is not None and (
                        outcome.passed >= bool(row["passed"])
                        and (
                            outcome.passed > bool(row["passed"])
                            or outcome.score > float(row["score"] or 0.0)
                            or outcome.metadata != row["metadata"]
                        )
                    )
                    if not improves_row:
                        stats.skipped_nonimproving += 1
                        values = unchanged_values(row)
                    else:
                        stats.regraded += 1
                        values = evaluated_values(
                            row,
                            problem,
                            evaluators["qa"],
                            response,
                            outcome,
                        )
            elif needs_judge(problem) and not allow_judge and not local_passes_only:
                outcome = evaluate_stored_judge_downgrades(
                    problem,
                    evaluators["qa"],
                    response,
                    row["metadata"],
                )
                if outcome is not None:
                    outcome = preserve_incomplete_outcome(outcome, row)
                if outcome is None:
                    stats.skipped_judge += 1
                    values = preserved_values(row, problem)
                else:
                    stats.regraded += 1
                    values = evaluated_values(
                        row,
                        problem,
                        evaluators["qa"],
                        response,
                        outcome,
                    )
            else:
                evaluator = evaluators.get(problem.type)
                if evaluator is None:
                    values = (
                        unchanged_values(row)
                        if preserve_only_improvements
                        else preserved_values(row, problem)
                    )
                else:
                    try:
                        if local_passes_only:
                            with reject_judge_calls(evaluators):
                                outcome = evaluate_stored_response(
                                    problem, evaluator, response
                                )
                        else:
                            outcome = evaluate_stored_response(
                                problem, evaluator, response
                            )
                        outcome = preserve_incomplete_outcome(outcome, row)
                    except JudgeCallRequired:
                        stats.skipped_judge += 1
                        values = (
                            unchanged_values(row)
                            if preserve_only_improvements
                            else preserved_values(row, problem)
                        )
                    else:
                        stats.regraded += 1
                        if local_passes_only and not outcome.passed:
                            stats.skipped_nonpassing += 1
                            values = unchanged_values(row)
                        elif improvements_only and not (
                            outcome.passed >= bool(row["passed"])
                            and (
                                outcome.passed > bool(row["passed"])
                                or outcome.score > float(row["score"] or 0.0)
                            )
                        ):
                            stats.skipped_nonimproving += 1
                            values = preserved_values(row, problem)
                            values["metadata"] = metadata_with_problem_hash(
                                values["metadata"], problem_content_hash(problem)
                            )
                        else:
                            values = evaluated_values(
                                row, problem, evaluator, response, outcome
                            )

            if legacy_source_hash and (
                not preserve_only_improvements or values != unchanged_values(row)
            ):
                metadata = load_result_metadata(values["metadata"])
                metadata[LEGACY_RUBRIC_HASH_KEY] = legacy_source_hash
                values["metadata"] = metadata_with_problem_hash(
                    metadata, problem_content_hash(canonical_problem)
                )

            if update_result(cursor, row, problem, values):
                stats.changed += 1
                touched_runs.add(row["run_id"])

        full_judge_regrade = (
            evaluate
            and allow_judge
            and not local_passes_only
            and not nonperfect_only
            and not improvements_only
            and not local_match_improvements
            and not wrapped_datadog_only
            and not problem_names
            and (not problem_types or {"qa", "writing"}.issubset(problem_types))
        )
        if full_judge_regrade:
            for run_id in {row["run_id"] for row in rows}:
                update_run_judge_model(cursor, run_id, effective_judge_model)

        for run_id in touched_runs:
            db._recompute_run_with_cursor(cursor, run_id)

        if write:
            conn.commit()
            export_results(db, results_dir)
        else:
            conn.rollback()
    finally:
        db.close()
        if results_lock is not None:
            results_lock.close()

    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--problems-dir", default="problems")
    parser.add_argument("--write", action="store_true", help="Export updated JSON")
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run current evaluators against stored responses. Without this, only metadata, weights, and run totals are refreshed.",
    )
    parser.add_argument(
        "--allow-judge",
        action="store_true",
        help="Allow LLM judge calls for judge-scored QA/writing rows",
    )
    parser.add_argument(
        "--local-passes-only",
        action="store_true",
        help="Regrade saved responses without judge calls and persist only rows that now pass",
    )
    parser.add_argument(
        "--nonperfect-only",
        action="store_true",
        help="Inspect only rows that are failed or have less than full credit",
    )
    parser.add_argument(
        "--improvements-only",
        action="store_true",
        help="Persist evaluator results only when pass state or score improves",
    )
    parser.add_argument(
        "--local-match-improvements",
        action="store_true",
        help="Upgrade judge-scored cases that now match locally while preserving prior judge verdicts for unmatched cases",
    )
    parser.add_argument(
        "--wrapped-datadog-only",
        action="store_true",
        help="Limit regrading to Datadog-query responses wrapped in inline or fenced Markdown code",
    )
    parser.add_argument(
        "--model",
        action="append",
        dest="model_names",
        help="Limit regrading to a model. Repeat to include multiple models.",
    )
    parser.add_argument(
        "--problem",
        action="append",
        dest="problem_names",
        help="Limit regrading to a problem name. Repeat to include multiple problems.",
    )
    parser.add_argument(
        "--type",
        action="append",
        dest="problem_types",
        choices=(
            "analysis",
            "bugfix",
            "coding",
            "datadog_query",
            "exact",
            "qa",
            "tools",
            "writing",
        ),
        help="Limit regrading to a problem type. Repeat to include multiple types.",
    )
    parser.add_argument(
        "--judge-model",
        choices=sorted(ALLOWED_JUDGE_MODELS),
        default=None,
        help=f"Judge model for --allow-judge (default: {DEFAULT_JUDGE_MODEL})",
    )
    args = parser.parse_args()
    judge_modes = sum(
        bool(value)
        for value in (
            args.allow_judge,
            args.local_passes_only,
            args.local_match_improvements,
        )
    )
    if judge_modes > 1:
        parser.error(
            "--allow-judge, --local-passes-only, and --local-match-improvements cannot be combined"
        )

    stats = regrade_results(
        results_dir=args.results_dir,
        problems_dir=args.problems_dir,
        write=args.write,
        evaluate=(
            args.evaluate or args.local_passes_only or args.local_match_improvements
        ),
        allow_judge=args.allow_judge,
        local_passes_only=args.local_passes_only,
        nonperfect_only=args.nonperfect_only,
        improvements_only=args.improvements_only,
        local_match_improvements=args.local_match_improvements,
        wrapped_datadog_only=args.wrapped_datadog_only,
        model_names=args.model_names,
        problem_names=args.problem_names,
        problem_types=args.problem_types,
        judge_model=args.judge_model,
    )
    mode = "Updated" if args.write else "Dry run"
    print(
        f"{mode}: {stats.regraded} regraded, {stats.changed} changed, "
        f"{stats.weight_changed} weight change(s), {stats.missing_problem} missing problem(s)"
    )
    print(
        f"Skipped: {stats.skipped_judge} judge, {stats.skipped_tools} tools, "
        f"{stats.skipped_perfect} perfect, "
        f"{stats.skipped_nonimproving} non-improving, "
        f"{stats.skipped_nonpassing} non-passing local evaluation, "
        f"{stats.skipped_missing_response} missing response, "
        f"{stats.skipped_evaluation} evaluation-not-requested"
    )
    if not args.write:
        print("Pass --write to export updated JSON snapshots.")


if __name__ == "__main__":
    main()
