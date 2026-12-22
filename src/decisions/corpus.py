"""Load and validate the frozen Decisions V1 corpus."""

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

from src.benchmark_suite import SUITES

CORPUS_DIR = Path(__file__).resolve().parents[2] / "problems" / "decisions_v1"
SUITE = "decisions_v1"


@dataclass(frozen=True)
class DecisionCase:
    id: str
    name: str
    category: str
    group: str
    state: dict | str
    question: dict
    expected: str | int | bool
    rationale: str
    source: dict
    expected_probabilities: dict[str, float] | None = None

    @property
    def content_hash(self):
        return hashlib.sha256(
            json.dumps(
                {
                    key: value
                    for key, value in self.__dict__.items()
                    if key != "expected_probabilities" or value is not None
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()

    @property
    def target_probabilities(self):
        if self.expected_probabilities is not None:
            return self.expected_probabilities
        keys = (
            ["false", "true"]
            if self.question["type"] == "predicate"
            else (
                [item["value"] for item in self.question["choices"]]
                if self.question["type"] == "choice"
                else [str(i) for i in range(len(self.question["levels"]))]
            )
        )
        target = (
            str(self.expected).lower()
            if type(self.expected) is bool
            else str(self.expected)
        )
        return {key: float(key == target) for key in keys}

    def request(self):
        return {"state": self.state, "question": self.question}

    def as_problem(self):
        from src.problem_loader import Problem

        return Problem(
            name=self.name,
            description=self.question["instructions"],
            type="decision",
            category=self.category,
            problem_text=json.dumps(self.request(), indent=2),
            solution=json.dumps(self.expected),
            metadata={"decision": self.__dict__},
            file_path=str(CORPUS_DIR / "cases.json"),
        )


def validate_case(case):
    if not all(
        isinstance(getattr(case, key), str) and getattr(case, key).strip()
        for key in ("id", "name", "category", "group", "rationale")
    ):
        raise ValueError(
            "Decision cases require nonempty identities, groups, and rationales"
        )
    question = case.question
    kind = question.get("type")
    if kind not in {"choice", "predicate", "score"} or not question.get("instructions"):
        raise ValueError(f"Invalid decision question: {case.id}")
    if not isinstance(case.state, (dict, str)) or not case.state or not case.source:
        raise ValueError(f"Missing evidence or source: {case.id}")
    if kind == "predicate":
        valid = type(case.expected) is bool
    elif kind == "choice":
        choices = question.get("choices", [])
        values = [choice["value"] for choice in choices]
        valid = (
            len(values) >= 2
            and len(set(values)) == len(values)
            and case.expected in values
        )
    else:
        levels = question.get("levels", [])
        valid = (
            2 <= len(levels) <= 10
            and type(case.expected) is int
            and 0 <= case.expected < len(levels)
        )
    if not valid:
        raise ValueError(f"Invalid ground truth or rubric: {case.id}")
    if case.expected_probabilities is not None:
        target = case.expected_probabilities
        keys = (
            {"false", "true"}
            if kind == "predicate"
            else (
                set(values)
                if kind == "choice"
                else {str(i) for i in range(len(levels))}
            )
        )
        expected = (
            str(case.expected).lower() if kind == "predicate" else str(case.expected)
        )
        if (
            not isinstance(target, dict)
            or set(target) != keys
            or any(
                type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1
                for p in target.values()
            )
            or not math.isclose(sum(target.values()), 1, abs_tol=1e-6)
            or target[expected] != max(target.values())
            or sum(p == max(target.values()) for p in target.values()) != 1
        ):
            raise ValueError(f"Invalid ground-truth distribution: {case.id}")


def load_decision_cases(directory=None):
    path = Path(directory or CORPUS_DIR) / "cases.json"
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != path.with_suffix(".sha256").read_text().strip()
    ):
        raise ValueError("The frozen decision corpus checksum does not match")
    corpus = json.loads(path.read_text())
    if (
        corpus["suite"] != SUITE
        or corpus["revision"] != SUITES[SUITE]["corpus_revision"]
        or len(corpus["problems"]) != corpus["problem_count"]
        or corpus["problem_count"] != SUITES[SUITE]["problem_count"]
    ):
        raise ValueError(
            "Decision corpus identity or count does not match its manifest"
        )
    cases = [DecisionCase(**item) for item in corpus["problems"]]
    for case in cases:
        validate_case(case)
    if len({case.id for case in cases}) != len(cases) or len(
        {case.name for case in cases}
    ) != len(cases):
        raise ValueError("Decision case identities must be unique")
    return cases
