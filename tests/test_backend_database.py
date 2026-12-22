import json

import pytest

from backend.api.routes import create_app
from backend.database.db import BenchmarkDatabase, answer_passed_from_metadata
from src.benchmark_version import CURRENT_BENCHMARK_VERSION
from src.results_store import export_results


@pytest.mark.parametrize(
    ("model_name", "metadata", "effort"),
    [
        ("openai/gpt-5.6-sol", '{"reasoning_effort":"xhigh"}', None),
        ("openai/gpt-5.6-sol:xhigh", '{"reasoning_effort":"xhigh"}', "xhigh"),
        ("xai/grok-4.7", '{"reasoning_effort":"high"}', "high"),
        ("xai/grok-4.7:high", '{"reasoning_effort":"low"}', "high"),
        ("cerebras/gemma-4-31b", '{"reasoning_effort":"high"}', "high"),
        ("provider/future-checkpoint:max", None, "max"),
        ("provider/future-checkpoint:low", "not json", "low"),
        ("codex/gpt-5.4:high", '{"reasoning_effort":"xhigh"}', "high"),
        ("nvidia/nemotron-3-ultra-550b-a55b", '{"reasoning_effort":"xhigh"}', None),
        ("xai/grok-4.7", '{"reasoning_effort":"invalid"}', None),
        ("provider/future-checkpoint:fast", '{"reasoning_effort":"high"}', None),
    ],
)
def test_model_ranking_displays_recorded_and_named_reasoning(
    model_name, metadata, effort
):
    with BenchmarkDatabase(":memory:") as db:
        run_id = db.create_run(model_name, metadata)
        db.save_result(
            run_id=run_id,
            problem_name="Reasoning display",
            problem_type="qa",
            category="tests",
            prompt="prompt",
            response="answer",
            expected="answer",
            passed=True,
            score=1.0,
        )
        db.recompute_run(run_id)

        assert db.get_model_ranking()[0]["reasoning_effort"] == effort


def test_answer_passed_from_metadata_extracts_per_case_statuses():
    metadata = json.dumps(
        {
            "test_case_details_list": [
                {"passed": True, "actual": "one"},
                {"passed": False, "actual": "two"},
            ]
        }
    )

    assert answer_passed_from_metadata(metadata) == [True, False]


def test_answer_passed_from_metadata_rejects_missing_or_partial_details():
    assert answer_passed_from_metadata(None) is None
    assert answer_passed_from_metadata("not-json") is None
    assert answer_passed_from_metadata('{"test_case_details_list": []}') is None
    assert (
        answer_passed_from_metadata('{"test_case_details_list": [{"actual": "one"}]}')
        is None
    )


def test_model_ranking_clears_error_after_successful_retry():
    with BenchmarkDatabase(":memory:") as db:
        run_id = db.create_run("test/retry-model")
        db.save_result(
            run_id=run_id,
            problem_name="Retry Problem",
            problem_type="qa",
            category="tests",
            prompt="prompt",
            response=None,
            expected="answer",
            passed=False,
            error_message="Timeout after 1 attempt",
        )
        db.recompute_run(run_id)

        assert db.get_model_ranking()[0]["error_rate"] == 100.0

        assert db.invalidate_results(run_id, "Retry Problem", "retry") == 1
        db.save_result(
            run_id=run_id,
            problem_name="Retry Problem",
            problem_type="qa",
            category="tests",
            prompt="prompt",
            response="answer",
            expected="answer",
            passed=True,
            score=1.0,
        )
        db.recompute_run(run_id)

        ranking = db.get_model_ranking()
        assert ranking[0]["error_rate"] == 0.0
        assert ranking[0]["passed_count"] == 1


