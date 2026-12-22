import multiprocessing
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from src.evaluators.coding_evaluator import (
    CodingEvaluator,
    _cleanup_process,
    _get_process_context,
)
from src.problem_loader import Problem, TestCase as ProblemTestCase


@pytest.mark.parametrize(
    "actual,expected",
    [
        ([[1, 1, 0, 4]], [[4, 0, 1, 1]]),
        ([[3, 4], [1, 2]], [[1, 2], [3, 4]]),
        ([[1, 2], [1, 2], [3, 4]], [[1, 2], [3, 4], [3, 4]]),
        (1.0000001, 1),
        (float(2**53), 2**53 + 1),
        (True, 1),
        ("nodea", "NodeA"),
    ],
)
def test_ordered_coding_rejects_wrong_values_and_positions(actual, expected):
    assert not CodingEvaluator()._compare_outputs(actual, expected, "ordered")


@pytest.mark.parametrize(
    "actual,expected",
    [
        (((4.0, 0, 1, 1),), [[4, 0, 1, 1]]),
        ({"rows": ((2.0, True),)}, {"rows": [[2, True]]}),
    ],
)
def test_ordered_coding_accepts_equivalent_containers_and_integral_floats(actual, expected):
    assert CodingEvaluator()._compare_outputs(actual, expected, "ordered")


def test_default_coding_comparison_preserves_legacy_v1_behavior():
    assert CodingEvaluator()._compare_outputs([[1, 1, 0, 4]], [[4, 0, 1, 1]])


@pytest.mark.parametrize("scoring,expected_score", [(None, 0.5), ("all_tests", 0.0)])
def test_coding_all_tests_scoring_keeps_case_diagnostics(scoring, expected_score):
    problem = Problem(
        name="Double a value", description="", type="coding", category="coding",
        problem_text="Return twice the input.", function_name="double",
        metadata={"coding_scoring": scoring} if scoring else None,
        test_cases=[
            ProblemTestCase(name="one", input=(1,), expected_output=2),
            ProblemTestCase(name="two", input=(2,), expected_output=4),
        ],
    )
    passed, error, score, details = CodingEvaluator().evaluate(problem, "def double(x): return x + 1")
    assert not passed
    assert error.startswith("Passed 1/2 test cases.")
    assert score == expected_score
    assert [case["passed"] for case in details] == [True, False]


def test_coding_all_tests_awards_complete_correct_function():
    problem = Problem(
        name="Double a value", description="", type="coding", category="coding",
        problem_text="Return twice the input.", function_name="double",
        metadata={"coding_scoring": "all_tests"},
        test_cases=[
            ProblemTestCase(name="one", input=(1,), expected_output=2),
            ProblemTestCase(name="two", input=(2,), expected_output=4),
        ],
    )
    passed, error, score, _ = CodingEvaluator().evaluate(problem, "def double(x): return x * 2")
    assert passed and error is None and score == 1.0


@pytest.mark.parametrize("forbidden,expected_score", [(False, 1.0), (True, 0.0)])
def test_coding_can_enforce_unchanged_inputs(forbidden, expected_score):
    problem = Problem(
        name="Sum values", description="", type="coding", category="coding",
        problem_text="Return the sum and leave inputs unchanged.", function_name="sum_values",
        metadata={"forbid_input_mutation": forbidden},
        test_cases=[ProblemTestCase(name="values", input=([1, 2],), expected_output=3)],
    )
    code = "def sum_values(values):\n    result = sum(values)\n    values.append(0)\n    return result"
    passed, error, score, details = CodingEvaluator().evaluate(problem, code)
    assert passed == (not forbidden)
    assert score == expected_score
    if forbidden:
        assert "Input mutation is forbidden" in error
        assert not details[0]["passed"]


def test_coding_unchanged_inputs_accepts_local_working_copy():
    problem = Problem(
        name="Sort a copy", description="", type="coding", category="coding",
        problem_text="Return sorted values and leave inputs unchanged.", function_name="sort_copy",
        compare_mode="ordered", metadata={"forbid_input_mutation": True},
        test_cases=[ProblemTestCase(name="values", input=([2, 1],), expected_output=[1, 2])],
    )
    assert CodingEvaluator().evaluate(problem, "def sort_copy(values):\n    copy = list(values)\n    copy.sort()\n    return copy")[0]


@pytest.mark.parametrize("scoring,expected_peak", [("all_tests", 8), (None, 16)])
def test_coding_bounds_parallel_execution_only_for_all_tests(scoring, expected_peak):
    ready = threading.Barrier(16)
    entered = threading.Event()
    release = threading.Event()
    lock = threading.Lock()
    active = peak = 0

    def callback():
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            if active >= expected_peak:
                entered.set()
        try:
            assert release.wait(timeout=5)
            return 17
        finally:
            with lock:
                active -= 1

    problem = Problem(
        name="Execute callback", description="", type="coding", category="coding",
        problem_text="Return the callback result.", function_name="answer",
        metadata={"coding_scoring": scoring} if scoring else None,
        test_cases=[ProblemTestCase(name="callback", input=(callback,), expected_output=17)],
    )

    def evaluate():
        ready.wait(timeout=5)
        return CodingEvaluator().evaluate(problem, "def answer(callback): return callback()")

    with ThreadPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(evaluate) for _ in range(16)]
        try:
            assert entered.wait(timeout=5)
            time.sleep(0.05)
        finally:
            release.set()
        assert all(future.result(timeout=5)[0] for future in futures)
    assert peak == expected_peak


