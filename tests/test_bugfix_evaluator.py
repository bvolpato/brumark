from pathlib import Path

from src.evaluators.bugfix_evaluator import BugfixEvaluator
from src.problem_loader import Problem, ProblemLoader

PROBLEMS_DIR = Path(__file__).resolve().parents[1] / "problems"


def _problem() -> Problem:
    return Problem(
        name="Clamp Bug",
        description="Fix clamp bounds",
        type="bugfix",
        category="bugfix",
        problem_text="Fix the failing tests.",
        metadata={"language": "python"},
        bugfix_test_command="{python} -m pytest -q",
        bugfix_files={
            "pkg/math_utils.py": """def clamp(value, low, high):
    return max(low, min(value, low))
""",
            "tests/test_math_utils.py": """from pkg.math_utils import clamp


def test_clamp_keeps_in_range():
    assert clamp(5, 1, 10) == 5


def test_clamp_caps_high():
    assert clamp(15, 1, 10) == 10
""",
        },
    )


def test_bugfix_evaluator_accepts_rewritten_file():
    response = """```path=pkg/math_utils.py
def clamp(value, low, high):
    return max(low, min(value, high))
```"""

    passed, error, score, details = BugfixEvaluator().evaluate(_problem(), response)

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["changed_files"] == ["pkg/math_utils.py"]


def test_bugfix_evaluator_accepts_single_unlabeled_fence():
    response = """```python
def clamp(value, low, high):
    return max(low, min(value, high))
```"""

    passed, error, score, details = BugfixEvaluator().evaluate(_problem(), response)

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["changed_files"] == ["pkg/math_utils.py"]


def test_bugfix_evaluator_rejects_unsafe_path():
    response = """```path=../escape.py
print("bad")
```"""

    passed, error, score, _ = BugfixEvaluator().evaluate(_problem(), response)

    assert passed is False
    assert "Unsafe file path" in error
    assert score == 0.0


def test_bugfix_evaluator_surfaces_pytest_failure_output():
    response = """```path=pkg/math_utils.py
def clamp(value, low, high):
    return max(low, min(value, low))
```"""

    passed, error, score, details = BugfixEvaluator().evaluate(_problem(), response)

    assert passed is False
    assert score == 0.0
    assert "FAILED tests/test_math_utils.py::test_clamp_keeps_in_range" in (error or "")
    assert details is not None
    assert details[0]["actual"] == "exit code 1"
    assert details[0]["error"] == ""
    assert "FAILED tests/test_math_utils.py::test_clamp_keeps_in_range" in details[0]["stdout"]


def test_loader_parses_bugfix_problem(tmp_path: Path):
    problem_file = tmp_path / "bugfix.md"
    problem_file.write_text(
        """---
name: Loader Bugfix
description: Loader test
type: bugfix
metadata:
  language: python
---

# Problem

Fix it.

# Files

```path=src/app.py
BROKEN = True
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=src/app.py
BROKEN = False
```
""",
        encoding="utf-8",
    )

    problem = ProblemLoader(str(tmp_path)).load_problem(problem_file)

    assert problem.type == "bugfix"
    assert problem.bugfix_files == {"src/app.py": "BROKEN = True\n"}
    assert problem.bugfix_test_command == "{python} -m pytest -q"
    assert "# Files" in problem.problem_text


def test_bugfix_reference_solutions_pass_declared_tests():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = BugfixEvaluator()

    bugfix_paths = sorted(
        path
        for path in PROBLEMS_DIR.rglob("*.md")
        if path.name != ProblemLoader.FOLDER_INSTRUCTIONS_FILE
        and loader.load_problem(path).type == "bugfix"
    )
    assert bugfix_paths

    for path in bugfix_paths:
        problem = loader.load_problem(path)
        passed, error, score, _ = evaluator.evaluate(problem, problem.solution or "")
        assert passed, f"{path}: {error}"
        assert score == 1.0