def test_partial_run_displays_current_scores_before_run_summary_is_recomputed(monkeypatch):
    monkeypatch.setattr("src.benchmark_completion.current_problem_count", lambda _suite: 2)
    with BenchmarkDatabase(":memory:") as db:
        run_id = db.create_run(
            "google/gemini-4-argon:high",
            json.dumps({"benchmark_version": CURRENT_BENCHMARK_VERSION}),
        )
        for problem in ("repaired", "pending"):
            db.save_result(
                run_id=run_id,
                problem_name=problem,
                problem_type="qa",
                category="tests",
                prompt="prompt",
                response=None,
                expected="answer",
                passed=False,
                error_message="Unexpected error: read timed out",
            )
        db.recompute_run(run_id)
        db.invalidate_results(run_id, "repaired", "retry")
        db.save_result(
            run_id=run_id,
            problem_name="repaired",
            problem_type="qa",
            category="tests",
            prompt="prompt",
            response="answer",
            expected="answer",
            passed=True,
            score=1,
            cost=0.25,
        )

        ranking = db.get_model_ranking()[0]
        run = db.get_run_by_key(str(run_id))

        assert ranking["is_complete"] is False
        assert ranking["avg_score"] == 50
        assert ranking["passed_count"] == 1
        assert ranking["total_cost"] == 0.25
        assert run["score"] == 50
        assert run["total_passed"] == 1
        assert run["total_cost"] == 0.25


def test_output_limit_keeps_credit_but_transport_failure_blocks_ranking(monkeypatch):
    monkeypatch.setattr("src.benchmark_completion.current_problem_count", lambda _suite: 3)
    with BenchmarkDatabase(":memory:") as db:
        run_id = db.create_run(
            "anthropic/opus-5:max",
            json.dumps({"benchmark_version": CURRENT_BENCHMARK_VERSION}),
        )
        common = {
            "run_id": run_id,
            "problem_type": "qa",
            "category": "tests",
            "prompt": "prompt",
            "expected": "answer",
        }
        db.save_result(
            problem_name="correct",
            response="answer",
            passed=True,
            score=1,
            **common,
        )
        db.save_result(
            problem_name="capped",
            response="partial answer",
            passed=False,
            score=0.5,
            error_message="Incomplete response: max_output_tokens",
            **common,
        )
        db.save_result(
            problem_name="interrupted",
            response=None,
            passed=False,
            score=0,
            error_message="Unexpected error: read timed out",
            **common,
        )
        db.recompute_run(run_id)

        partial = db.get_model_ranking()[0]
        assert partial["is_complete"] is False
        assert partial["incomplete_problem_count"] == 2
        assert partial["output_limited_problem_count"] == 1
        assert partial["retryable_problem_count"] == 2
        assert partial["avg_score"] == 50

        db.invalidate_results(run_id, "interrupted", "retry")
        db.save_result(
            problem_name="interrupted",
            response="answer",
            passed=True,
            score=1,
            **common,
        )
        db.recompute_run(run_id)

        complete = db.get_model_ranking()[0]
        assert complete["is_complete"] is True
        assert complete["incomplete_problem_count"] == 1
        assert complete["output_limited_problem_count"] == 1
        assert complete["retryable_problem_count"] == 1
        assert complete["passed_count"] == 2
        assert complete["avg_score"] == pytest.approx(100 * 2.5 / 3)


@pytest.mark.parametrize(
    ("error", "response", "rate"),
    [
        (
            "Incomplete response: OpenAI stream ended before a terminal response",
            "",
            100.0,
        ),
        (
            "Incomplete response: OpenAI stream interrupted (ReadError)",
            "partial",
            100.0,
        ),
        (
            "Incomplete response: OpenAI background polling failed (NotFoundError)",
            "partial",
            100.0,
        ),
        ("Incomplete response: OpenAI provider failed: server_error", "", 100.0),
        ("Incomplete response: stream_interrupted: connection lost", "partial", 100.0),
        ("Incomplete response: stream_ended", "partial", 100.0),
        ("Incomplete response: invalid_stream", "partial", 100.0),
        ("Incomplete response: gateway_stream_error: unavailable", "partial", 100.0),
        ("Incomplete response: max_output_tokens", "partial", 0.0),
        (
            "Passed 0/1 test cases. Expected 'Incomplete response: OpenAI stream'",
            "wrong",
            0.0,
        ),
    ],
)
def test_ranking_counts_partial_transport_failures_without_counting_wrong_answers(
    error, response, rate
):
    with BenchmarkDatabase(":memory:") as db:
        run_id = db.create_run("test/transport-model")
        db.save_result(
            run_id=run_id,
            problem_name="Transport",
            problem_type="qa",
            category="tests",
            prompt="prompt",
            response=response,
            expected="answer",
            passed=False,
            error_message=error,
        )
        db.recompute_run(run_id)
        assert db.get_model_ranking()[0]["error_rate"] == rate


