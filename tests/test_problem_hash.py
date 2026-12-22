import json
from dataclasses import replace

from src.problem_hash import (
    PROBLEM_CONTENT_HASH_METADATA_KEY,
    metadata_with_problem_hash,
    problem_content_hash,
    problem_hash_from_metadata,
)
from src.problem_loader import Problem, TestCase as ProblemTestCase


def _problem(**overrides):
    values = {
        "name": "Hash Test",
        "description": "Description",
        "type": "qa",
        "category": "tests",
        "problem_text": "Question",
        "solution": "Answer",
        "test_cases": [
            ProblemTestCase(
                name="case_1",
                input={"value": 1},
                expected_output="one",
                metadata={"strict": True},
                all_expected_outputs=["one", "1"],
            )
        ],
        "metadata": {"scoring": "exact"},
        "weight": 3.0,
        "file_path": "problems/old.md",
    }
    values.update(overrides)
    return Problem(**values)


def test_problem_hash_excludes_weight_and_file_location():
    original = _problem()

    assert problem_content_hash(original) == problem_content_hash(
        replace(original, weight=99.0, file_path="problems/moved.md")
    )


def test_problem_hash_tracks_prompt_evaluation_and_world_content(tmp_path):
    world = tmp_path / "world.yaml"
    world.write_text("value: 1\n", encoding="utf-8")
    original = _problem(world_path=str(world))
    original_hash = problem_content_hash(original)

    assert problem_content_hash(
        replace(original, problem_text="Changed question")
    ) != original_hash
    assert problem_content_hash(
        replace(
            original,
            test_cases=[
                replace(original.test_cases[0], expected_output="different")
            ],
        )
    ) != original_hash
    assert problem_content_hash(
        replace(original, metadata={"scoring": "levenshtein"})
    ) != original_hash

    world.write_text("value: 2\n", encoding="utf-8")
    assert problem_content_hash(original) != original_hash


def test_problem_hash_metadata_merge_preserves_evaluator_details():
    metadata = metadata_with_problem_hash('{"attempt": 2}', "abc123")

    assert json.loads(metadata) == {
        "attempt": 2,
        PROBLEM_CONTENT_HASH_METADATA_KEY: "abc123",
    }
    assert problem_hash_from_metadata(metadata) == "abc123"
