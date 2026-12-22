from pathlib import Path
from dataclasses import replace

import pytest

from src.evaluators.qa_evaluator import QAEvaluator, TemplateExpectedMatcher
from src.evaluators import writing_evaluator as writing_module
from src.problem_loader import Problem, ProblemLoader, TestCase as ProblemTestCase


def _qa_problem(expected_output: str) -> Problem:
    return Problem(
        name="Judge QA",
        description="Judge-backed QA",
        type="qa",
        category="tests",
        problem_text="Answer the question.",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="What is the main concern?",
                expected_output=expected_output,
            )
        ],
        metadata={
            "scoring": "judge",
            "judge_threshold": 0.6,
            "judge_task": "Answer accurately",
        },
    )


def test_judge_scored_multi_test_uses_local_match_before_llm_judge():
    evaluator = QAEvaluator()

    def fail_if_called(*args, **kwargs):
        raise AssertionError("LLM judge should not be called for local match")

    evaluator._judge_response_direct = fail_if_called

    problem = _qa_problem(
        "\n".join(
            [
                "Long-term profitability",
                "Profitability concerns",
                "Rising operating costs affecting profitability",
            ]
        )
    )

    passed, error, score, details = evaluator.evaluate(
        problem,
        "The main concern is long-term profitability due to rising operating costs.",
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["judge_details"]["skipped"] is True


def test_audited_case_answer_bypasses_llm_judge():
    evaluator = QAEvaluator()
    evaluator._judge_response_direct = lambda *_args, **_kwargs: pytest.fail(
        "audited answer should not call the LLM judge"
    )
    problem = _qa_problem("canonical answer")
    problem.test_cases[0].metadata = {
        "accepted_answers": ["audited equivalent"],
    }

    passed, error, score, details = evaluator.evaluate(problem, "audited equivalent")

    assert passed, error
    assert score == 1.0
    assert details[0]["judge_details"]["skipped"] is True


def test_direct_judge_includes_specific_question(monkeypatch):
    captured = {}

    def fake_verify(_response, _expected, config):
        captured.update(config)
        return True, 1.0, None

    monkeypatch.setattr(writing_module, "verify_llm_judge", fake_verify)

    result = QAEvaluator()._judge_response_direct(
        "Switzerland",
        "Luxembourg",
        _qa_problem("Luxembourg"),
        question="Name a landlocked European country without the letter a.",
    )

    assert result is not None
    assert "Specific question:" in captured["task_description"]
    assert "landlocked European country" in captured["task_description"]
    assert captured["criteria_weights"] == {
        "accuracy": 1.0,
        "completeness": 1.0,
        "grammar": 0.1,
        "formatting": 0.1,
    }


def test_judge_scored_multi_test_awards_full_credit_to_accepted_equivalent():
    evaluator = QAEvaluator()
    evaluator._judge_response_direct = lambda *_args, **_kwargs: (
        True,
        0.72,
        None,
        {"reasoning": "Semantically equivalent."},
    )

    passed, error, score, details = evaluator.evaluate(
        _qa_problem("forward-compatibility failure"),
        "Client failure on unknown enum",
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["score"] == 1.0
    assert details[0]["judge_details"] == {"reasoning": "Semantically equivalent."}


def test_opt_in_judge_prioritizes_correctness_over_style(monkeypatch):
    captured = {}

    def fake_verify(_response, _expected, config):
        captured.update(config)
        return True, 1.0, None

    monkeypatch.setattr(writing_module, "verify_llm_judge", fake_verify)
    problem = _qa_problem("Expected")
    problem.metadata = {"use_judge": True}

    result = QAEvaluator()._judge_response(
        "Equivalent",
        "Expected",
        problem,
        question="Provide the diagnostic label.",
    )

    assert result is not None
    assert captured["criteria_weights"] == {
        "accuracy": 1.0,
        "completeness": 1.0,
        "grammar": 0.1,
        "formatting": 0.1,
    }


def test_opt_in_judge_awards_full_credit_to_accepted_equivalent():
    problem = Problem(
        name="Semantic fallback",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer.",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="Question",
                expected_output="forward-compatibility failure",
            )
        ],
        metadata={"use_judge": True, "judge_weight": 1.0},
    )
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: (
        True,
        0.72,
        None,
        {"reasoning": "Semantically equivalent."},
    )

    passed, error, score, details = evaluator.evaluate(
        problem,
        "Client failure on unknown enum",
    )

    assert passed is True
    assert error is None
    assert score == 1.0
    assert details[0]["score"] == 1.0


