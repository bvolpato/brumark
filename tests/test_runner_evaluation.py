import time
import sqlite3
import threading
import json
import pytest
from datetime import datetime, timedelta

from src.evaluators.qa_evaluator import QAEvaluator
from src.evaluators.tools_evaluator import ToolsEvaluator
from src.evaluators.writing_evaluator import WritingEvaluator
from src.database import BenchmarkDatabase
from src.llm_client import IncompleteResponseError, ProviderQuotaError
from src.problem_loader import Problem, TestCase as ProblemTestCase
from src.problem_hash import (
    metadata_with_problem_hash,
    problem_content_hash,
    problem_hash_from_metadata,
)
from src.runner import BenchmarkRunner


def _run_batched_eval(problem: Problem, evaluator, parsed_responses):
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    return runner._evaluate_parsed_batched_responses(
        problem=problem,
        evaluator=evaluator,
        prompt="prompt",
        system_prompt="system",
        response="raw response",
        result={"usage": {}},
        parsed_responses=parsed_responses,
        start_time=time.time(),
        verbose=False,
    )


def test_filter_problems_can_select_exact_names():
    problems = [
        Problem(
            name="First",
            description="",
            type="qa",
            category="tests",
            problem_text="First.",
        ),
        Problem(
            name="Second",
            description="",
            type="qa",
            category="tests",
            problem_text="Second.",
        ),
    ]
    runner = BenchmarkRunner.__new__(BenchmarkRunner)

    assert runner._filter_problems(problems, problem_names=["Second"]) == [problems[1]]


def test_incomplete_batched_response_keeps_partial_score_and_stays_retryable():
    problem = Problem(
        name="Partial Batch",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer.",
        test_cases=[
            ProblemTestCase(name="case_1", input="one", expected_output="A"),
            ProblemTestCase(name="case_2", input="two", expected_output="B"),
            ProblemTestCase(name="case_3", input="three", expected_output="C"),
        ],
    )
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    result = runner._evaluate_parsed_batched_responses(
        problem=problem,
        evaluator=QAEvaluator(),
        prompt="prompt",
        system_prompt="system",
        response='{"answers":["A","B"]',
        result={
            "usage": {
                "input_tokens": 10,
                "output_tokens": 128_000,
                "total_tokens": 128_010,
                "token_details_available": True,
            },
            "incomplete_reason": "max_output_tokens",
        },
        parsed_responses={1: "A", 2: "B"},
        start_time=time.time(),
        verbose=False,
    )

    assert result["passed"] is False
    assert result["score"] == pytest.approx(2 / 3)
    assert result["response"] == '{"answers":["A","B"]'
    assert result["total_tokens"] == 128_010
    assert result["error_message"].startswith("Incomplete response: max_output_tokens")
    assert BenchmarkRunner._result_needs_retry(result) is True
    assert not BenchmarkRunner._result_needs_retry(result, keep_output_limited=True)


def test_empty_zero_usage_result_needs_retry():
    result = {
        "response": "",
        "error_message": "Passed 0/1 test cases, got ''",
        "completion_tokens": 0,
        "reasoning_tokens": 0,
        "total_tokens": 0,
        "token_details_available": 0,
    }

    assert BenchmarkRunner._result_needs_retry(result) is True
    assert BenchmarkRunner._result_needs_retry(result, keep_output_limited=True)


def test_refused_batched_response_records_provider_classification():
    problem = Problem(
        name="Refused Batch",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer.",
        test_cases=[ProblemTestCase(name="case_1", input="one", expected_output="C")],
    )
    provider_response = {
        "id": "msg_refusal",
        "stop_reason": "refusal",
        "stop_details": {"type": "refusal", "category": "bio", "explanation": "no"},
    }
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    result = runner._evaluate_parsed_batched_responses(
        problem=problem,
        evaluator=QAEvaluator(),
        prompt="prompt",
        system_prompt="system",
        response="",
        result={
            "usage": {
                "input_tokens": 10,
                "output_tokens": 0,
                "total_tokens": 10,
                "token_details_available": True,
            },
            "provider_response": provider_response,
        },
        parsed_responses={1: ""},
        start_time=time.time(),
        verbose=False,
    )

    assert result["passed"] is False
    assert result["error_message"].startswith(
        "Refusal (category: bio)\nPassed 0/1 test cases."
    )
    assert json.loads(result["metadata"])["provider_response"] == provider_response
    assert BenchmarkRunner._result_needs_retry(result) is False


def test_provider_connection_error_result_needs_retry():
    result = {
        "response": None,
        "error_message": (
            'Unexpected error: Failed after 1 attempts: {"body": '
            '"Connection error.", "code": null, "headers": {}, '
            '"request_id": null, "status": null}'
        ),
        "completion_tokens": 0,
        "reasoning_tokens": 0,
        "total_tokens": 0,
        "token_details_available": 0,
    }

    assert BenchmarkRunner._result_needs_retry(result) is True


def test_empty_reasoning_only_result_needs_retry():
    result = {
        "response": "",
        "error_message": "Passed 0/1 test cases, got ''",
        "completion_tokens": 128,
        "reasoning_tokens": 128,
        "total_tokens": 9000,
        "token_details_available": 1,
        "metadata": json.dumps({"max_tokens": 128}),
    }

    assert BenchmarkRunner._result_needs_retry(result) is True


def test_empty_reasoning_only_below_cap_is_not_retryable():
    result = {
        "response": "",
        "error_message": "Passed 0/1 test cases, got ''",
        "completion_tokens": 56,
        "reasoning_tokens": 56,
        "total_tokens": 300,
        "token_details_available": 1,
        "metadata": json.dumps({"max_tokens": 128}),
    }

    assert BenchmarkRunner._result_needs_retry(result) is False


def test_empty_reasoning_only_at_repair_ceiling_is_not_retryable():
    ceiling = BenchmarkRunner.REASONING_ONLY_REPAIR_TOKEN_CEILING
    result = {
        "response": "",
        "error_message": "Incomplete response: max_output_tokens\nPassed 0/1 test cases, got ''",
        "completion_tokens": ceiling,
        "reasoning_tokens": ceiling - 3,
        "total_tokens": ceiling + 3000,
        "token_details_available": 1,
        "metadata": json.dumps({"max_tokens": ceiling}),
    }

    assert BenchmarkRunner._result_needs_retry(result) is False


def test_empty_billed_final_response_is_not_retryable():
    result = {
        "response": "",
        "error_message": "Passed 0/1 test cases, got ''",
        "completion_tokens": 12,
        "reasoning_tokens": 0,
        "total_tokens": 12,
        "token_details_available": 1,
    }

    assert BenchmarkRunner._result_needs_retry(result) is False


def test_truncated_structured_output_scores_complete_json_answers():
    problem = Problem(
        name="Truncated Structured Batch",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer.",
        test_cases=[
            ProblemTestCase(name="case_1", input="one", expected_output="A"),
            ProblemTestCase(name="case_2", input="two", expected_output="B"),
            ProblemTestCase(name="case_3", input="three", expected_output="C"),
        ],
    )

    class FakeClient:
        def complete(self, **_kwargs):
            raise IncompleteResponseError(
                "max_output_tokens",
                {
                    "input_tokens": 10,
                    "output_tokens": 128_000,
                    "total_tokens": 128_010,
                    "token_details_available": True,
                },
                content='{"answers":["A","B"',
            )

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = FakeClient()
    runner.supports_structured_outputs = True
    runner.temperature = 0
    runner.max_tokens = 128_000

    result = runner._run_problem_with_batched_test_cases(
        problem,
        QAEvaluator(),
        QAEvaluator().get_system_prompt(problem),
        time.time(),
        False,
    )

    assert result["passed"] is False
    assert result["score"] == pytest.approx(2 / 3)
    assert result["total_tokens"] == 128_010
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert [detail["actual"] for detail in details] == ["A", "B", ""]
    assert BenchmarkRunner._result_needs_retry(result) is True