def _alien_problem(test_cases):
    return Problem(
        name="Alien Dictionary",
        description="",
        type="coding",
        category="coding",
        problem_text="",
        function_name="alien_order",
        test_cases=test_cases,
    )


def test_alien_dictionary_accepts_valid_noncanonical_orders():
    problem = _alien_problem(
        [
            ProblemTestCase(
                name="partial_order_1",
                input=["ac", "ab", "zc", "zb"],
                expected_output="aczb",
            ),
            ProblemTestCase(
                name="partial_order_2", input=["ab", "adc"], expected_output="abcd"
            ),
        ]
    )
    response = """```python
def alien_order(words):
    if words == ["ac", "ab", "zc", "zb"]:
        return "cabz"
    if words == ["ab", "adc"]:
        return "cabd"
    return ""
```"""

    passed, error, score, details = CodingEvaluator(timeout=2).evaluate(
        problem, response
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert [case["passed"] for case in details] == [True, True]


def test_alien_dictionary_rejects_prefix_invalid_order():
    problem = _alien_problem(
        [
            ProblemTestCase(
                name="invalid_prefix", input=["abc", "ab"], expected_output=""
            ),
        ]
    )
    response = """```python
def alien_order(words):
    return "abc"
```"""

    passed, error, score, details = CodingEvaluator(timeout=2).evaluate(
        problem, response
    )

    assert passed is False
    assert "Passed 0/1 test cases" in error
    assert score == 0.0
    assert details[0]["passed"] is False


def test_extract_code_strips_duplicate_language_label_after_prefill():
    problem = Problem(
        name="Add One",
        description="",
        type="coding",
        category="coding",
        problem_text="",
        function_name="add_one",
        test_cases=[
            ProblemTestCase(name="case_1", input=1, expected_output=2),
            ProblemTestCase(name="case_2", input=41, expected_output=42),
        ],
    )
    response = """```python
python
def add_one(x):
    return x + 1
```"""

    passed, error, score, details = CodingEvaluator(timeout=2).evaluate(
        problem, response
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert [case["passed"] for case in details] == [True, True]


def test_diff_accepts_noncanonical_minimal_script():
    problem = Problem(
        name="Diff Algorithm",
        description="",
        type="coding",
        category="coding",
        problem_text="",
        function_name="compute_diff",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input=(["x", "a", "x", "a"], ["a", "x", "a", "x"]),
                expected_output=[
                    ("+", "a"),
                    (" ", "x"),
                    (" ", "a"),
                    (" ", "x"),
                    ("-", "a"),
                ],
            )
        ],
    )
    response = """```python
def compute_diff(old, new):
    return [("-", "x"), (" ", "a"), (" ", "x"), (" ", "a"), ("+", "x")]
```"""

    passed, error, score, details = CodingEvaluator(timeout=2).evaluate(
        problem, response
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["passed"] is True


def test_diff_rejects_nonminimal_script():
    evaluator = CodingEvaluator()

    assert not evaluator._is_valid_minimal_diff(
        (["a"], ["a"]),
        [("-", "a"), ("+", "a")],
    )


def test_text_diff_accepts_noncanonical_minimal_script():
    problem = Problem(
        name="Text Diff",
        description="",
        type="coding",
        category="coding",
        problem_text="",
        function_name="compute_text_diff",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input=("x\na\nx\na", "a\nx\na\nx"),
                expected_output="+a\n x\n a\n x\n-a",
            )
        ],
    )
    response = """```python
def compute_text_diff(text_a, text_b):
    return "-x\\n a\\n x\\n a\\n+x"
```"""

    passed, error, score, details = CodingEvaluator(timeout=2).evaluate(
        problem, response
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["passed"] is True


def test_worker_threads_use_safe_process_context():
    methods = multiprocessing.get_all_start_methods()
    if "spawn" not in methods:
        return

    contexts = []
    worker = threading.Thread(
        target=lambda: contexts.append(_get_process_context().get_start_method())
    )
    worker.start()
    worker.join()

    assert contexts == ["spawn"]


def test_simple_function_evaluates_from_worker_thread():
    problem = Problem(
        name="Add One In Worker",
        description="",
        type="coding",
        category="coding",
        problem_text="",
        function_name="add_one",
        test_cases=[ProblemTestCase(name="case_1", input=1, expected_output=2)],
    )
    response = """```python
def add_one(value):
    return value + 1
```"""
    results = []
    worker = threading.Thread(
        target=lambda: results.append(
            CodingEvaluator(timeout=2).evaluate(problem, response)
        )
    )
    worker.start()
    worker.join()

    assert results[0][0] is True, results[0]


def test_runtime_timeout_still_terminates_generated_code():
    problem = Problem(
        name="Infinite Loop",
        description="",
        type="coding",
        category="coding",
        problem_text="",
        function_name="spin",
        test_cases=[ProblemTestCase(name="case_1", input=1, expected_output=1)],
    )
    response = """```python
def spin(value):
    while True:
        pass
```"""

    passed, error, score, details = CodingEvaluator(timeout=0.1).evaluate(
        problem, response
    )

    assert passed is False
    assert "Execution timed out after 0.1s" in error
    assert score == 0.0
    assert details[0]["passed"] is False


def test_cleanup_process_does_not_mask_scored_result_when_close_races():
    class Process:
        def join(self, timeout=None):
            pass

        def is_alive(self):
            return False

        def close(self):
            raise ValueError("Cannot close a process while it is still running")

    _cleanup_process(Process())