def test_rejected_judge_does_not_grant_variable_partial_credit():
    problem = Problem(
        name="Semantic fallback",
        description="",
        type="qa",
        category="tests",
        problem_text="Answer.",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="Question",
                expected_output="correct answer",
            )
        ],
        metadata={"use_judge": True, "judge_weight": 1.0},
    )
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: (
        False,
        0.65,
        "not equivalent",
        None,
    )

    passed, _, score, _ = evaluator.evaluate(problem, "incorrect answer")

    assert passed is False
    assert score == 0.0


@pytest.mark.parametrize(
    ("problem_name", "case_index", "response"),
    [
        ("Concurrency and Lifecycle Review", 3, "Cancellation leak"),
        ("Datadog Analysis - Trace Sampling Estimates", 3, "4× decrease"),
        (
            "Datadog Analysis - Trace Sampling Estimates",
            3,
            "0.25x (4x fewer)",
        ),
        ("Datadog Analysis - Latency Percentile Deltas", 2, "A"),
        ("Datadog Analysis - Availability Aggregation", 1, "98.1818%"),
        ("Datadog Analysis - Log Error Trends", 3, "Fourth minute"),
        (
            "Word Problems",
            5,
            "Distance=240 miles; time=3.5 hours; average=68.571 mph",
        ),
        ("Word Problems", 8, "18x6"),
        ("Red Herring Word Problems", 4, "5 PM"),
        ("Red Herring Word Problems", 5, "10 AM"),
        (
            "Algorithmic Complexity Analysis - Hard",
            4,
            "O(n + u log(k + 1)) time, O(u + k) extra space",
        ),
        (
            "Constraint Following",
            0,
            "Ocean water shines bright today calmly",
        ),
        ("Negative Instructions", 0, "Crimson, Green, Indigo, Orange"),
        ("Negative Instructions", 4, "Czech Republic"),
        ("Negative Instructions", 7, "Bright skies bring warmth today."),
        ("Negative Instructions", 9, "Sly fox jumps on thick logs by dusk"),
        ("Negative Instructions", 9, "I will go to shop for milk now"),
        ("Output Length Control", 9, "The quick brown fox jumps over lazy dog"),
        ("Output Length Control", 9, "The dog ran fast through the dark forest."),
        ("Constraint Following", 1, "Burgundy;Brown;Bronze;Black"),
        ("Constraint Following", 6, "zebra;yak;wolf;tiger;bear"),
        ("Constraint Following", 6, "zebra;yak;wolf;tiger;cat"),
        (
            "Constraint Following",
            9,
            "Hello world hello world hello world hello",
        ),
        ("Format Constraints", 11, "I go now"),
        ("Dataset Quality Audit", 5, "normalize text"),
        ("API Compatibility Review", 1, "client throws"),
        ("Benchmark Run Analysis", 1, "excluding failures from denominator"),
        ("Benchmark Run Analysis", 3, "mean and variance"),
        (
            "PostgreSQL Query Plan Interpretation",
            1,
            "nested loop with 50k loops; consider hash join",
        ),
        (
            "Adversarial Logic Traps",
            5,
            "None: $27 = $25 + $2; plus $3 returned = $30",
        ),
    ],
)
def test_reviewed_semantic_variants_match_locally(problem_name, case_index, response):
    problem = next(
        problem
        for problem in ProblemLoader("problems").load_all_problems()
        if problem.name == problem_name
    )
    evaluator = QAEvaluator()

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("Reviewed semantic variant should match locally")

    evaluator._judge_response = fail_if_called
    evaluator._judge_response_direct = fail_if_called
    answers = [
        (
            test_case.all_expected_outputs
            or [str(test_case.expected_output).splitlines()[0]]
        )[0]
        for test_case in problem.test_cases
    ]
    answers[case_index] = response

    passed, error, score, _details = evaluator.evaluate(problem, "\n".join(answers))

    assert passed is True
    assert error is None
    assert score == 1.0


def test_list_expected_answer_rejects_partial_subset():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "jobs@company.com, hr@company.com",
        "hr@company.com, jobs@company.com",
    )
    assert evaluator._matches(
        "Email jobs@company.com and hr@company.com.",
        "jobs@company.com, hr@company.com",
    )
    assert not evaluator._matches(
        "jobs@company.com",
        "jobs@company.com, hr@company.com",
    )


