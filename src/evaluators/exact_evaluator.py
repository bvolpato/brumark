"""Exact text evaluator for strict artifact generation tasks."""

from difflib import unified_diff
from typing import Tuple

from ..problem_loader import Problem


class ExactEvaluator:
    """Compare a trimmed model response against a trimmed reference artifact."""

    def get_system_prompt(self, problem: Problem = None) -> str:
        return "Follow the output instructions exactly. Return only the requested artifact."

    def evaluate(self, problem: Problem, response: str) -> Tuple[bool, str, float]:
        expected = (problem.solution or "").strip()
        actual = response.strip()

        if not expected:
            return False, "No expected answer defined", 0.0

        if actual == expected:
            return True, "", 1.0

        diff = "\n".join(
            unified_diff(
                expected.splitlines(),
                actual.splitlines(),
                fromfile="expected",
                tofile="actual",
                lineterm="",
            )
        )
        return False, f"Response did not match expected text exactly:\n{diff}", 0.0