def test_run_comparison_includes_problem_prompt():
    with BenchmarkDatabase(":memory:") as db:
        run_id_1 = db.create_run("test/first-model")
        run_id_2 = db.create_run("test/second-model")
        common = {
            "problem_name": "Prompted Problem",
            "problem_type": "qa",
            "category": "tests",
            "expected": "answer",
        }
        db.save_result(
            run_id=run_id_1,
            prompt="",
            response="wrong",
            passed=False,
            **common,
        )
        db.save_result(
            run_id=run_id_2,
            prompt="What is the answer?",
            response="answer",
            passed=True,
            score=1.0,
            **common,
        )

        problem = db.compare_runs(run_id_1, run_id_2)["problems"][0]

        assert problem["prompt"] == "What is the answer?"


def test_shared_comparison_uses_same_completed_questions_and_weighted_scores(tmp_path):
    db_path = str(tmp_path / "shared.sqlite")
    with BenchmarkDatabase(db_path) as db:
        left = db.create_run("test/left")
        right = db.create_run("test/right")
        empty = db.create_run("test/empty")

        def save(run_id, name, **overrides):
            row = {
                "problem_type": "qa",
                "category": "tests",
                "prompt": "Question",
                "response": "Answer",
                "expected": "Answer",
                "passed": True,
                "score": 1.0,
                "cost": 0.2,
                "execution_time": 2.0,
                "prompt_tokens": 4,
                "completion_tokens": 8,
                "total_tokens": 12,
                "token_details_available": True,
            }
            db.save_result(run_id, name, **(row | overrides))

        save(left, "Scored answer")
        save(right, "Scored answer")
        save(left, "Partially correct", weight=3)
        db.invalidate_results(left, "Partially correct", "Re-evaluated")
        save(left, "Partially correct", passed=False, score=0.5, weight=3)
        save(right, "Partially correct", weight=3)
        save(left, "Only one run")
        save(left, "Capped")
        save(right, "Capped", error_message="Incomplete response: max_output_tokens")
        save(left, "Interrupted")
        save(
            right,
            "Interrupted",
            metadata=json.dumps({"incomplete_reason": "stream interrupted"}),
        )
        save(left, "Waived interruption")
        save(
            right,
            "Waived interruption",
            error_message="Incomplete response: stream_interrupted: connection reset",
            metadata='{"retry_waived":true}',
        )
        save(left, "Different revision", metadata='{"problem_content_hash":"old"}')
        save(right, "Different revision", metadata='{"problem_content_hash":"new"}')
        save(left, "Different weight", weight=1)
        save(right, "Different weight", weight=2)

    client = create_app(db_path=db_path, hydrate_snapshot=False).test_client()
    summary = client.get(f"/api/comparison/shared?run_ids={left},{right}").get_json()
    assert summary["question_count"] == 2
    assert summary["missed_questions_by_run"] == {str(left): 0, str(right): 4}
    assert [model["avg_score"] for model in summary["models"]] == [62.5, 100]
    assert {
        key: summary["models"][0][key]
        for key in ("passed_count", "total_cost", "total_tokens", "tokens_per_second")
    } == {
        "passed_count": 1,
        "total_cost": 0.4,
        "total_tokens": 24,
        "tokens_per_second": 4,
    }
    comparison = client.get(
        f"/api/compare/{left}/{right}?shared_completed=1"
    ).get_json()
    assert comparison["shared_question_count"] == 2
    assert [problem["problem_name"] for problem in comparison["problems"]] == [
        "Partially correct",
        "Scored answer",
    ]
    assert comparison["run1"]["score"] == 62.5
    assert comparison["run2"]["score"] == 100
    assert comparison["run1"]["missed_question_count"] == 0
    assert comparison["run2"]["missed_question_count"] == 4
    assert comparison["improved"] == 1
    default = client.get(f"/api/compare/{left}/{right}").get_json()
    assert "shared_question_count" not in default
    assert len(default["problems"]) == 8
    assert client.get(f"/api/comparison/shared?run_ids={left},{empty}").get_json() == {
        "models": [],
        "question_count": 0,
        "missed_questions_by_run": {str(left): 0, str(empty): 8},
    }
    empty_pair = client.get(
        f"/api/compare/{left}/{empty}?shared_completed=1"
    ).get_json()
    assert empty_pair["shared_question_count"] == 0
    assert empty_pair["run1"]["score"] is None
    assert empty_pair["run1"]["missed_question_count"] == 0
    assert empty_pair["run2"]["missed_question_count"] == 8
    assert (
        client.get(f"/api/comparison/shared?run_ids={left},{left}").status_code == 400
    )
    assert (
        client.get(
            f"/api/comparison/shared?run_ids={left}&suite=decisions_v1"
        ).status_code
        == 404
    )