def test_complexity_pair_matching_accepts_common_big_o_formats():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "Time: O(n), Space: O(1)",
        "Time O(n), space O(1)",
    )
    assert evaluator._matches(
        "Time O(V + E) and space O(V).",
        "Time O(V+E), space O(V)",
    )
    assert evaluator._matches(
        "O(n * 2^n) time, O(n * 2^n) space",
        "O(n*2^n) time, O(n*2^n) space",
    )
    assert evaluator._matches(
        "Time O(n·2^n), space O(n·2^n)",
        "Time O(n*2^n), space O(n*2^n)",
    )
    assert evaluator._matches(
        "O(2^n * n), O(2^n * n)",
        "Time O(n*2^n), space O(n*2^n)",
    )
    assert evaluator._matches(
        "O(n²) time, O(1) extra space",
        "Time O(n^2), space O(1)",
    )
    assert evaluator._matches(
        "O(n^{2}) time, O(1) extra space",
        "Time O(n^2), space O(1)",
    )
    assert evaluator._matches(
        "O(m*n) time, O(m*n) space",
        "Time O(mn), space O(mn)",
    )
    assert evaluator._matches(
        "O(n) time, O(k) space (k is alphabet size or max window size)",
        "O(n) time, O(k) space",
    )
    assert evaluator._matches(
        "Space O(1), time O(n)",
        "Time O(n), space O(1)",
    )
    assert evaluator._matches(
        "The loop runs O(n). Final answer: Space O(1), time O(n).",
        "Time O(n), space O(1)",
    )
    assert evaluator._matches(
        "O(n), O(1)",
        "Time O(n), space O(1)",
    )
    assert evaluator._matches(
        "O(n + u log k), O(u)",
        "Time O(n + u log k), space O(u)",
    )
    assert evaluator._matches(
        "O(n + u·log(min(k, u) + 1)) time, O(u + min(k, u)) extra space",
        "Time O(n + u*log(min(k,u)+1)), space O(u + min(k,u))",
    )
    assert evaluator._matches(
        "O(n + u log(min(k,u))) time, O(u + min(k,u)) extra space",
        "Time O(n + u*log(min(k,u)+1)), space O(u)",
    )
    assert evaluator._matches(
        "O(n + u log(k + 1)) time, O(u + k) extra space",
        "Time O(n + u log k), space O(u+k)",
    )
    assert not evaluator._matches(
        "Time: O(n), Space: O(n)",
        "Time O(n), space O(1)",
    )
    assert not evaluator._matches(
        "O(V + E), O(V + E)",
        "Time O(V+E), space O(V)",
    )
    assert not evaluator._matches(
        "O(n log n) time, O(1) space",
        "Time O(n), space O(1)",
    )
    assert not evaluator._matches(
        "O(n log n) time, O(1) space",
        "O(n) time, O(1) space",
    )


def test_numeric_matching_accepts_currency_format_variants():
    evaluator = QAEvaluator()

    assert evaluator._matches("$1,150.00", "$1150")
    assert evaluator._matches("5 hours", "5")
    assert evaluator._matches(
        "Fill 5, pour to 3, empty 3, pour to 3, fill 5, pour to 3, 6",
        "6",
    )
    assert evaluator._matches("0x00AD0E0F", "0xAD0E0F")
    assert evaluator._matches("AD0E0F", "0x00AD0E0F")
    assert evaluator._matches("AD0E0F", "0xAD0E0F")
    assert not evaluator._matches("13", "0xAD0E0F")


def test_error_budget_rubric_accepts_unicode_multiplier_sign():
    problem = ProblemLoader("problems").load_problem(
        Path("problems/datadog/analysis/error_budget_burn_rate.md")
    )
    evaluator = QAEvaluator()

    for index, actual in ((0, "2×"), (3, "1.8×")):
        expected = problem.test_cases[index].all_expected_outputs
        assert expected is not None
        assert any(evaluator._matches(actual, value) for value in expected)

    assert evaluator._matches("2", "2×")
    assert evaluator._matches("1.8", "1.8x")
    assert not evaluator._matches("3×", "2x")


def test_multiplier_rubric_accepts_ratio_notation():
    evaluator = QAEvaluator()

    assert evaluator._matches("4:1", "4x")
    assert evaluator._matches("4 : 1", "4×")
    assert evaluator._matches("4.0x", "4:1")
    assert evaluator._matches("4", "4x")
    assert evaluator._matches("4:1 (4x)", "4x")
    assert evaluator._matches("Decreases by a factor of 4 (1/4x)", "0.25x")
    assert evaluator._matches(
        "Decreases by a factor of 4 (to 25% of original volume)",
        "0.25x",
    )
    assert evaluator._matches("0.25x (4x fewer)", "0.25x")


