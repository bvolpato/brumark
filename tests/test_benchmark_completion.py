from src.benchmark_completion import benchmark_completion_status


def test_current_run_requires_all_expected_problems_and_completion_timestamp():
    assert benchmark_completion_status(
        60,
        "2026-06-20T00:00:00",
        is_stale=False,
        expected_problem_count=306,
    ) == {
        "expected_problem_count": 306,
        "is_complete": False,
    }
    assert benchmark_completion_status(
        306,
        None,
        is_stale=False,
        expected_problem_count=306,
    ) == {
        "expected_problem_count": 306,
        "is_complete": False,
    }
    assert benchmark_completion_status(
        306,
        "2026-06-20T00:00:00",
        is_stale=False,
        expected_problem_count=306,
    ) == {
        "expected_problem_count": 306,
        "is_complete": True,
    }


def test_stale_run_is_complete_against_its_historical_corpus():
    assert benchmark_completion_status(
        482,
        "2026-06-19T00:00:00",
        is_stale=True,
        expected_problem_count=306,
    ) == {
        "expected_problem_count": 482,
        "is_complete": True,
    }


def test_output_limited_results_do_not_make_a_covered_run_partial():
    completed = "2026-06-20T00:00:00"
    assert (
        benchmark_completion_status(
            306,
            completed,
            is_stale=False,
            expected_problem_count=306,
            retryable_problem_count=2,
            incomplete_problem_count=2,
            output_limited_problem_count=2,
        )["is_complete"]
        is True
    )
    assert (
        benchmark_completion_status(
            306,
            completed,
            is_stale=False,
            expected_problem_count=306,
            retryable_problem_count=3,
            incomplete_problem_count=3,
            output_limited_problem_count=2,
        )["is_complete"]
        is False
    )
    assert (
        benchmark_completion_status(
            305,
            completed,
            is_stale=False,
            expected_problem_count=306,
            incomplete_problem_count=2,
            output_limited_problem_count=2,
        )["is_complete"]
        is False
    )
    assert (
        benchmark_completion_status(
            306,
            None,
            is_stale=False,
            expected_problem_count=306,
            incomplete_problem_count=2,
            output_limited_problem_count=2,
        )["is_complete"]
        is False
    )