def test_coding_problem_uses_code_prefill_for_openai_compatible_provider():
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "any/provider-model"
    runner.client = type("Client", (), {"provider": "openrouter"})()
    problem = Problem(
        name="Code",
        description="Code",
        type="coding",
        category="tests",
        problem_text="Write code.",
        function_name="solution",
    )

    assert runner._assistant_prefill_for_problem(problem) == "```python\n"


def test_coding_problem_omits_prefill_for_anthropic():
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = type("Client", (), {"provider": "anthropic"})()
    problem = Problem(
        name="Code",
        description="Code",
        type="coding",
        category="tests",
        problem_text="Write code.",
        function_name="solution",
    )

    assert runner._assistant_prefill_for_problem(problem) is None


def test_non_coding_problem_does_not_use_code_prefill():
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = type("Client", (), {"provider": "openrouter"})()
    problem = Problem(
        name="QA",
        description="QA",
        type="qa",
        category="tests",
        problem_text="Answer.",
    )

    assert runner._assistant_prefill_for_problem(problem) is None


def test_batched_key_value_scoring_keeps_field_partial_credit():
    problem = Problem(
        name="Structured Ledger",
        description="Structured state output",
        type="qa",
        category="tests",
        problem_text="Replay ledger.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="operations",
                expected_output=(
                    "A=2020;B=1010;C=730;epoch=82;applied=238;reversed=19"
                ),
            )
        ],
        metadata={"scoring": "key_value"},
    )

    result = _run_batched_eval(
        problem,
        QAEvaluator(),
        {
            1: "A=2020;B=1010;C=730;epoch=82;applied=219;reversed=19",
        },
    )

    assert result["passed"] is False
    assert result["score"] == pytest.approx(5 / 6)
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["score"] == pytest.approx(5 / 6)


def test_datadog_query_system_prompt_receives_problem():
    problem = Problem(
        name="DDSQL",
        description="DDSQL",
        type="datadog_query",
        category="datadog",
        problem_text="Write query.",
        query_kind="ddsql",
        solution="SELECT 1",
    )

    class FakeEvaluator:
        def __init__(self):
            self.prompt_problem = None

        def get_system_prompt(self, prompt_problem):
            self.prompt_problem = prompt_problem
            return "DDSQL contract"

        def evaluate(self, _problem, _response):
            return True, "", 1.0, {}

    class FakeClient:
        def __init__(self):
            self.system_prompt = None

        def complete(self, **kwargs):
            self.system_prompt = kwargs["system_prompt"]
            return {"content": "SELECT 1", "usage": {}}

    evaluator = FakeEvaluator()
    client = FakeClient()
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.evaluators = {"datadog_query": evaluator}
    runner.client = client
    runner.temperature = 0
    runner.max_tokens = 128

    result = runner._run_problem(problem, verbose=False)

    assert result["passed"] is True
    assert evaluator.prompt_problem is problem
    assert client.system_prompt == "DDSQL contract"


def test_problem_runner_propagates_provider_quota():
    problem = Problem(
        name="Quota",
        description="Quota",
        type="qa",
        category="tests",
        problem_text="Answer.",
    )

    class FakeClient:
        def complete(self, **_kwargs):
            raise ProviderQuotaError("quota exhausted")

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.evaluators = {"qa": QAEvaluator()}
    runner.client = FakeClient()
    runner.temperature = 0
    runner.max_tokens = 128

    with pytest.raises(ProviderQuotaError, match="quota exhausted"):
        runner._run_problem(problem, verbose=False)


def test_tools_problem_preserves_programmatic_caller_on_tool_output():
    caller = {"type": "program", "caller_id": "call_program"}

    class FakeClient:
        def __init__(self):
            self.calls = []

        def complete_messages(self, messages, **kwargs):
            self.calls.append(messages)
            if len(self.calls) == 1:
                return {
                    "content": "",
                    "usage": {},
                    "tool_calls": [
                        {
                            "id": "call_value",
                            "type": "function",
                            "function": {
                                "name": "get_value",
                                "arguments": "{}",
                            },
                            "_responses_caller": caller,
                        }
                    ],
                }
            assert messages[-1]["_responses_caller"] == caller
            return {
                "content": "",
                "usage": {},
                "tool_calls": [
                    {
                        "id": "call_submit",
                        "type": "function",
                        "function": {
                            "name": "submit_answer",
                            "arguments": '{"answer":"42"}',
                        },
                        "_responses_caller": caller,
                    }
                ],
            }

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = FakeClient()
    runner.temperature = 0
    runner.max_tokens = 1024
    problem = Problem(
        name="Programmatic Tool Caller",
        description="",
        type="tools",
        category="tests",
        problem_text="Fetch and submit the value.",
        tools_code="""
from src.evaluators.tools_evaluator import tool

@tool()
def get_value():
    return 42
""",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input=None,
                expected_output="42",
            )
        ],
    )

    result = runner._run_tools_problem(
        problem,
        ToolsEvaluator(),
        "Use tools.",
        time.time(),
        verbose=False,
    )

    assert result["passed"] is True
    assert len(runner.client.calls) == 2


def test_tools_problem_accepts_problem_defined_successful_tool_result():
    class FakeClient:
        def complete_messages(self, messages, **kwargs):
            return {
                "content": "",
                "usage": {},
                "tool_calls": [
                    {
                        "id": "call_guess",
                        "type": "function",
                        "function": {
                            "name": "guess_code",
                            "arguments": '{"code":"84520"}',
                        },
                    }
                ],
            }

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = FakeClient()
    runner.temperature = 0
    runner.max_tokens = 1024
    problem = Problem(
        name="Confirmed Tool Result",
        description="",
        type="tools",
        category="tests",
        problem_text="Find the code.",
        metadata={
            "tool_success": {
                "tool": "guess_code",
                "argument": "code",
                "result": "+++++",
            }
        },
        tools_code="""
from src.evaluators.tools_evaluator import tool

@tool()
def guess_code(code: str):
    return "+++++"
""",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input={"target_code": "84520"},
                expected_output="84520",
            )
        ],
    )

    result = runner._run_tools_problem(
        problem,
        ToolsEvaluator(),
        "Use tools.",
        time.time(),
        verbose=False,
    )

    assert result["passed"] is True
    assert result["score"] == 1.0
    assert "guess_code" in result["response"]


def test_tools_evaluator_pairs_parallel_calls_with_results():
    problem = Problem(
        name="Parallel Confirmed Tool Result",
        description="",
        type="tools",
        category="tests",
        problem_text="Find the code.",
        metadata={
            "tool_success": {
                "tool": "guess_code",
                "argument": "code",
                "result": "+++++",
            }
        },
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input={"target_code": "10203"},
                expected_output="10203",
            )
        ],
    )
    transcript = "\n".join(
        [
            '[Call guess_code({"code":"10302"})]',
            '[Call guess_code({"code":"10203"})]',
            "Tool guess_code returned: +++--",
            "Tool guess_code returned: +++++",
            '[Call submit_answer({"answer":"10302"})]',
            "Tool submit_answer returned: Answer submitted successfully.",
        ]
    )

    passed, error, score, details = ToolsEvaluator().evaluate(problem, transcript)

    assert passed is True
    assert error == ""
    assert score == 1.0
    assert details[0]["actual"] == "10203"