def test_duration_matching_accepts_equivalent_parenthetical():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "225 minutes (3 hours 45 minutes)",
        "225 minutes",
    )
    assert evaluator._matches(
        "270 minutes (4 hours 30 minutes)",
        "4 hours 30 minutes",
    )
    assert evaluator._matches(
        "5 hours (X 0–2, Y 2–5, Z in parallel with Y)",
        "5 hours",
    )
    assert evaluator._matches(
        "Speed=240/4=60 mph; time=360/60=6 hours",
        "6 hours",
    )
    assert evaluator._matches(
        "time=12/5=2.4 hours =2 hours 24 minutes",
        "2.4 hours",
    )
    assert evaluator._matches("2.4 hours (12/5)", "2.4 hours")
    assert not evaluator._matches("2.4 hours (or 5)", "2.4 hours")
    assert not evaluator._matches("not 2.4 hours", "2.4 hours")
    assert not evaluator._matches("2:08:15 AM", "2:08:15 PM")
    assert not evaluator._matches("Increases 4x (then returns to 0.25x)", "0.25x")
    assert not evaluator._matches("3:1", "4x")
    assert evaluator._matches("10 AM", "10:00 AM")
    assert evaluator._matches("5 PM", "5:00 PM")


def test_duration_matching_does_not_parse_letter_counts_as_time_units():
    evaluator = QAEvaluator()
    expected = "A:3 C:3 E:1 H:1 I:2 L:2 R:2 S:1 T:2 Y:1"

    assert evaluator._matches("A:3 C:3 E:1  H:1 I:2 L:2 R:2 S:1 T:2 Y:1", expected)


def test_numeric_answer_accepts_parenthetical_derivation():
    evaluator = QAEvaluator()

    assert evaluator._matches("131072 (2^17)", "131072")
    assert not evaluator._matches("131071 (2^17)", "131072")


def test_numeric_template_accepts_final_derived_value():
    assert TemplateExpectedMatcher.match(
        "Distance=240 miles; time=3.5 hours; average=68.571 mph",
        "{{num:68.57 | round:0}} (mph|miles per hour)?",
    )


def test_dimension_matching_accepts_compact_notation():
    evaluator = QAEvaluator()

    assert evaluator._matches("18x6", "18 feet by 6 feet")
    assert not evaluator._matches("12x4", "18 feet by 6 feet")


def test_constraint_matcher_accepts_prefix_suffix_and_weather_sentence():
    evaluator = QAEvaluator()

    assert evaluator._evaluate_case_constraints(
        "Ocean water shines bright today calmly",
        {
            "constraints": {
                "word_count": 6,
                "required_prefix": "Ocean",
                "required_suffix": "calmly",
            }
        },
    ) == (True, 1.0, None)
    assert evaluator._evaluate_case_constraints(
        "Bright skies bring warmth today.",
        {
            "constraints": {
                "sentence_count": 1,
                "forbidden_words": ["rain", "sun", "cloud", "wind"],
                "required_any_words": ["sky", "skies", "weather", "warmth"],
            }
        },
    ) == (True, 1.0, None)


@pytest.mark.parametrize(
    "file,index,answer,passed",
    [
        ("reasoning/linked_list_simulation", 1, "G, H, A, C, X, D, E", True),
        ("reasoning/linked_list_simulation", 1, "G, H, C, A, X, D, E", False),
        ("reasoning/linked_list_simulation", 2, "1,2,3,3,5,7,8,10,10,11", False),
        (
            "instruction_following/length_control",
            0,
            "A small brown dog naps on a soft rug until dusk.",
            True,
        ),
        (
            "instruction_following/length_control",
            0,
            "My small brown dog naps on the soft rug until dusk.",
            False,
        ),
        (
            "instruction_following/negative_instructions",
            1,
            "Hot chili with corn fills my bowl.",
            True,
        ),
        (
            "instruction_following/negative_instructions",
            1,
            "Hot chili with corn fills my big bowl.",
            False,
        ),
        ("instruction_following/negative_instructions", 7, "It snowed.", True),
        (
            "instruction_following/negative_instructions",
            7,
            "It snowed. Fog followed",
            False,
        ),
        (
            "reasoning/adversarial_logic_traps",
            5,
            "None. The $27 includes the $25 room charge and the bellboy’s $2; the other $3 was returned.",
            True,
        ),
    ],
)
def test_authored_qa_rubrics_grade_locally(file, index, answer, passed, monkeypatch):
    problem = ProblemLoader().load_problem(Path("problems") / f"{file}.md")
    problem = replace(problem, test_cases=[problem.test_cases[index]])
    monkeypatch.setattr(
        writing_module,
        "_call_judge_model",
        lambda **kw: pytest.fail("Unexpected judge call"),
    )
    actual, _, score, _ = QAEvaluator().evaluate(problem, answer)
    assert (actual, score) == (passed, float(passed))


