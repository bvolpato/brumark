import json
from pathlib import Path

from src.evaluators.writing_evaluator import VerifierRegistry, WritingEvaluator
import src.evaluators.writing_evaluator as writing_module
from src.problem_loader import Problem, ProblemLoader, TestCase as ProblemTestCase


def test_writing_multi_test_accepts_one_expected_alternative_without_judge(monkeypatch):
    def fail_llm_judge(*args, **kwargs):
        raise AssertionError("LLM judge should not be called for exact alternative")

    monkeypatch.setitem(VerifierRegistry._verifiers, "llm_judge", fail_llm_judge)

    problem = Problem(
        name="Paraphrase",
        description="Paraphrase sentence",
        type="writing",
        category="tests",
        problem_text="Rewrite each sentence.",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="The cat sat on the mat.",
                expected_output="\n".join(
                    [
                        "The feline rested on the rug.",
                        "A cat was sitting on the mat.",
                        "The cat was seated upon the mat.",
                    ]
                ),
            )
        ],
        metadata={"scoring": "judge", "task_type": "text_formatting"},
    )

    passed, error, score, details = WritingEvaluator().evaluate(
        problem,
        "A cat was sitting on the mat.",
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["expected"] == "A cat was sitting on the mat."


def test_writing_multi_test_accepts_numbered_answer_with_separator():
    problem = Problem(
        name="Constrained Sentence",
        description="",
        type="writing",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="Write twelve words",
                expected_output=(
                    "Salt liquid runs around land and fish swim in a big bay."
                ),
            )
        ],
        metadata={
            "verifiers": [
                {
                    "name": "word_count",
                    "weight": 1.0,
                    "options": {"count": 12},
                }
            ]
        },
    )

    passed, error, score, details = WritingEvaluator().evaluate(
        problem,
        "1. Salt liquid runs around land and fish swim in a big bay.\n---",
    )

    assert passed, error
    assert score == 1.0
    assert details[0]["actual"] == (
        "Salt liquid runs around land and fish swim in a big bay."
    )