def test_coding_subprocess_startup_failure_is_retryable():
    assert BenchmarkRunner._is_retryable_termination(
        "Passed 8/12 test cases. Execution process failed to start"
    )


def test_provider_connection_error_is_retryable():
    assert BenchmarkRunner._is_retryable_termination(
        'Unexpected error: Failed after 1 attempts: {"body": "Connection error.", '
        '"code": null, "headers": {}, "request_id": null, "status": null}'
    )
    assert BenchmarkRunner._is_retryable_termination(
        "Unexpected error: Failed after 1 attempts: Connection refused"
    )


def test_answer_text_containing_cancelled_is_not_retryable():
    assert not BenchmarkRunner._is_retryable_termination(
        "Passed 0/3 test cases. Expected cancelled=2, got cancelled=1"
    )
    assert BenchmarkRunner._is_retryable_termination(
        "Cancelled while waiting for provider response"
    )


@pytest.mark.parametrize(
    "answer",
    [
        "unavailable",
        "API error: unavailable",
        "internal error",
        "execution process failed to start",
        "rate limited",
        "HTTP 503",
        'unavailable with "internal error"',
    ],
)
def test_scored_answer_text_is_not_retryable(answer):
    error = (
        f"Passed 0/2 test cases.\nTest 1: expected 'ready', got {answer!r}\n"
        f"Test 2: expected {answer!r}, got 'ready'"
    )
    result = {
        "response": answer,
        "error_message": error,
        "completion_tokens": 12,
        "reasoning_tokens": 0,
        "total_tokens": 100,
        "token_details_available": 1,
    }

    assert BenchmarkRunner._is_retryable_termination(error) is False
    assert BenchmarkRunner._result_needs_retry(result) is False


def test_evaluator_timeout_does_not_override_outer_problem_timeout():
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.problem_timeout = 600

    evaluator_timeout_only = Problem(
        name="Bugfix",
        description="",
        type="bugfix",
        category="tests",
        problem_text="Fix it.",
        metadata={"timeout": 60},
    )
    explicit_outer_timeout = Problem(
        name="Slow QA",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer it.",
        metadata={"problem_timeout": 120},
    )

    assert runner._effective_problem_timeout(evaluator_timeout_only) == 600
    assert runner._effective_problem_timeout(explicit_outer_timeout) == 120


def test_batched_optional_period_uses_local_matcher_before_levenshtein():
    problem = Problem(
        name="Coordinate Format",
        description="Accept coordinate punctuation variants",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Where is the marker?",
                expected_output="(2, 3)",
            )
        ],
        metadata={"optional_period": True},
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: "(2,3)"})

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_batched_optional_period_uses_template_matcher_before_levenshtein():
    problem = Problem(
        name="System Format",
        description="Accept numeric template variants",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Solve for x.",
                expected_output="{{num:1.928571 | tol:0.001}}\n27/14",
            )
        ],
        metadata={"optional_period": True},
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: "1.92857142857"})

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_batched_optional_period_accepts_alternative_repair_form():
    problem = Problem(
        name="Error Detection",
        description="Accept sufficient computation repair",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Fix the first bad step.",
                expected_output="Step 2, 20/30 = 2/3\nStep 2, 20/30",
            )
        ],
        metadata={"optional_period": True},
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: "Step 2: 20/30"})

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_batched_optional_period_rejects_nearby_wrong_numeric_answer():
    problem = Problem(
        name="Strict composite answer",
        description="Trailing punctuation is optional, values are not",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Report total and room count.",
                expected_output="10; Room A=5",
            )
        ],
        metadata={"optional_period": True},
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: "11; Room A=5"})

    assert result["passed"] is False
    assert result["score"] == 0.0
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["passed"] is False


def test_batched_levenshtein_prefers_later_exact_alternative():
    problem = Problem(
        name="Grammar Alternatives",
        description="Accept exact alternative without fuzzy penalty",
        type="qa",
        category="tests",
        problem_text="Correct the sentence.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="The data shows that the results is correct.",
                expected_output=(
                    "The data show that the results are correct.\n"
                    "The data shows that the results are correct."
                ),
            )
        ],
        metadata={"scoring": "levenshtein"},
    )

    result = _run_batched_eval(
        problem,
        QAEvaluator(),
        {1: "The data shows that the results are correct."},
    )

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_batched_qa_accepts_pipe_separated_expected_output():
    problem = Problem(
        name="Ordinal Minute",
        description="Accept equivalent minute phrasing",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Which minute?",
                expected_output="minute 4",
                all_expected_outputs=["minute 4", "4th minute"],
            )
        ],
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: "4th minute"})

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_batched_qa_ignores_matching_answer_number():
    problem = Problem(
        name="Numbered Answer",
        description="Ignore an answer-list prefix",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="What is the value?",
                expected_output="5",
            )
        ],
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: "1. 5 cents"})

    assert result["passed"] is True
    assert result["score"] == 1.0


@pytest.mark.parametrize(
    ("scoring_method", "expected", "actual", "passed"),
    [
        ("json", '{"items": [], "meta": {}}', '{"meta":{},"items":[]}', True),
        ("json", '{"items": [], "meta": {}}', '{"items":[]}', False),
        ("yaml", "{items: [], meta: {}}", "items: []\nmeta: {}", True),
        ("yaml", "{items: [], meta: {}}", "items: []; meta: {}", False),
        (
            "regex",
            r"^[+-]?\d(?:_?\d)*\.\d(?:_?\d)*$",
            r"\A[+-]?[0-9](?:_?[0-9])*\.[0-9](?:_?[0-9])*\Z",
            True,
        ),
    ],
)
def test_batched_semantic_qa_scoring(scoring_method, expected, actual, passed):
    problem = Problem(
        name="Semantic QA",
        description="Compare semantic outputs.",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(name="case_1", input="Answer.", expected_output=expected)
        ],
        metadata={"scoring": scoring_method},
    )

    result = _run_batched_eval(problem, QAEvaluator(), {1: actual})

    assert result["passed"] is passed
    assert result["score"] == (1.0 if passed else 0.0)


def test_batched_judge_receives_specific_question_and_real_example_newlines():
    captured = {}
    evaluator = QAEvaluator()

    def fake_judge(response, expected, problem, question=None, **kwargs):
        captured.update(
            response=response,
            expected=expected,
            problem=problem,
            question=question,
        )
        return True, 1.0, None, {}

    evaluator._judge_response_direct = fake_judge
    problem = Problem(
        name="Judge Context",
        description="Judge alternatives.",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Name one valid alternative.",
                expected_output="alpha\nbeta",
            )
        ],
        metadata={"scoring": "judge"},
    )

    result = _run_batched_eval(problem, evaluator, {1: "gamma"})

    assert result["passed"] is True
    assert captured["question"] == "Name one valid alternative."
    assert "\n- alpha\n- beta" in captured["expected"]
    assert "\\n" not in captured["expected"]


def test_batched_judge_local_match_does_not_call_judge():
    evaluator = QAEvaluator()

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge should not be called for local match")

    evaluator._judge_response_direct = fail_if_called
    problem = Problem(
        name="Judge Local Match",
        description="Use deterministic matching first.",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Give the ratio.",
                expected_output="4x\n4×\n4:1",
            )
        ],
        metadata={"scoring": "judge"},
    )

    result = _run_batched_eval(problem, evaluator, {1: "4"})

    assert result["passed"] is True
    assert result["score"] == 1.0
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["judge_details"]["skipped"] is True