@pytest.mark.parametrize(
    "file,index,answer,correct",
    [
        (
            "reasoning/adversarial_logic_traps",
            5,
            "The doorman's tip came out of what the guests paid, not on top.",
            True,
        ),
        (
            "reasoning/adversarial_logic_traps",
            5,
            "The $27 and $2 should be added. The $25, $3 and $30 prove a dollar is missing.",
            False,
        ),
        (
            "instruction_following/negative_instructions",
            7,
            "Hailstones struck overnight.",
            True,
        ),
        (
            "instruction_following/negative_instructions",
            7,
            "I finished my book.",
            False,
        ),
    ],
)
def test_unrecognized_semantic_answers_reach_judge(
    file, index, answer, correct, monkeypatch
):
    problem = ProblemLoader().load_problem(Path("problems") / f"{file}.md")
    case = problem.test_cases[index]
    prompts = []

    def judge(**kwargs):
        prompts.append(kwargs["prompt"])
        return {"accuracy": 10 if correct else 0, "completeness": 10}

    monkeypatch.setattr(writing_module, "_call_judge_model", judge)
    passed, _, score, _ = QAEvaluator().evaluate(
        replace(problem, test_cases=[case]), answer
    )
    assert (passed, score) == (correct, float(correct))
    assert len(prompts) == 1 and answer in prompts[0] and case.input in prompts[0]


def test_multi_test_scoring_uses_all_expected_outputs():
    problem = Problem(
        name="Alternatives",
        description="",
        type="qa",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="Choose",
                expected_output="primary",
                all_expected_outputs=["primary", "alternate"],
            )
        ],
        metadata={},
    )

    passed, error, score, details = QAEvaluator().evaluate(problem, "alternate")

    assert passed, error
    assert score == 1.0
    assert details and details[0]["passed"] is True


def test_multi_test_scoring_ignores_matching_answer_numbers():
    problem = Problem(
        name="Numbered",
        description="",
        type="qa",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(name="Test 1", input="One", expected_output="5"),
            ProblemTestCase(name="Test 2", input="Two", expected_output="blue"),
        ],
        metadata={},
    )

    passed, error, score, _ = QAEvaluator().evaluate(
        problem,
        "1. 5 cents\n---\n2) blue\n---",
    )

    assert passed, error
    assert score == 1.0

    passed, _, _, details = QAEvaluator().evaluate(
        problem,
        "2. 5 cents\n1. blue",
    )
    assert not passed
    assert details and not any(detail["passed"] for detail in details)


def test_multi_test_scoring_preserves_numbered_list_answers():
    problem = Problem(
        name="Numbered List",
        description="",
        type="qa",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="List fruit",
                expected_output="1. Apple; 2. Grape; 3. Lemon",
            )
        ],
        metadata={},
    )

    passed, error, score, _ = QAEvaluator().evaluate(
        problem,
        "1. Apple; 2. Grape; 3. Lemon",
    )

    assert passed, error
    assert score == 1.0


def test_structured_output_matching_compares_parsed_values():
    evaluator = QAEvaluator()

    assert evaluator._matches_scoring_method(
        '{"items":[],"meta":{}}',
        '{"items": [], "meta": {}}',
        "json",
    )
    assert evaluator._matches_scoring_method(
        "items: []\nmeta: {}",
        "{items: [], meta: {}}",
        "yaml",
    )
    assert not evaluator._matches_scoring_method(
        "items: []; meta: {}",
        "{items: [], meta: {}}",
        "yaml",
    )


def test_structured_output_matching_accepts_alternate_json_structure():
    nested_contact = (
        '{"user": {"name": "Rao, Alice", '
        '"contact": {"email": null, "verified": false}}}'
    )
    top_level_contact = (
        '{"user": {"name": "Rao, Alice"}, '
        '"contact": {"email": null, "verified": false}}'
    )
    problem = Problem(
        name="Alternate JSON Structure",
        description="",
        type="qa",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="Return user and contact",
                expected_output=nested_contact,
                all_expected_outputs=[nested_contact, top_level_contact],
            )
        ],
        metadata={"scoring": "json"},
    )

    passed, error, score, _ = QAEvaluator().evaluate(problem, top_level_contact)

    assert passed, error
    assert score == 1.0


