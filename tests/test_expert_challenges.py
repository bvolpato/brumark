import json

import pytest

from scripts.generate_expert_challenges import CHALLENGES, ROOT, render_challenge
from scripts.regrade_results import evaluate_stored_response
from src.evaluators.qa_evaluator import QAEvaluator
from src.problem_loader import ProblemLoader


def test_expert_challenges_match_deterministic_generator():
    for challenge in CHALLENGES:
        path = ROOT / "problems" / challenge.path
        assert path.read_text(encoding="utf-8") == render_challenge(challenge)


def test_expert_challenges_load_with_computed_answers():
    loader = ProblemLoader(str(ROOT / "problems"))
    for challenge in CHALLENGES:
        problem = loader.load_problem(ROOT / "problems" / challenge.path)
        assert problem.name == challenge.name
        assert problem.weight == challenge.weight
        assert [case.expected_output for case in problem.test_cases] == [
            challenge.solve(case) for case in challenge.cases
        ]
        if challenge.alternate_solve is not None:
            assert [case.all_expected_outputs for case in problem.test_cases] == [
                [challenge.solve(case), challenge.alternate_solve(case)]
                for case in challenge.cases
            ]


@pytest.mark.parametrize(
    "variant, case_index, swap",
    [("expert", 1, (0, 2)), ("xl_a", 0, (0, 5)), ("xl_b", 1, (8, 10))],
)
def test_toroidal_score_requires_ordered_rows_and_count(variant, case_index, swap):
    path = ROOT / "problems" / "reasoning" / f"toroidal_cellular_automaton_{variant}.md"
    problem = ProblemLoader().load_problem(path)
    answers = [case.expected_output for case in problem.test_cases]
    board, count = answers[case_index].split("|live=")
    rows = board.split("/")
    a, b = swap
    rows[a], rows[b] = rows[b], rows[a]
    wrong_board = "/".join(rows)
    assert wrong_board != board

    def score(answer):
        batch = answers.copy()
        batch[case_index] = answer
        return evaluate_stored_response(
            problem, QAEvaluator(), json.dumps({"answers": batch})
        ).score

    assert score(answers[case_index]) == 1
    one_wrong = (len(answers) - 1) / len(answers)
    assert score(f"{wrong_board}|live={count}") == one_wrong
    assert score(f"{board}|live={int(count) + 1}") == one_wrong