def test_batched_judge_uses_deterministic_case_constraints():
    evaluator = QAEvaluator()

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge should not be called for constraint match")

    evaluator._judge_response_direct = fail_if_called
    problem = Problem(
        name="Negative Instructions",
        description="Follow negative constraints.",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input='Write exactly 7 words about food without using the letter "e".',
                expected_output="Hot pasta with basil warms my soul",
            )
        ],
        metadata={"scoring": "judge"},
    )

    result = _run_batched_eval(
        problem, evaluator, {1: "Tasty ham and pork fill our dish"}
    )

    assert result["passed"] is True
    assert result["score"] == 1.0
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["judge_details"] == {
        "reasoning": "Deterministic constraint matcher.",
        "skipped": True,
    }


def test_batched_writing_judge_empty_response_does_not_call_judge():
    evaluator = WritingEvaluator()

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge should not be called for empty response")

    evaluator._judge_response_direct = fail_if_called
    problem = Problem(
        name="Empty Judge Response",
        description="Check length-constrained sentence generation.",
        type="writing",
        category="tests",
        problem_text="Write the requested sentence.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input='Write exactly 6 words. Start with "Ocean" and end with "calmly".',
                expected_output="Ocean currents guide small boats calmly",
            )
        ],
        metadata={"scoring": "judge"},
    )

    result = _run_batched_eval(problem, evaluator, {1: ""})

    assert result["passed"] is False
    assert result["score"] == 0.0
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["actual"] == ""
    assert details[0]["judge_details"] == {
        "reasoning": "Empty response bypassing judge.",
        "skipped": True,
    }


@pytest.mark.parametrize("judge_weight", [0.5, 1.0])
def test_batched_use_judge_upgrades_unmatched_semantic_answer(judge_weight):
    captured = {}
    evaluator = QAEvaluator()

    def fake_judge(response, expected, problem, question=None):
        captured.update(response=response, expected=expected, question=question)
        return True, 0.85, None, {"reasoning": "Equivalent diagnosis."}

    evaluator._judge_response = fake_judge
    problem = Problem(
        name="Semantic Judge Fallback",
        description="Judge equivalent diagnoses.",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="What is the primary issue?",
                expected_output="unbounded nested-loop work\nquadratic join work",
            )
        ],
        metadata={"use_judge": True, "judge_weight": judge_weight},
    )

    result = _run_batched_eval(
        problem,
        evaluator,
        {1: "the inner scan repeats once for every outer row"},
    )

    assert result["passed"] is True
    assert result["score"] == 1.0
    assert captured["question"] == "What is the primary issue?"
    assert captured["expected"] == "unbounded nested-loop work\nquadratic join work"
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["judge_details"]["reasoning"] == "Equivalent diagnosis."


@pytest.mark.parametrize("accepted,confidence", [(True, 0.72), (False, 0.95)])
def test_batched_qa_uses_judge_verdict_not_confidence(accepted, confidence):
    evaluator = QAEvaluator()
    evaluator._judge_response_direct = lambda *_args, **_kwargs: (
        accepted,
        confidence,
        None,
        {"reasoning": "Stored verdict."},
    )
    problem = Problem(
        name="Semantic verdict",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer the question.",
        test_cases=[
            ProblemTestCase(name="case_1", input="Question", expected_output="alpha")
        ],
        metadata={"scoring": "judge", "judge_threshold": 0.6},
    )
    result = _run_batched_eval(problem, evaluator, {1: "beta"})
    assert result["passed"] is accepted
    assert result["score"] == float(accepted)
    detail = json.loads(result["metadata"])["test_case_details_list"][0]
    assert detail["score"] == float(accepted)


def test_batched_use_judge_rejection_does_not_grant_partial_credit():
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: (
        False,
        0.55,
        "Incorrect",
        {"reasoning": "Different diagnosis."},
    )
    problem = Problem(
        name="Semantic Judge Rejection",
        description="Reject a wrong diagnosis.",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="What is the primary issue?",
                expected_output="cardinality underestimate",
            )
        ],
        metadata={"use_judge": True, "judge_weight": 1.0},
    )

    result = _run_batched_eval(problem, evaluator, {1: "network latency"})

    assert result["passed"] is False
    assert result["score"] == 0.0
    details = json.loads(result["metadata"])["test_case_details_list"]
    assert details[0]["score"] == 0.0
    assert details[0]["judge_details"]["reasoning"] == "Different diagnosis."


def test_batched_writing_uses_configured_verifiers_not_exact_sample():
    problem = Problem(
        name="Strict Forbidden Letters",
        description="Write short texts adhering to constraints",
        type="writing",
        category="tests",
        problem_text="Write a sentence.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Write a sentence of EXACTLY 12 words about the ocean without e.",
                expected_output="A coral oasis anchors many bright fish within a vast aquatic habitat.",
            )
        ],
        metadata={
            "verifiers": [
                {
                    "name": "forbidden_strings",
                    "weight": 1.0,
                    "options": {"forbidden": ["e", "E"]},
                },
                {
                    "name": "word_count",
                    "weight": 1.0,
                    "options": {"count": 12},
                },
            ]
        },
    )

    response = "Salt liquid flows past cold rocks as small fish swim around sand."
    result = _run_batched_eval(problem, WritingEvaluator(), {1: response})

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_flattened_extraction_answers_are_regrouped_by_question():
    problem = Problem(
        name="Email Extraction",
        description="Extract emails",
        type="qa",
        category="extraction",
        problem_text="Extract emails.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Contact a@example.com.",
                expected_output="a@example.com",
            ),
            ProblemTestCase(
                name="case_2",
                input="Contact b@example.com or c@example.com.",
                expected_output="b@example.com, c@example.com",
            ),
            ProblemTestCase(
                name="case_3",
                input="Contact d@example.com.",
                expected_output="d@example.com",
            ),
        ],
    )
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    flattened = ["a@example.com", "b@example.com", "c@example.com", "d@example.com"]

    normalized = runner._normalize_batched_answer_list(problem, flattened)
    result = runner._evaluate_parsed_batched_responses(
        problem=problem,
        evaluator=QAEvaluator(),
        prompt="prompt",
        system_prompt="system",
        response='{"answers": []}',
        result={"usage": {}},
        parsed_responses={i + 1: answer for i, answer in enumerate(normalized)},
        start_time=time.time(),
        verbose=False,
    )

    assert normalized == [
        "a@example.com",
        "b@example.com, c@example.com",
        "d@example.com",
    ]
    assert result["passed"] is True
    assert result["score"] == 1.0

    missing_duplicate = Problem(
        name="Email Extraction With Duplicate",
        description="Extract emails",
        type="qa",
        category="extraction",
        problem_text="Extract emails.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Contact shared@example.com.",
                expected_output="shared@example.com",
            ),
            ProblemTestCase(
                name="case_2",
                input="Contact shared@example.com or b@example.com.",
                expected_output="shared@example.com, b@example.com",
            ),
            ProblemTestCase(
                name="case_3",
                input="Contact c@example.com.",
                expected_output="c@example.com",
            ),
        ],
    )

    assert runner._normalize_batched_answer_list(
        missing_duplicate,
        ["shared@example.com", "b@example.com", "c@example.com"],
    ) == ["shared@example.com", "b@example.com", "c@example.com"]