@pytest.mark.parametrize(
    ("scoring", "response", "expected"),
    [
        ("json", '1. {"items":[],"meta":{}}', '{"items": [], "meta": {}}'),
        ("yaml", "1. {items: [], meta: {}}", "{items: [], meta: {}}"),
        ("regex", r'1. ^"(?:[^"\\]|\\.)*"$', r'^"(?:[^"\\]|\\.)*"$'),
    ],
)
def test_structured_multi_test_accepts_matching_answer_number(
    scoring, response, expected
):
    problem = Problem(
        name="Numbered Structured Answer",
        description="",
        type="qa",
        category="tests",
        problem_text="",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="Return structured output",
                expected_output=expected,
            )
        ],
        metadata={"scoring": scoring},
    )

    passed, error, score, _ = QAEvaluator().evaluate(problem, response)

    assert passed, error
    assert score == 1.0


def test_key_value_scoring_gives_field_level_partial_credit():
    evaluator = QAEvaluator()
    expected = "A=2020;B=1010;C=730;epoch=82;applied=238;reversed=19"
    actual = "A=2020;B=1010;C=730;epoch=82;applied=219;reversed=19"

    assert evaluator._score_key_value_fields(actual, expected) == pytest.approx(5 / 6)
    assert evaluator._score_key_value_fields(expected, expected) == 1.0
    assert evaluator._score_key_value_fields("not structured", expected) == 0.0


def test_regex_matching_accepts_equivalent_patterns_and_rejects_loose_patterns():
    evaluator = QAEvaluator()
    expected = r"^[+-]?\d(?:_?\d)*\.\d(?:_?\d)*$"

    assert evaluator._matches_scoring_method(
        r"\A[+-]?[0-9]+(?:_[0-9]+)*\.[0-9]+(?:_[0-9]+)*\Z",
        expected,
        "regex",
    )
    assert not evaluator._matches_scoring_method(r".*", expected, "regex")


def test_numeric_template_accepts_fraction_response():
    evaluator = QAEvaluator()

    assert evaluator._matches("41152/263", "{{num:156.47 | tol:0.1}}")
    assert evaluator._matches("360/7", "{{num:51.43 | tol:0.1}}")
    assert evaluator._matches(
        "480/7 mph", "{{num:68.57 | round:0}} (mph|miles per hour)?"
    )


def test_numeric_matching_accepts_equivalent_standalone_fractions():
    evaluator = QAEvaluator()

    assert evaluator._matches("149/2", "74.5")
    assert evaluator._matches("65 / 2", "32.5")
    assert not evaluator._matches("149/3", "74.5")


def test_time_matching_accepts_equivalent_12_and_24_hour_formats():
    evaluator = QAEvaluator()

    assert evaluator._matches("14:08:15", "2:08:15 PM")
    assert evaluator._matches("2:08 PM", "14:08")
    assert not evaluator._matches("14:09:15", "2:08:15 PM")


def test_text_matcher_accepts_protocol_incompatibility_synonym():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "protocol incompatibility",
        "protocol wire incompatibility",
    )


def test_text_matcher_accepts_no_deployment_correlation_conclusion():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "No deployment correlation",
        "deployment is not root cause",
    )
    assert not evaluator._matches(
        "Deployment correlation",
        "deployment is not root cause",
    )


def test_text_matcher_accepts_metric_existence_validation():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "Validate metric existence in the environment.",
        "semantic validation",
    )
    assert not evaluator._matches(
        "Validate query syntax in the environment.",
        "semantic validation",
    )


def test_text_matcher_normalizes_unicode_hyphens():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "Olivier Pomel and Alexis Lê‑Quôc",
        "Olivier Pomel and Alexis Lê-Quôc",
    )
    assert evaluator._matches(
        "It doesn’t roll; roosters don’t lay eggs.",
        "Roosters don't lay eggs",
    )
    assert evaluator._matches("E,F,G", "[E, F, G]")


def test_optional_period_does_not_enable_fuzzy_numeric_answers():
    problem = Problem(
        name="Strict optional period",
        description="Only trailing punctuation is optional",
        type="qa",
        category="tests",
        problem_text="Answer exactly.",
        test_cases=[
            ProblemTestCase(
                name="Test 1",
                input="How many?",
                expected_output="10; Room A=5",
            )
        ],
        metadata={"optional_period": True},
    )
    evaluator = QAEvaluator()

    passed, error, score, details = evaluator.evaluate(problem, "10; Room A=5.")
    assert passed
    assert error is None
    assert score == 1.0
    assert details[0]["passed"] is True

    passed, error, score, details = evaluator.evaluate(problem, "11; Room A=5")
    assert not passed
    assert error
    assert score == 0.0
    assert details[0]["passed"] is False