def test_shared_decision_comparison_uses_the_decision_score():
    suite = "decisions_v1"
    with BenchmarkDatabase(":memory:") as db:
        run_ids = [db.create_run(f"test/{index}", suite=suite) for index in range(2)]
        for run_id, correct in zip(run_ids, (0, 1)):
            db.save_result(
                run_id,
                "Decision",
                "decision",
                "tests",
                "Question",
                '"Yes"',
                expected='"Yes"',
                passed=bool(correct),
                score=0.8,
                execution_time=2,
                metadata=json.dumps(
                    {
                        "decision_metrics": {
                            "correct": correct,
                            "probability_score": 0.8,
                            "brier": 0.2,
                        }
                    }
                ),
            )
        summary = db.get_shared_comparison(run_ids, suite)
    assert summary["question_count"] == 1
    assert [model["avg_score"] for model in summary["models"]] == [40, 90]
    assert [model["accuracy"] for model in summary["models"]] == [0, 1]
    assert summary["models"][0]["decisions_per_second"] == 0.5


def test_run_comparison_exposes_failure_reason_fields():
    with BenchmarkDatabase(":memory:") as db:
        run_id_1 = db.create_run("test/first-model")
        run_id_2 = db.create_run("test/second-model")
        common = {
            "problem_name": "Capped Problem",
            "problem_type": "qa",
            "category": "tests",
            "prompt": "Q",
            "expected": "answer",
        }
        db.save_result(
            run_id=run_id_1,
            response="",
            passed=False,
            error_message="Incomplete response: max_output_tokens\nPassed 0/4 test cases.",
            execution_time=978.4,
            completion_tokens=128000,
            output_tokens=128000,
            metadata='{"incomplete_reason": "max_output_tokens"}',
            **common,
        )
        db.save_result(
            run_id=run_id_2,
            response="answer",
            passed=True,
            score=1.0,
            **common,
        )

        problem = db.compare_runs(run_id_1, run_id_2)["problems"][0]

        assert problem["run1_incomplete_reason"] == "max_output_tokens"
        assert problem["run1_error_message"].startswith(
            "Incomplete response: max_output_tokens"
        )
        assert problem["run1_output_tokens"] == 128000
        assert problem["run1_execution_time"] == 978.4
        assert problem["run2_incomplete_reason"] is None
        assert problem["run2_error_message"] is None