def test_flattened_extraction_line_fallback_is_regrouped_by_question():
    problem = Problem(
        name="Phone Number Extraction",
        description="Extract phone numbers",
        type="qa",
        category="extraction",
        problem_text="Extract phone numbers.",
        test_cases=[
            ProblemTestCase(
                name="case_1",
                input="Call 555.123.4567.",
                expected_output="555-123-4567",
            ),
            ProblemTestCase(
                name="case_2",
                input="Try (555) 987-6543 or 555-987-6544.",
                expected_output="(555) 987-6543, 555-987-6544",
            ),
            ProblemTestCase(
                name="case_3",
                input="Numbers: 555-111-2222, 555-222-3333, 555-333-4444.",
                expected_output="555-111-2222, 555-222-3333, 555-333-4444",
            ),
        ],
    )

    class FakeClient:
        def complete(self, **_kwargs):
            return {
                "content": "\n".join(
                    [
                        "555-123-4567",
                        "(555) 987-6543",
                        "555-987-6544",
                        "555-111-2222",
                        "555-222-3333",
                        "555-333-4444",
                    ]
                ),
                "usage": {},
            }

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = FakeClient()
    runner.temperature = 0
    runner.max_tokens = 128
    runner.supports_structured_outputs = False

    result = runner._run_problem_with_batched_test_cases(
        problem=problem,
        evaluator=QAEvaluator(),
        system_prompt="system",
        start_time=time.time(),
        verbose=False,
    )

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_inline_separator_batched_answers_are_parsed():
    problem = Problem(
        name="Inline Separators",
        description="Parse inline separators",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(name="case_1", input="First?", expected_output="alpha"),
            ProblemTestCase(name="case_2", input="Second?", expected_output="beta"),
            ProblemTestCase(name="case_3", input="Third?", expected_output="gamma"),
        ],
    )

    class FakeClient:
        def complete(self, **_kwargs):
            return {
                "content": "alpha --- beta --- gamma ---",
                "usage": {},
            }

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = FakeClient()
    runner.temperature = 0
    runner.max_tokens = 128
    runner.supports_structured_outputs = False

    result = runner._run_problem_with_batched_test_cases(
        problem=problem,
        evaluator=QAEvaluator(),
        system_prompt="system",
        start_time=time.time(),
        verbose=False,
    )

    assert result["passed"] is True
    assert result["score"] == 1.0


def test_inline_separator_numeric_answers_are_not_read_as_numbering():
    problem = Problem(
        name="Numeric Inline Separators",
        description="Parse numeric inline answers",
        type="qa",
        category="tests",
        problem_text="Answer each case.",
        test_cases=[
            ProblemTestCase(name="case_1", input="Cost?", expected_output="17.10"),
            ProblemTestCase(name="case_2", input="Posts?", expected_output="14"),
            ProblemTestCase(name="case_3", input="Time?", expected_output="6 hours\n6"),
        ],
    )

    class FakeClient:
        def complete(self, **_kwargs):
            return {
                "content": "17.10\n---\n14\n---\n6 hours\n---",
                "usage": {},
            }

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.client = FakeClient()
    runner.temperature = 0
    runner.max_tokens = 128
    runner.supports_structured_outputs = False

    result = runner._run_problem_with_batched_test_cases(
        problem=problem,
        evaluator=QAEvaluator(),
        system_prompt="system",
        start_time=time.time(),
        verbose=False,
    )

    assert result["passed"] is True
    assert result["score"] == 1.0


@pytest.mark.parametrize("problem_timeout", [0, 0.1])
def test_timeout_result_is_recorded_once_even_if_attempt_finishes_late(
    tmp_path, problem_timeout
):
    problem = Problem(
        name="Slow Problem",
        description="Times out",
        type="qa",
        category="tests",
        problem_text="Wait.",
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = problem_timeout
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(tmp_path / "benchmark.db"))
    runner.db_lock = threading.Lock()

    def slow_run_problem(_problem, verbose=False):
        time.sleep(0.3)
        return {
            "problem_name": _problem.name,
            "problem_type": _problem.type,
            "category": _problem.category,
            "prompt": _problem.problem_text,
            "response": "late",
            "expected": "",
            "passed": True,
            "score": 1.0,
            "weight": 1.0,
            "error_message": None,
            "execution_time": 0.3,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "cost": 0.0,
            "metadata": None,
        }

    runner._run_problem = slow_run_problem

    checkpoints = []
    run_id = runner.run_benchmark(
        verbose=False,
        on_result_recorded=lambda checkpoint_run_id, completed: checkpoints.append(
            (checkpoint_run_id, completed)
        ),
    )
    timed_out_threads = [
        thread
        for thread in threading.enumerate()
        if thread.name.startswith("brumark-attempt-Slow Problem-")
    ]
    if problem_timeout:
        assert timed_out_threads
        assert all(thread.daemon for thread in timed_out_threads)
    time.sleep(0.4)
    runner.close()

    conn = sqlite3.connect(tmp_path / "benchmark.db")
    rows = conn.execute(
        "select total_problems, total_passed, total_failed, score from runs where id=?",
        (run_id,),
    ).fetchone()
    result_count = conn.execute(
        "select count(*) from results where run_id=?", (run_id,)
    ).fetchone()[0]
    result = conn.execute(
        "select passed, error_message from results where run_id=?", (run_id,)
    ).fetchone()
    conn.close()

    assert result_count == 1
    if problem_timeout:
        assert rows == (1, 0, 1, 0.0)
        assert result[0] == 0
        assert "Timeout after 1 attempts" in result[1]
    else:
        assert rows == (1, 1, 0, 100.0)
        assert result[0] == 1
        assert result[1] is None
    assert checkpoints == [(run_id, 1)]


def test_unexpected_problem_exception_is_saved_to_results(tmp_path):
    problem = Problem(
        name="Broken Problem",
        description="Raises",
        type="qa",
        category="tests",
        problem_text="Explode.",
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(tmp_path / "benchmark.db"))
    runner.db_lock = threading.Lock()

    def broken_run_problem(_problem, verbose=False):
        time.sleep(0.05)
        raise RuntimeError("boom")

    runner._run_problem = broken_run_problem

    run_id = runner.run_benchmark(verbose=False)
    runner.close()

    conn = sqlite3.connect(tmp_path / "benchmark.db")
    rows = conn.execute(
        "select total_problems, total_passed, total_failed, score from runs where id=?",
        (run_id,),
    ).fetchone()
    result_count = conn.execute(
        "select count(*) from results where run_id=?", (run_id,)
    ).fetchone()[0]
    result = conn.execute(
        "select passed, error_message, execution_time from results where run_id=?",
        (run_id,),
    ).fetchone()
    conn.close()

    assert rows == (1, 0, 1, 0.0)
    assert result_count == 1
    assert result[0] == 0
    assert "Unexpected error: boom" in result[1]
    assert result[2] >= 0.05