def test_phone_matching_accepts_standard_format_variants():
    evaluator = QAEvaluator()

    assert evaluator._matches(
        "555-987-6543, 555-987-6543",
        "(555) 987-6543, 555-987-6543",
    )
    assert evaluator._matches(
        "555-111-2222, 555-333-4444, 555-555-6666",
        "(555) 111-2222, 555-333-4444, 555.555.6666",
    )
    assert not evaluator._matches(
        "555-111-2222, 555-333-4444",
        "(555) 111-2222, 555-333-4444, 555.555.6666",
    )


def test_short_code_expected_does_not_match_longer_partial_answer():
    evaluator = QAEvaluator()

    assert evaluator._matches("P2", "P2")
    assert not evaluator._matches("P2 gets $200 and P1 gets $50", "P2")


def test_negation_constraint_comma_lists_ignore_spacing():
    evaluator = QAEvaluator()
    expected = "Philippines, Turkey, Yemen"

    assert evaluator._matches("Philippines,Turkey,Yemen", expected)
    assert evaluator._matches("Philippines, Turkey, Yemen", expected)
    assert not evaluator._matches("Philippines,Yemen", expected)
    assert not evaluator._matches("some thing", "something")


def test_duration_matching_accepts_compact_hour_minute_formats():
    evaluator = QAEvaluator()
    expected = "5 hours 31 minutes"

    assert evaluator._matches("5h31m", expected)
    assert evaluator._matches("5h 31m", expected)
    assert evaluator._matches("5 hours 31 minutes", expected)
    assert evaluator._matches("331 minutes", expected)
    assert evaluator._matches("5 h 31 min", expected)
    assert evaluator._matches("5h31min", expected)
    assert evaluator._matches("5 h 31 minutes", expected)
    assert not evaluator._matches("5h30m", expected)
    assert not evaluator._matches("5 h 30 min", expected)


def test_complexity_matching_accepts_reordered_log_offset():
    evaluator = QAEvaluator()
    expected = "O(n + u*log(min(k,u)+1)) time, O(u + min(k,u)) space"
    assert evaluator._matches("O(n + u log(1 + min(k, u))) time, O(u) space", expected)
    assert not evaluator._matches(
        "O(n + log(1 + min(k, u))) time, O(u) space", expected
    )


@pytest.mark.parametrize(
    "answer,passed",
    [("42", True), (" 42 ", True), ("6*7", False), ("42+42-42", False), ("142", False)],
)
def test_exact_scoring_does_not_accept_unevaluated_expressions(answer, passed):
    problem = _qa_problem("42")
    problem.metadata = {"scoring": "exact"}
    result, _, score, _ = QAEvaluator().evaluate(problem, answer)
    assert result is passed
    assert score == float(passed)


