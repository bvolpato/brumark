from src.evaluators.exact_evaluator import ExactEvaluator
from src.problem_loader import Problem


def _problem(solution: str) -> Problem:
    return Problem(
        name="Exact artifact",
        description="Generate exact artifact",
        type="exact",
        category="tests",
        problem_text="Return artifact.",
        solution=solution,
    )


def test_exact_evaluator_accepts_only_outer_whitespace_changes():
    passed, error, score = ExactEvaluator().evaluate(
        _problem("SELECT 1"), "\nSELECT 1\n"
    )

    assert passed is True
    assert error == ""
    assert score == 1.0


def test_exact_evaluator_rejects_case_and_internal_whitespace_changes():
    evaluator = ExactEvaluator()

    assert evaluator.evaluate(_problem("SELECT 1"), "select 1")[0] is False
    assert evaluator.evaluate(_problem("SELECT  1"), "SELECT 1")[0] is False