def test_retryable_api_result_retries_before_recording(tmp_path):
    problem = Problem(
        name="Premature Response",
        description="Retries transport failure",
        type="qa",
        category="tests",
        problem_text="Say OK.",
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 1
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(tmp_path / "benchmark.db"))
    runner.db_lock = threading.Lock()

    attempts = []

    def run_problem(_problem, verbose=False):
        attempts.append(1)
        common = {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "expected": "OK",
            "weight": problem.weight,
            "execution_time": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
        if len(attempts) == 1:
            return {
                **common,
                "response": None,
                "passed": False,
                "score": 0.0,
                "error_message": "API error: Failed after 1 attempts: Response ended prematurely",
            }
        return {
            **common,
            "response": "OK",
            "passed": True,
            "score": 1.0,
            "error_message": None,
        }

    runner._run_problem = run_problem

    run_id = runner.run_benchmark(verbose=False)
    runner.close()

    conn = sqlite3.connect(tmp_path / "benchmark.db")
    rows = conn.execute(
        "select total_problems, total_passed, total_failed, score from runs where id=?",
        (run_id,),
    ).fetchone()
    result_count = conn.execute(
        "select count(*) from results where run_id=?", (run_id,)
    ).fetchone()[0]
    result = conn.execute(
        "select passed, error_message from results where run_id=?", (run_id,)
    ).fetchone()
    conn.close()

    assert len(attempts) == 2
    assert rows == (1, 1, 0, 100.0)
    assert result_count == 1
    assert result == (1, None)


def test_output_limited_only_retries_caps_and_preserves_prior_result_on_error(
    tmp_path, monkeypatch
):
    problems = [
        Problem(name=name, description="", type="qa", category="tests", problem_text=name)
        for name in ("Recovered", "Still Capped", "Provider Failed", "Scored")
    ]
    outcomes = {
        "Recovered": None,
        "Still Capped": "Incomplete response: max_output_tokens",
        "Provider Failed": "Incomplete response: stream_interrupted",
    }
    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 131072
    runner.max_workers = 1
    runner.problem_timeout = 120
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.db_lock = threading.Lock()
    validations = []
    runner.client = type("Client", (), {"validate_model": lambda self: validations.append(True)})()
    runner.loader = type(
        "Loader", (), {"problems_dir": "problems", "load_all_problems": lambda self: problems}
    )()
    with BenchmarkDatabase(str(tmp_path / "benchmark.db")) as db:
        runner.db = db
        run_id = db.create_run(runner.model, '{"max_tokens": 65536}')
        for problem in problems:
            capped = problem.name in outcomes
            db.save_result(
                run_id=run_id,
                problem_name=problem.name,
                problem_type=problem.type,
                category=problem.category,
                prompt=problem.problem_text,
                response="" if capped else "wrong",
                expected="ok",
                passed=False,
                score=0.0,
                completion_tokens=65536 if capped else 2,
                reasoning_tokens=65536 if capped else 0,
                total_tokens=65537 if capped else 3,
                error_message="Incomplete response: max_output_tokens" if capped else "Incorrect answer",
                metadata=metadata_with_problem_hash(None, problem_content_hash(problem)),
            )
        before = db.get_active_result_map(run_id)
        assert not BenchmarkRunner._result_needs_retry(before["Recovered"])
        retried = []

        def run_problem(problem, verbose=False):
            retried.append(problem.name)
            error = outcomes[problem.name]
            return {
                "problem_name": problem.name,
                "problem_type": problem.type,
                "category": problem.category,
                "prompt": problem.problem_text,
                "response": "" if error else "ok",
                "expected": "ok",
                "passed": not error,
                "score": 0.0 if error else 1.0,
                "weight": 1.0,
                "error_message": error,
                "execution_time": 0.0,
                "prompt_tokens": 0,
                "completion_tokens": 131072,
                "reasoning_tokens": 131000,
                "total_tokens": 131072,
            }

        monkeypatch.setattr(runner, "_run_problem", run_problem)
        assert runner.run_benchmark(
            continue_run=True, output_limited_only=True, problem_names=["Scored"]
        ) == run_id
        assert not validations
        assert runner.run_benchmark(
            continue_run=True, output_limited_only=True, verbose=False
        ) == -1
        assert set(retried) == outcomes.keys()
        active = db.get_active_result_map(run_id)
        assert set(active) == set(before)
        assert dict(active["Scored"]) == dict(before["Scored"])
        assert dict(active["Provider Failed"]) == dict(before["Provider Failed"])
        for name in ("Recovered", "Still Capped"):
            assert active[name]["id"] != before[name]["id"]
            assert json.loads(active[name]["metadata"])["max_tokens"] == 131072
        invalidated = {
            row["id"] for row in db.get_run_results(run_id, active_only=False)
            if row["invalidated_at"]
        }
        assert invalidated == {before["Recovered"]["id"], before["Still Capped"]["id"]}
        assert json.loads(db.get_run(run_id)["metadata"])["max_tokens"] == 65536


def test_continue_run_can_fill_missing_before_retrying_bad_terminations(tmp_path):
    problems = [
        Problem(
            name="Already Good",
            description="",
            type="qa",
            category="tests",
            problem_text="A",
        ),
        Problem(
            name="Already Failed",
            description="",
            type="qa",
            category="tests",
            problem_text="D",
        ),
        Problem(
            name="Provider Error",
            description="",
            type="qa",
            category="tests",
            problem_text="B",
        ),
        Problem(
            name="Timed Out",
            description="",
            type="qa",
            category="tests",
            problem_text="T",
        ),
        Problem(
            name="Missing Result",
            description="",
            type="qa",
            category="tests",
            problem_text="C",
        ),
    ]

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return problems

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("fake/model")
    db.save_result(
        run_id=run_id,
        problem_name="Already Good",
        problem_type="qa",
        category="tests",
        prompt="A",
        response="ok",
        expected="ok",
        passed=True,
        score=1.0,
    )
    db.save_result(
        run_id=run_id,
        problem_name="Already Failed",
        problem_type="qa",
        category="tests",
        prompt="D",
        response="wrong",
        expected="ok",
        passed=False,
        score=0.0,
        error_message="Incorrect answer",
    )
    db.save_result(
        run_id=run_id,
        problem_name="Provider Error",
        problem_type="qa",
        category="tests",
        prompt="B",
        response=None,
        expected="ok",
        passed=False,
        score=0.0,
        error_message="API error: upstream failed",
    )
    db.save_result(
        run_id=run_id,
        problem_name="Timed Out",
        problem_type="qa",
        category="tests",
        prompt="T",
        response=None,
        expected="ok",
        passed=False,
        score=0.0,
        error_message="Timeout after 1 attempts (45s each)",
    )
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0.2
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 120
    runner.problem_retries = 1
    runner.retry_delay = 0
    runner.judge_model = None
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()

    retried = []

    def run_problem(problem, verbose=False):
        retried.append(problem.name)
        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "response": "ok",
            "expected": "ok",
            "passed": True,
            "score": 1.0,
            "weight": 1.0,
            "error_message": None,
            "execution_time": 0.0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "cost": 0.0,
            "metadata": None,
        }

    runner._run_problem = run_problem

    continued_run_id = runner.run_benchmark(
        continue_run=True,
        missing_only=True,
        verbose=False,
    )

    assert continued_run_id == run_id
    assert retried == ["Missing Result"]

    retried.clear()
    continued_run_id = runner.run_benchmark(continue_run=True, verbose=False)
    runner.close()

    assert continued_run_id == run_id
    assert retried == ["Provider Error", "Timed Out"]

    conn = sqlite3.connect(db_path)
    run = conn.execute(
        "select total_problems, total_passed, total_failed, score, metadata from runs where id=?",
        (run_id,),
    ).fetchone()
    active_count = conn.execute(
        "select count(*) from results where run_id=? and invalidated_at is null",
        (run_id,),
    ).fetchone()[0]
    invalidated = conn.execute(
        "select count(*) from results where run_id=? and invalidated_at is not null",
        (run_id,),
    ).fetchone()[0]
    conn.close()

    assert run[:4] == (5, 4, 1, 80.0)
    metadata = json.loads(run[4])
    assert metadata["temperature"] == 0.2
    assert metadata["max_workers"] == 1
    assert metadata["problem_timeout"] == 120
    assert metadata["problem_retries"] == 1
    assert active_count == 5
    assert invalidated == 2


