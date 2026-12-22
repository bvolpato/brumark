import sqlite3

from scripts.audit_problem_misses import (
    _find_current_test_case,
    _limit_summaries,
    _top_full_models,
)
from src.problem_loader import Problem, TestCase as ProblemTestCase


def test_find_current_test_case_prefers_case_name_over_duplicate_input():
    problem = Problem(
        name="Repeated Input",
        description="",
        type="qa",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(name="Test 1", input="same", expected_output="first"),
            ProblemTestCase(name="Test 2", input="same", expected_output="second"),
        ],
    )

    test_case = _find_current_test_case(
        problem,
        {"name": "Test 2", "input": "same"},
    )

    assert test_case is problem.test_cases[1]


def test_top_full_models_uses_current_corpus_size_not_largest_stale_run():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE runs (
            model_name TEXT,
            total_problems INTEGER,
            score REAL,
            completed_at TEXT
        )
        """
    )
    conn.executemany(
        "INSERT INTO runs VALUES (?, ?, ?, ?)",
        [
            ("stale/model", 423, 1.0, "2026-01-01"),
            ("current/best", 306, 0.9, "2026-01-01"),
            ("current/second", 306, 0.8, "2026-01-01"),
        ],
    )

    assert _top_full_models(conn, 2, 306) == ["current/best", "current/second"]


def test_limit_summaries_uses_nonpositive_limit_for_all_results():
    summaries = ["first", "second", "third"]

    assert _limit_summaries(summaries, 2) == ["first", "second"]
    assert _limit_summaries(summaries, 0) == summaries