@pytest.mark.parametrize(
    "name,index,answer,accepted",
    [
        ("Error Detection in Computations", 2, "Step 2, 2/3", True),
        ("Error Detection in Computations", 2, "Step 02, 2/3", True),
        ("Error Detection in Computations", 2, "Step 2, 3/5", False),
        ("Error Detection in Computations", 2, "Step 3, 2/3", False),
        ("Error Detection in Computations", 2, "Step 1, 20/30 = 2/3", False),
        ("Word Problems", 5, "68 4/7 mph", True),
        ("Word Problems", 5, "480/7 mph", True),
        ("Word Problems", 5, "69 mph", False),
        ("Word Problems", 7, "2 hours 24 minutes", True),
        ("Word Problems", 7, "2h24m", True),
        ("Word Problems", 7, "144 minutes", True),
        ("Word Problems", 7, "4 hours", False),
        ("Word Problems", 7, "5 hours", False),
        ("Word Problems", 7, "2 hours 23 minutes", False),
        ("Word Problems", 7, "1 day 2 hours 24 minutes", False),
        ("Word Problems", 7, "2 hours 24 minutes and 15 seconds", False),
        ("Word Problems", 7, "2 hours 24 minutes or 5 hours", False),
        ("Word Problems", 7, "2.4 hours or 144 minutes", True),
        ("Word Problems", 7, "The answer is 2 hours 24 minutes", True),
        ("Word Problems", 7, "2 hours 24 minutes (144 minutes)", True),
        ("Word Problems", 7, "Answer: 2 hours 24 minutes and 15 seconds", False),
        ("Word Problems", 7, "The answer is 1 day 2 hours 24 minutes", False),
        ("Word Problems", 7, "2 hours 24 minutes plus 15 seconds", False),
        ("Word Problems", 7, "2 hours 24 minutes (or 5 hours)", False),
        ("Word Problems", 7, "-2.4 hours", False),
        ("Novel Logic Puzzles", 8, "Cannot be determined", True),
        ("Novel Logic Puzzles", 8, "107", True),
        ("Novel Logic Puzzles", 8, "95 seconds", False),
        (
            "Algorithmic Complexity Analysis - Hard",
            3,
            "Time: O(n·2ⁿ), space: O(n·2ⁿ)",
            True,
        ),
        (
            "Algorithmic Complexity Analysis - Hard",
            3,
            "Time: O(n²·2ⁿ), space: O(n²·2ⁿ)",
            False,
        ),
        (
            "Algorithmic Complexity Analysis - Hard",
            4,
            "Time: O(n + u log(k + 2)), space: O(u)",
            True,
        ),
        (
            "Algorithmic Complexity Analysis - Hard",
            4,
            "Time: O(n + u*k), space: O(u)",
            False,
        ),
        ("Negative Instructions", 7, "It is snowing.", True),
        ("Negative Instructions", 7, "Rain is falling while it is snowing.", False),
        ("Incident Evidence Triage", 3, "Gateway or downstream connection path", True),
        (
            "YAML Output Generation",
            1,
            "{pipeline: {steps: [{lint: {required: true}}, {test: {required: false}}]}}",
            True,
        ),
        (
            "YAML Output Generation",
            1,
            "{pipeline: {steps: [{lint: {required: false}}, {test: {required: true}}]}}",
            False,
        ),
        (
            "PostgreSQL Query Plan Interpretation",
            5,
            "Per-loop averages: 100,000 rows and ~3 seconds cumulative node time.",
            True,
        ),
        ("PostgreSQL Query Plan Interpretation", 5, "3 seconds per loop", False),
        (
            "PostgreSQL Query Plan Interpretation",
            5,
            "100,000 rows and 3 seconds per loop",
            False,
        ),
    ],
)
def test_corrected_corpus_answers_match_locally(name, index, answer, accepted):
    problem = next(p for p in ProblemLoader().load_all_problems() if p.name == name)
    problem = replace(problem, test_cases=[problem.test_cases[index]])
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: None
    evaluator._judge_response_direct = lambda *_args, **_kwargs: None
    passed, _, score, _ = evaluator.evaluate(problem, answer)
    assert passed is accepted
    assert score == float(accepted)


def test_quantity_unit_matching_ignores_spacing_and_currency():
    evaluator = QAEvaluator()

    assert evaluator._matches("33.6TB", "33.6 TB")
    assert evaluator._matches("42TB", "42 TB")
    assert evaluator._matches("900ms", "900 ms")
    assert evaluator._matches("1300", "$1300")
    assert evaluator._matches("33.6TB", "33.6")
    assert not evaluator._matches("33.6TB", "42 TB")
    assert not evaluator._matches("900ms", "cannot determine")


def test_knight_knave_matching_accepts_assignment_format_variants():
    evaluator = QAEvaluator()

    assert evaluator._matches("A=Knight,B=Knave", "A knight, B knave")
    assert evaluator._matches("A=Knight,B=Knave", "A Knight, B Knave")
    assert evaluator._matches("A=Knight,B=Knave", "A is a Knight, B is a Knave")
    assert not evaluator._matches("A=Knight,B=Knight", "A knight, B knave")


def test_list_matching_treats_and_as_separator():
    evaluator = QAEvaluator()

    assert evaluator._matches("Quarter and nickel", "Quarter, nickel")
    assert evaluator._matches("Quarter, nickel", "Quarter and nickel")
    assert evaluator._matches("Quarter and nickel", "A quarter and a nickel")


def test_slash_grid_matching_ignores_spaces_inside_rows():
    evaluator = QAEvaluator()

    assert evaluator._matches("I E A / J F B / K G C", "IEA/JFB/KGC")
    assert evaluator._matches("6 5 / 4 3 / 2 1", "65/43/21")
    assert not evaluator._matches("I A E / J F B / K G C", "IEA/JFB/KGC")


def test_timestamp_matching_accepts_compact_meridiem():
    evaluator = QAEvaluator()

    assert evaluator._matches("Sunday,12:44:30PM", "Sunday 12:44:30 PM")
    assert not evaluator._matches("Sunday,12:44:30AM", "Sunday 12:44:30 PM")