def test_continue_run_preserves_canonical_results_when_quota_hits_first(tmp_path):
    problems = [
        Problem(
            name="Already Good",
            description="",
            type="qa",
            category="tests",
            problem_text="A",
        ),
        Problem(
            name="Retry",
            description="",
            type="qa",
            category="tests",
            problem_text="B",
        ),
    ]

    class FakeClient:
        def validate_model(self):
            pass

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return problems

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("fake/model")
    db.save_result(
        run_id=run_id,
        problem_name="Already Good",
        problem_type="qa",
        category="tests",
        prompt="A",
        response="ok",
        expected="ok",
        passed=True,
        score=1.0,
    )
    db.save_result(
        run_id=run_id,
        problem_name="Retry",
        problem_type="qa",
        category="tests",
        prompt="B",
        response=None,
        expected="ok",
        passed=False,
        score=0.0,
        error_message="API error: upstream failed",
    )
    db.recompute_run(run_id)
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0.0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 30
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()

    def quota_exhausted(_problem, verbose=False):
        raise ProviderQuotaError("daily free quota exhausted")

    runner._run_problem = quota_exhausted
    continued_run_id = runner.run_benchmark(continue_run=True, verbose=False)
    runner.close()

    conn = sqlite3.connect(db_path)
    run = conn.execute(
        "select completed_at, total_problems, total_passed, total_failed from runs where id=?",
        (run_id,),
    ).fetchone()
    results = conn.execute(
        "select problem_name, passed, response from results where run_id=? and invalidated_at is null order by problem_name",
        (run_id,),
    ).fetchall()
    conn.close()

    assert continued_run_id == run_id
    assert run == (None, 2, 1, 1)
    assert results == [("Already Good", 1, "ok"), ("Retry", 0, None)]


def test_fresh_run_preserves_reservation_when_quota_hits_before_first_result(
    tmp_path,
):
    problem = Problem(
        name="Quota",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer.",
    )

    class FakeClient:
        def validate_model(self):
            pass

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "openai/gpt-5.6-sol:low"
    runner.temperature = 0.0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 30
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.request_delay = 0
    runner.judge_model = "openai/gpt-5.6-sol:low"
    runner.reasoning_effort = "low"
    runner.enforce_execution_policy = True
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(tmp_path / "benchmark.db"))
    runner.db_lock = threading.Lock()

    def quota_exhausted(_problem, verbose=False):
        raise ProviderQuotaError("daily free quota exhausted")

    runner._run_problem = quota_exhausted
    reservations = []

    def record_reservation(run_id):
        run = runner.db.get_run(run_id)
        reservations.append((run_id, json.loads(run["metadata"])["benchmark_policy"]))

    result = runner.run_benchmark(
        verbose=False,
        on_fresh_run_reserved=record_reservation,
    )
    run_id = reservations[0][0]
    run = runner.db.get_run(run_id)
    metadata = json.loads(run["metadata"])
    active_results = runner.db.get_active_run_results(run_id)
    runner.close()

    assert result == -1
    assert reservations == [(run_id, {"fresh_runs": 1, "max_fresh_runs": 10})]
    assert run["completed_at"] is None
    assert metadata["benchmark_policy"]["fresh_runs"] == 1
    assert active_results == []


def test_continue_run_accepts_free_model_alias_for_canonical_run(tmp_path):
    problems = [
        Problem(
            name="Needs Retry",
            description="",
            type="qa",
            category="tests",
            problem_text="retry",
        )
    ]

    class FakeClient:
        def validate_model(self, *, skip_free_fallback):
            assert skip_free_fallback is True
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return problems

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("nvidia/nemotron-3-super-120b-a12b")
    db.save_result(
        run_id=run_id,
        problem_name="Needs Retry",
        problem_type="qa",
        category="tests",
        prompt="retry",
        response=None,
        expected="ok",
        passed=False,
        score=0.0,
        error_message="Timeout after 1 attempts (45s each)",
    )
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "nvidia/nemotron-3-super-120b-a12b:free"
    runner.temperature = 0.0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 45
    runner.problem_retries = 1
    runner.retry_delay = 0
    runner.judge_model = None
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()

    retried = []

    def run_problem(problem, verbose=False):
        retried.append(problem.name)
        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "response": "ok",
            "expected": "ok",
            "passed": True,
            "score": 1.0,
            "weight": 1.0,
            "error_message": None,
            "execution_time": 0.0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "cost": 0.0,
            "metadata": None,
        }

    runner._run_problem = run_problem

    continued_run_id = runner.run_benchmark(continue_run=True, verbose=False)
    runner.close()

    assert continued_run_id == run_id
    assert retried == ["Needs Retry"]


def test_run_validates_mapped_free_api_model_without_fallback(tmp_path):
    problem = Problem(
        name="One",
        description="",
        type="qa",
        category="tests",
        problem_text="one",
    )

    class FakeClient:
        api_model = "tencent/hy3:free"

        def validate_model(self, *, skip_free_fallback):
            assert skip_free_fallback is True
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "tencent/hy3:high"
    runner.temperature = 0.0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 45
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.request_delay = 0.0
    runner.judge_model = None
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(tmp_path / "benchmark.db"))
    runner.db_lock = threading.Lock()
    runner._request_slot_lock = threading.Lock()
    runner._last_request_started_at = 0.0

    def run_problem(problem, verbose=False):
        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "response": "ok",
            "expected": "ok",
            "passed": True,
            "score": 1.0,
            "weight": 1.0,
            "error_message": None,
            "execution_time": 0.0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "cost": 0.0,
            "metadata": None,
        }

    runner._run_problem = run_problem

    run_id = runner.run_benchmark(verbose=False)
    runner.close()

    assert run_id > 0