def test_video_segmentation_uses_only_deterministic_verifiers():
    problem = ProblemLoader().load_problem(Path("problems/writing/video_cuts.md"))

    assert [verifier["name"] for verifier in problem.metadata["verifiers"]] == [
        "segment_count",
        "segment_size_ratio",
        "content_preserved",
    ]
    passed, error, score, details = WritingEvaluator().evaluate(
        problem,
        problem.solution,
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details is None


def test_rewriting_task_uses_general_writing_prompt():
    problem = Problem(
        name="Tone Adjustment",
        description="Rewrite text in a different tone",
        type="writing",
        category="tests",
        problem_text="Rewrite each sentence.",
        metadata={"scoring": "judge", "task_type": "rewriting"},
    )

    prompt = WritingEvaluator().get_system_prompt(problem)

    assert "writing assistant" in prompt
    assert "Only fix formatting issues" not in prompt


def test_default_judge_model_is_codex_gpt_6_luna_low():
    assert writing_module._get_judge_config()["model"] == ("codex/gpt-6-luna:low")
    assert writing_module._get_judge_config()["max_tokens"] >= 2048
    assert WritingEvaluator().judge_model == "codex/gpt-6-luna:low"


def test_judge_call_uses_provider_routed_client(monkeypatch):
    calls = {}

    class FakeClient:
        def __init__(self, **kwargs):
            calls["init"] = kwargs

        def complete(self, **kwargs):
            calls["complete"] = kwargs
            return json_response

    json_response = (
        '{"accuracy": 10, "completeness": 9, "grammar": 10, '
        '"formatting": 10, "reasoning": "ok"}'
    )
    schema = {"name": "judge", "schema": {"type": "object"}}

    monkeypatch.setattr(writing_module, "OpenRouterClient", FakeClient)

    result = writing_module._call_judge_model(
        prompt="Judge this",
        system_prompt="Be fair",
        model="moonshotai/kimi-k2.6",
        response_schema=schema,
    )

    assert result["accuracy"] == 10
    assert calls["init"]["model"] == "moonshotai/kimi-k2.6"
    assert calls["init"]["timeout"] == 120
    assert calls["init"]["max_retries"] == 3
    assert calls["complete"]["response_format"]["json_schema"] == schema


def test_codex_luna_judge_falls_back_to_openrouter(monkeypatch):
    attempted_models = []

    class FakeClient:
        def __init__(self, **kwargs):
            attempted_models.append(kwargs["model"])

        def complete(self, **kwargs):
            if attempted_models[-1] == "codex/gpt-6-luna:low":
                raise RuntimeError("Codex auth unavailable")
            return json.dumps({"accuracy": 10, "reasoning": "Correct"})

    monkeypatch.setattr(writing_module, "OpenRouterClient", FakeClient)
    result = writing_module._call_judge_model(
        prompt="Judge this",
        system_prompt="Be fair",
        model="codex/gpt-6-luna:low",
        response_schema={"name": "judge", "schema": {"type": "object"}},
    )

    assert attempted_models == [
        "codex/gpt-6-luna:low",
        "openrouter/openai/gpt-6-luna:low",
    ]
    assert result["_judge_model"] == "openrouter/openai/gpt-6-luna:low"


def test_llm_judge_verifier_skips_model_for_comma_spacing_variants(monkeypatch):
    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge model should not be called for local match")

    monkeypatch.setattr(writing_module, "_call_judge_model", fail_if_called)
    config = {"threshold": 0.6}

    passed, score, error = writing_module.verify_llm_judge(
        "Philippines,Turkey,Yemen",
        "Philippines, Turkey, Yemen",
        config,
    )

    assert passed is True
    assert score == 1.0
    assert error is None
    assert config["_judge_details"]["skipped"] is True
    assert config["_judge_details"]["reasoning"] == "Local matcher bypassing judge."


def test_llm_judge_verifier_skips_model_for_exact_match(monkeypatch):
    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge model should not be called for exact match")

    monkeypatch.setattr(writing_module, "_call_judge_model", fail_if_called)
    config = {"threshold": 0.6}

    passed, score, error = writing_module.verify_llm_judge(
        "Canonical answer",
        "canonical answer",
        config,
    )

    assert passed is True
    assert score == 1.0
    assert error is None
    assert config["_judge_details"]["skipped"] is True


def test_llm_judge_verifier_skips_model_for_empty_response(monkeypatch):
    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge model should not be called for empty response")

    monkeypatch.setattr(writing_module, "_call_judge_model", fail_if_called)
    config = {"threshold": 0.6}

    passed, score, error = writing_module.verify_llm_judge(
        "   ",
        "Ocean currents guide small boats calmly",
        config,
    )

    assert passed is False
    assert score == 0.0
    assert error == "Empty response"
    assert config["_judge_details"] == {
        "reasoning": "Empty response bypassing judge.",
        "skipped": True,
    }


def test_llm_judge_verifier_requires_accuracy_threshold(monkeypatch):
    def low_accuracy_result(*_args, **_kwargs):
        return {
            "accuracy": 2,
            "completeness": 10,
            "grammar": 10,
            "formatting": 10,
            "reasoning": "Calculation is incorrect.",
        }

    monkeypatch.setattr(writing_module, "_call_judge_model", low_accuracy_result)
    config = {
        "threshold": 0.6,
        "criteria_weights": {
            "accuracy": 1.0,
            "completeness": 1.0,
            "grammar": 0.1,
            "formatting": 0.1,
        },
    }

    passed, score, error = writing_module.verify_llm_judge(
        "87.4",
        "87.5",
        config,
    )

    assert passed is False
    assert score > 0.6
    assert "accuracy 20% < 60% threshold" in error