def test_continue_run_drops_results_removed_from_corpus(tmp_path):
    problem = Problem(
        name="Current Problem",
        description="",
        type="qa",
        category="tests",
        problem_text="A",
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("fake/model")
    db.save_result(
        run_id=run_id,
        problem_name="Current Problem",
        problem_type="qa",
        category="tests",
        prompt="A",
        response="ok",
        expected="ok",
        passed=True,
        score=1.0,
    )
    db.save_result(
        run_id=run_id,
        problem_name="Deleted Problem",
        problem_type="qa",
        category="old",
        prompt="old",
        response="ok",
        expected="ok",
        passed=True,
        score=1.0,
    )
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()

    retried = []

    def run_problem(problem, verbose=False):
        retried.append(problem.name)
        raise AssertionError("passed current problem should not be retried")

    runner._run_problem = run_problem

    continued_run_id = runner.run_benchmark(
        continue_run=True, run_id=run_id, verbose=False
    )
    runner.close()

    conn = sqlite3.connect(db_path)
    run = conn.execute(
        "select total_problems, total_passed, total_failed, score from runs where id=?",
        (run_id,),
    ).fetchone()
    active_names = conn.execute(
        "select problem_name from results where run_id=? and invalidated_at is null",
        (run_id,),
    ).fetchall()
    deleted_reason = conn.execute(
        "select invalidation_reason from results where run_id=? and problem_name='Deleted Problem'",
        (run_id,),
    ).fetchone()[0]
    conn.close()

    assert continued_run_id == run_id
    assert retried == []
    assert run == (1, 1, 0, 100.0)
    assert active_names == [("Current Problem",)]
    assert deleted_reason == "Problem removed from benchmark corpus"


def test_continue_run_rescores_existing_results_with_current_problem_weights(tmp_path):
    easy = Problem(
        name="Easy Problem",
        description="",
        type="qa",
        category="tests",
        problem_text="A",
        weight=1.0,
    )
    hard = Problem(
        name="Hard Problem",
        description="",
        type="qa",
        category="tests",
        problem_text="B",
        weight=5.0,
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [easy, hard]

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("fake/model")
    db.save_result(
        run_id=run_id,
        problem_name="Easy Problem",
        problem_type="qa",
        category="tests",
        prompt="A",
        response="ok",
        expected="ok",
        passed=True,
        score=1.0,
        weight=1.0,
    )
    db.save_result(
        run_id=run_id,
        problem_name="Hard Problem",
        problem_type="qa",
        category="tests",
        prompt="B",
        response="bad",
        expected="ok",
        passed=True,
        score=0.0,
        weight=1.0,
    )
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()

    def run_problem(problem, verbose=False):
        raise AssertionError("failed result should not need rerun for weight sync")

    runner._run_problem = run_problem

    continued_run_id = runner.run_benchmark(
        continue_run=True, run_id=run_id, verbose=False
    )
    runner.close()

    conn = sqlite3.connect(db_path)
    run = conn.execute(
        "select total_problems, total_passed, total_failed, score from runs where id=?",
        (run_id,),
    ).fetchone()
    weights = dict(
        conn.execute(
            "select problem_name, weight from results where run_id=? and invalidated_at is null",
            (run_id,),
        ).fetchall()
    )
    conn.close()

    assert continued_run_id == run_id
    assert run[:3] == (2, 2, 0)
    assert run[3] == pytest.approx(100 / 6)
    assert weights == {"Easy Problem": 1.0, "Hard Problem": 5.0}


def test_continue_missing_only_retries_content_changed_problem(tmp_path):
    original = Problem(
        name="Changed Problem",
        description="",
        type="qa",
        category="tests",
        problem_text="Original prompt",
    )
    changed = Problem(
        name=original.name,
        description="",
        type="qa",
        category="tests",
        problem_text="Changed prompt",
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [changed]

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("fake/model")
    db.save_result(
        run_id=run_id,
        problem_name=original.name,
        problem_type="qa",
        category="tests",
        prompt=original.problem_text,
        response="old",
        expected="ok",
        passed=True,
        score=1.0,
        metadata=metadata_with_problem_hash(None, problem_content_hash(original)),
    )
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()
    retried = []

    def run_problem(problem, verbose=False):
        retried.append(problem.name)
        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "response": "new",
            "expected": "ok",
            "passed": True,
            "score": 1.0,
            "weight": 1.0,
            "error_message": None,
            "execution_time": 0.0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "cost": 0.0,
            "metadata": '{"attempt": 2}',
        }

    runner._run_problem = run_problem
    runner.run_benchmark(
        continue_run=True,
        missing_only=True,
        run_id=run_id,
        verbose=False,
    )
    result = runner.db.get_active_result_map(run_id)[changed.name]
    runner.close()

    assert retried == [changed.name]
    assert result["response"] == "new"
    assert problem_hash_from_metadata(result["metadata"]) == problem_content_hash(
        changed
    )
    assert json.loads(result["metadata"])["attempt"] == 2


def test_continue_adopts_hashless_result_without_rerunning(tmp_path):
    problem = Problem(
        name="Legacy Problem",
        description="",
        type="qa",
        category="tests",
        problem_text="Prompt",
    )

    class FakeClient:
        def validate_model(self):
            return None

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    db_path = tmp_path / "benchmark.db"
    db = BenchmarkDatabase(str(db_path))
    run_id = db.create_run("fake/model")
    db.save_result(
        run_id=run_id,
        problem_name=problem.name,
        problem_type="qa",
        category="tests",
        prompt=problem.problem_text,
        response="ok",
        expected="ok",
        passed=True,
        score=1.0,
        metadata='{"legacy": true}',
    )
    db.close()

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "fake/model"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(db_path))
    runner.db_lock = threading.Lock()

    def run_problem(problem, verbose=False):
        raise AssertionError("hashless baseline should be adopted without rerun")

    runner._run_problem = run_problem
    runner.run_benchmark(
        continue_run=True,
        missing_only=True,
        run_id=run_id,
        verbose=False,
    )
    result = runner.db.get_active_result_map(run_id)[problem.name]
    runner.close()

    assert problem_hash_from_metadata(result["metadata"]) == problem_content_hash(
        problem
    )
    assert json.loads(result["metadata"])["legacy"] is True


def test_database_coalesces_duplicate_runs_per_model(tmp_path):
    db_path = tmp_path / "benchmark.db"
    older = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
    older_done = (datetime.now() - timedelta(days=2, minutes=-1)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    newer = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    newer_done = (datetime.now() - timedelta(days=1, minutes=-1)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_name TEXT NOT NULL,
            started_at TIMESTAMP NOT NULL,
            completed_at TIMESTAMP,
            total_problems INTEGER,
            total_passed INTEGER,
            total_failed INTEGER,
            score REAL,
            metadata TEXT,
            total_cost REAL DEFAULT 0.0
        );
        CREATE TABLE results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER NOT NULL,
            problem_name TEXT NOT NULL,
            problem_type TEXT NOT NULL,
            category TEXT NOT NULL,
            prompt TEXT NOT NULL,
            response TEXT,
            expected TEXT,
            passed BOOLEAN NOT NULL,
            score REAL DEFAULT 0.0,
            weight REAL DEFAULT 1.0,
            error_message TEXT,
            execution_time REAL,
            prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            cost REAL DEFAULT 0.0,
            created_at TIMESTAMP NOT NULL,
            metadata TEXT,
            FOREIGN KEY (run_id) REFERENCES runs(id)
        );
    """)
    conn.execute(
        "INSERT INTO runs (model_name, started_at, completed_at) VALUES (?, ?, ?)",
        ("fake/model", older, older_done),
    )
    conn.execute(
        "INSERT INTO runs (model_name, started_at, completed_at) VALUES (?, ?, ?)",
        ("fake/model", newer, newer_done),
    )
    conn.execute(
        """
        INSERT INTO results (
            run_id, problem_name, problem_type, category, prompt, response,
            expected, passed, score, weight, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (1, "Shared Problem", "qa", "tests", "old", "wrong", "ok", 0, 0.0, 1.0, older),
    )
    conn.execute(
        """
        INSERT INTO results (
            run_id, problem_name, problem_type, category, prompt, response,
            expected, passed, score, weight, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (2, "Shared Problem", "qa", "tests", "new", "ok", "ok", 1, 1.0, 1.0, newer),
    )
    conn.execute(
        """
        INSERT INTO results (
            run_id, problem_name, problem_type, category, prompt, response,
            expected, passed, score, weight, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (1, "Old Only", "qa", "tests", "old", "ok", "ok", 1, 1.0, 1.0, older),
    )
    conn.commit()
    conn.close()

    db = BenchmarkDatabase(str(db_path))
    rows = db.get_all_runs()
    run_id = db.create_run("fake/model")
    active = db.get_active_result_map(run_id)
    ranking = db.get_model_ranking()
    db.close()

    assert [row["id"] for row in rows] == [2]
    assert run_id == 2
    assert set(active) == {"Shared Problem", "Old Only"}
    assert active["Shared Problem"]["passed"] == 1
    assert active["Old Only"]["passed"] == 1
    assert ranking[0]["question_count"] == 2
    assert ranking[0]["avg_score"] == 100.0
