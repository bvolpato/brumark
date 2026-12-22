import json
import re
from contextlib import redirect_stdout
from collections import defaultdict
from collections import Counter
from datetime import datetime, timedelta, timezone
from io import StringIO
from math import ceil
from pathlib import Path

import yaml

from src.evaluators.coding_evaluator import CodingEvaluator
from src.evaluators.qa_evaluator import QAEvaluator
from src.evaluators.writing_evaluator import VerifierRegistry, WritingEvaluator
from src.problem_loader import ProblemLoader

PROBLEMS_DIR = Path("problems")


def _all_problem_paths():
    return sorted(
        path
        for path in PROBLEMS_DIR.rglob("*.md")
        if path.name != ProblemLoader.FOLDER_INSTRUCTIONS_FILE
    )


def _first_expected_line(expected):
    if isinstance(expected, str):
        return next(
            (line.strip() for line in expected.splitlines() if line.strip()), ""
        )
    return str(expected)


def _expected_lines(expected):
    return [line.strip() for line in str(expected).splitlines() if line.strip()]


def _expected_contains(expected, value):
    expected_values = {line.lower() for line in _expected_lines(expected)}
    words = {
        0: "zero",
        1: "one",
        2: "two",
        3: "three",
        4: "four",
        5: "five",
        6: "six",
        7: "seven",
        8: "eight",
        9: "nine",
        10: "ten",
        11: "eleven",
        12: "twelve",
        13: "thirteen",
        14: "fourteen",
        15: "fifteen",
        16: "sixteen",
        34: "thirty-four",
        45: "forty-five",
    }
    return (
        str(value).lower() in expected_values
        or words.get(value, "").lower() in expected_values
    )


def _primary_expected(expected):
    return _first_expected_line(expected)


def _expected_number(expected):
    match = re.search(r"\{\{num:([^|} ]+)", str(expected))
    if match:
        return float(match.group(1))
    match = re.search(r"-?\d+(?:\.\d+)?", _primary_expected(expected).replace(",", ""))
    assert match is not None, expected
    return float(match.group(0))


def _expected_numeric_matches(actual, expected):
    match = re.search(
        r"\{\{num:([^|} ]+)\s*(?:\|\s*(round|tol|pct):(\d+(?:\.\d+)?))?\s*\}\}",
        str(expected),
    )
    assert match is not None, expected
    expected_value = float(match.group(1))
    tolerance_type = match.group(2)
    tolerance_value = float(match.group(3)) if match.group(3) else None

    if tolerance_type == "round":
        return round(actual, int(tolerance_value)) == round(
            expected_value, int(tolerance_value)
        )
    if tolerance_type == "tol":
        return abs(actual - expected_value) <= tolerance_value + 1e-9
    if tolerance_type == "pct":
        return (
            abs(actual - expected_value) / abs(expected_value) * 100 <= tolerance_value
        )
    return abs(actual - expected_value) < 1e-9


def _source_target_amount(text):
    match = re.search(r"Convert (-?\d+(?:\.\d+)?) ([^.]+?) to ([^.(]+)", text)
    assert match is not None, text
    return (
        float(match.group(1)),
        match.group(2).strip().lower(),
        match.group(3).strip().lower(),
    )


def _unit_key(unit):
    unit = re.sub(r"\([^)]*\)", "", unit.lower()).strip()
    unit = unit.removeprefix("degrees ").strip()
    aliases = {
        "kilometers": "kilometer",
        "meters": "meter",
        "miles": "mile",
        "feet": "foot",
        "inches": "inch",
        "centimeters": "centimeter",
        "yards": "yard",
        "pounds": "pound",
        "lbs": "pound",
        "ounces": "ounce",
        "grams": "gram",
        "kilograms": "kilogram",
        "tons": "ton",
        "liters": "liter",
        "gallons": "gallon",
        "cups": "cup",
        "milliliters": "milliliter",
        "fluid ounces": "fluid ounce",
        "quarts": "quart",
        "pints": "pint",
        "bytes": "byte",
        "bits": "bit",
        "kilobytes": "kilobyte",
        "megabytes": "megabyte",
        "gigabytes": "gigabyte",
        "terabytes": "terabyte",
        "petabytes": "petabyte",
        "exabytes": "exabyte",
    }
    return aliases.get(unit, unit)


def test_all_problem_files_have_required_quality_fields():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    issues = []
    seen_names = defaultdict(list)

    for path in _all_problem_paths():
        raw = path.read_text(encoding="utf-8")
        front_matter, body = loader._parse_markdown(raw)
        sections = loader._parse_sections(body)

        try:
            problem = loader.load_problem(path)
        except Exception as exc:
            issues.append(f"{path}: failed to load: {exc}")
            continue

        seen_names[problem.name].append(path)

        for key in ("name", "description", "type"):
            if not front_matter.get(key):
                issues.append(f"{path}: missing front-matter field {key}")

        if not sections.get("Problem"):
            issues.append(f"{path}: missing # Problem section")

        if problem.type == "coding":
            if not problem.function_name:
                issues.append(f"{path}: coding problem missing function_name")
            if not problem.solution:
                issues.append(f"{path}: coding problem missing reference solution")
            if not problem.test_cases:
                issues.append(f"{path}: coding problem missing test cases")

            output_order_free = re.search(
                r"(return|returns|answer|solution|result)[^\n.]{0,120}(any order|order does(?:n't| not) matter)",
                problem.problem_text,
                flags=re.IGNORECASE,
            )
            if output_order_free and problem.compare_mode != "unordered":
                issues.append(
                    f"{path}: order-free output needs compare_mode: unordered"
                )

        if (
            problem.type in {"qa", "writing", "tools", "exact", "datadog_query"}
            and not problem.test_cases
            and not problem.solution
        ):
            issues.append(
                f"{path}: {problem.type} problem missing test cases or solution"
            )

        if problem.type == "datadog_query":
            if problem.query_kind not in {"ddsql", "metrics"}:
                issues.append(f"{path}: invalid or missing query_kind")
            if not problem.world_path or not Path(problem.world_path).exists():
                issues.append(f"{path}: missing Datadog world")
            if problem.expected_result is None:
                issues.append(f"{path}: missing declared expected result")
            metadata = problem.metadata or {}
            if not isinstance(metadata.get("result_order_matters"), bool):
                issues.append(f"{path}: missing boolean metadata.result_order_matters")

        if problem.type == "bugfix":
            if not problem.bugfix_files:
                issues.append(f"{path}: bugfix problem missing files")
            if not problem.bugfix_test_command:
                issues.append(f"{path}: bugfix problem missing test command")
            if not problem.solution:
                issues.append(f"{path}: bugfix problem missing reference solution")

        if (problem.metadata or {}).get("scoring") == "judge":
            metadata = problem.metadata or {}
            if not metadata.get("judge_task") and problem.type == "qa":
                issues.append(f"{path}: judge-scored QA missing judge_task")
            threshold = metadata.get("judge_threshold", 0.6)
            if not 0 < float(threshold) <= 1:
                issues.append(f"{path}: judge_threshold must be in (0, 1]")

    for name, paths in seen_names.items():
        if len(paths) > 1:
            issues.append(f"duplicate problem name {name!r}: {paths}")

    assert issues == []


def test_datadog_skill_corpus_has_target_mix_and_no_trivia():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    datadog_dir = PROBLEMS_DIR / "datadog"
    problems = [
        problem
        for problem in loader.load_all_problems()
        if Path(problem.file_path).is_relative_to(datadog_dir)
    ]

    assert Counter(problem.type for problem in problems) == {
        "datadog_query": 78,
        "qa": 10,
        "bugfix": 4,
    }
    assert Counter(problem.category for problem in problems) == {
        "public_ddsql": 40,
        "metrics": 38,
        "analysis": 10,
        "bugfix": 4,
    }
    assert len(problems) == 92
    assert not list((PROBLEMS_DIR / "trivia").glob("*.md"))

    query_solutions = [
        problem.solution for problem in problems if problem.type == "datadog_query"
    ]
    assert len(query_solutions) == len(set(query_solutions))


def test_datadog_analysis_answers_match_independent_calculations():
    def percent(value):
        return f"{round(value, 2):g}%"

    def multiple(value):
        return f"{round(value, 2):g}x"

    expected_by_file = {
        "error_budget_burn_rate.md": [
            multiple(4_000 / (2_000_000 * (1 - 0.999))),
            percent(2_000 / (8_000_000 * (1 - 0.9995)) * 100),
            str(10_000 - 7_250),
            multiple(18 / (3 / 30 * 100)),
        ],
        "latency_percentile_deltas.md": [
            percent((420 - 240) / 240 * 100),
            percent((900 - 630) / 900 * 100),
            "Endpoint A",
            multiple(320 / 80),
        ],
        "metric_rate_rollups.md": [
            str((15_600 - 12_000) // 60),
            str(sum([12, 18, 10, 20, 15])),
            percent(sum([20, 30, 40, 50, 60]) / 5),
            str(9_000_000 // 300),
        ],
        "apdex_analysis.md": [
            f"{(700 + 200 / 2) / 1_000:g}",
            f"{(600 + 120 / 2) / 800:g}",
            f"{(1_500 + 300 / 2) / 2_000:g}",
            f"{(450 + 40 / 2) / 500:g}",
        ],
        "monitor_windows.md": ["Yes", "Yes", "No", "Yes"],
        "cardinality_estimation.md": [
            str(40 * 3 * 5),
            str(120 * 4 * 2),
            str(25 * 8 * 6),
            str(2_400 // 10),
        ],
        "capacity_headroom.md": [
            percent((96 - 72) / 96 * 100),
            str(ceil(4_500 / 600)),
            str(ceil(12 * 0.65 / 0.5)),
            percent((9 - 7.2) / 9 * 100),
        ],
        "log_error_trends.md": [
            percent((600 - 240) / 240 * 100),
            "checkout",
            multiple(125 / 50),
            "minute 4",
        ],
        "availability_weighting.md": [
            percent(9_900 / (9_900 + 100) * 100),
            percent((900 + 9_900) / (1_000 + 10_000) * 100),
            percent(375 / 250_000 * 100),
            percent((3_000 - (10 + 20 + 30)) / 3_000 * 100),
        ],
        "trace_sampling.md": [
            str(int(8_500 / 0.1)),
            percent(36_000 / 240_000 * 100),
            str(int(1_200 / 0.25)),
            multiple(0.05 / 0.2),
        ],
    }
    loader = ProblemLoader(str(PROBLEMS_DIR))
    analysis_dir = PROBLEMS_DIR / "datadog" / "analysis"

    assert sorted(path.name for path in analysis_dir.glob("*.md")) == sorted(
        [*expected_by_file, ProblemLoader.FOLDER_INSTRUCTIONS_FILE]
    )
    for filename, expected_answers in expected_by_file.items():
        problem = loader.load_problem(analysis_dir / filename)
        assert [
            _first_expected_line(test_case.expected_output)
            for test_case in problem.test_cases
        ] == expected_answers


def test_log_error_trends_accepts_ordinal_minute_answer():
    problem = ProblemLoader(str(PROBLEMS_DIR)).load_problem(
        PROBLEMS_DIR / "datadog" / "analysis" / "log_error_trends.md"
    )

    assert problem.test_cases[3].expected_output == "minute 4"
    assert problem.test_cases[3].all_expected_outputs == [
        "minute 4",
        "4th minute",
        "fourth minute",
    ]


def test_base_conversion_accepts_optional_hex_prefix():
    problem = ProblemLoader(str(PROBLEMS_DIR)).load_problem(
        PROBLEMS_DIR / "math" / "base_conversions.md"
    )

    assert problem.test_cases[7].all_expected_outputs == [
        "189ED",
        "0x189ED",
        "0X189ED",
    ]


def test_error_budget_burn_rate_accepts_unicode_multiplier_answers():
    problem = ProblemLoader(str(PROBLEMS_DIR)).load_problem(
        PROBLEMS_DIR / "datadog" / "analysis" / "error_budget_burn_rate.md"
    )

    assert problem.test_cases[0].all_expected_outputs == ["2x", "2×"]
    assert problem.test_cases[3].all_expected_outputs == ["1.8x", "1.8×"]


def test_latency_ratio_accepts_equivalent_multiplier_notation():
    problem = ProblemLoader(str(PROBLEMS_DIR)).load_problem(
        PROBLEMS_DIR / "datadog" / "analysis" / "latency_percentile_deltas.md"
    )

    assert problem.test_cases[3].all_expected_outputs == ["4x", "4×", "4:1"]


def test_state_machine_bucket_answer_accepts_explicit_label():
    problem = ProblemLoader(str(PROBLEMS_DIR)).load_problem(
        PROBLEMS_DIR / "reasoning" / "state_machine_tracing.md"
    )

    assert problem.test_cases[5].all_expected_outputs == [
        "10=7",
        "bucket10=7",
        "bucket 10=7",
    ]


def test_judged_problem_semantic_variants_match_without_judge():
    variants = {
        "API Compatibility Review": {
            1: "Forward incompatibility",
            2: "Duplicate charge",
            4: "Schema incompatibility",
            5: "Time offset error",
        },
        "Benchmark Run Analysis": {7: "Weighting dominance"},
        "Dataset Quality Audit": {
            1: "Group leakage",
            2: "Schema/metric coverage check",
            4: "Use a time-based split to prevent future data leakage",
        },
        "Incident Evidence Triage": {
            0: (
                "Rollback isolates config/instance regression causing ramped "
                "error rate (release-time bug)"
            ),
            3: "Gateway-localized failure",
            4: "Hotspot/resource issue in that AZ instance",
            7: "Pre-existing issue",
        },
        "Migration and Backfill Safety": {
            3: "5001",
            4: "Duplicate collisions",
            5: "Rows with default values",
            6: "Snapshot isolation / Max ID at start",
            7: "Update readers",
        },
        "Negative Instructions": {
            9: "Bright birds drift softly through misty midnight sky."
        },
        "Operational Capacity Estimation": {4: "699.8 GB"},
        "Output Length Control": {
            1: (
                "Waves roll toward shore. Salty winds carry mist. "
                "Deep currents shape life."
            ),
            4: "Silly snakes slide silently southward.",
            6: (
                "Rain taps softly on windows. Clouds darken the afternoon sky. "
                "Puddles gather along quiet streets. Gardens drink the fresh water."
            ),
            7: (
                "Technology transforms communication, automates tasks, expands "
                "knowledge, and connects global communities daily."
            ),
            9: "At dawn, robots found flowers growing beneath Mars.",
        },
        "PostgreSQL Query Plan Interpretation": {
            0: "Index on (tenant_id, status)",
            1: (
                "Nested-loop with per-row index lookup; investigate events "
                "join/index selectivity and loop scaling"
            ),
            7: "Hash spilled to disk",
        },
    }
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = QAEvaluator()

    def fail_if_called(*args, **kwargs):
        raise AssertionError("accepted variant should bypass judge")

    evaluator._judge_response = fail_if_called
    evaluator._judge_response_direct = fail_if_called

    problems = {problem.name: problem for problem in loader.load_all_problems()}
    for problem_name, replacements in variants.items():
        problem = problems[problem_name]
        answers = [
            _first_expected_line(test_case.expected_output)
            for test_case in problem.test_cases
        ]
        for index, answer in replacements.items():
            answers[index] = answer

        passed, error, score, _ = evaluator.evaluate(problem, "\n".join(answers))

        assert passed, f"{problem_name}: {error}"
        assert score == 1.0


def test_all_visible_compact_cases_are_loaded():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    issues = []

    for path in _all_problem_paths():
        raw = path.read_text(encoding="utf-8")
        visible_cases = raw.count("-->")
        if not visible_cases:
            continue

        problem = loader.load_problem(path)
        loaded_cases = len(problem.test_cases or [])
        if loaded_cases != visible_cases:
            issues.append(
                f"{path}: visible cases={visible_cases}, loaded cases={loaded_cases}"
            )

    assert issues == []


def test_structured_expected_answers_are_not_partial_fragments():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    issues = []

    for path in _all_problem_paths():
        problem = loader.load_problem(path)
        if problem.type == "coding":
            continue
        for test_case in problem.test_cases or []:
            for line in _expected_lines(test_case.expected_output):
                if line.startswith("- "):
                    issues.append(
                        f"{path} {test_case.name}: bullet fragment must be a complete one-line answer"
                    )
                if line.endswith(":"):
                    issues.append(
                        f"{path} {test_case.name}: mapping header fragment must not be an accepted answer"
                    )

    assert issues == []


def test_problem_names_are_human_readable():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    issues = []

    for path in _all_problem_paths():
        problem = loader.load_problem(path)
        if "_" in problem.name:
            issues.append(
                f"{path}: problem name should be display text, got {problem.name!r}"
            )

    assert issues == []


def test_expected_answer_lists_do_not_repeat_exact_values():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    issues = []

    for path in _all_problem_paths():
        problem = loader.load_problem(path)
        if problem.type == "coding":
            continue
        for test_case in problem.test_cases or []:
            if not isinstance(test_case.expected_output, str):
                continue

            seen = set()
            duplicates = []
            for line in _expected_lines(test_case.expected_output):
                if line in seen:
                    duplicates.append(line)
                seen.add(line)

            if duplicates:
                issues.append(
                    f"{path} {test_case.name}: duplicate expected answers {duplicates!r}"
                )

    assert issues == []


def test_complexity_analysis_has_simple_and_hard_time_space_cases():
    loader = ProblemLoader(str(PROBLEMS_DIR))

    simple = loader.load_problem(
        PROBLEMS_DIR / "code_reading" / "complexity_analysis.md"
    )
    hard = loader.load_problem(
        PROBLEMS_DIR / "code_reading" / "complexity_analysis_hard.md"
    )

    assert simple.name.endswith("Simple")
    assert hard.name.endswith("Hard")
    assert len(simple.test_cases) >= 6
    assert len(hard.test_cases) >= 8
    assert all(
        "space" in str(test_case.input).lower() for test_case in simple.test_cases
    )
    assert all("space" in str(test_case.input).lower() for test_case in hard.test_cases)


def test_tool_problem_expected_answers_match_environments():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    failures = []

    mastermind = loader.load_problem(PROBLEMS_DIR / "tools" / "mastermind.md")
    for test_case in mastermind.test_cases:
        target = test_case.input["target_code"]
        if test_case.expected_output != target or not re.fullmatch(r"\d{5}", target):
            failures.append(f"mastermind {test_case.name}: target/answer mismatch")

    assert failures == []


def test_datetime_answers_match_python_calendar_calculations():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    failures = []

    day_problem = loader.load_problem(PROBLEMS_DIR / "datetime" / "day_of_week.md")
    for test_case in day_problem.test_cases:
        match = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", test_case.input)
        actual = datetime.strptime(match.group(1), "%B %d, %Y").strftime("%A")
        if not _expected_contains(test_case.expected_output, actual):
            failures.append(f"day_of_week {test_case.name}: expected {actual}")

    epoch_problem = loader.load_problem(
        PROBLEMS_DIR / "conversions" / "epoch_timestamps.md"
    )
    for test_case in epoch_problem.test_cases:
        text = test_case.input
        expected = _primary_expected(test_case.expected_output)
        if "milliseconds" in text and "to an ISO" in text:
            millis = int(re.search(r"`(-?\d+)`", text).group(1))
            seconds, ms = divmod(millis, 1000)
            actual = (
                datetime.fromtimestamp(seconds, tz=timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%S"
                )
                + f".{ms:03d}Z"
            )
        elif "nanoseconds" in text and "to an ISO" in text:
            nanos = int(re.search(r"`(-?\d+)`", text).group(1))
            seconds, ns = divmod(nanos, 1_000_000_000)
            actual = (
                datetime.fromtimestamp(seconds, tz=timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%S"
                )
                + f".{ns:09d}Z"
            )
        elif "epoch in milliseconds" in text:
            iso = re.search(r"`([^`]+)`", text).group(1)
            dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            delta = dt - datetime(1970, 1, 1, tzinfo=timezone.utc)
            actual = str(
                (delta.days * 24 * 60 * 60 + delta.seconds) * 1000
                + delta.microseconds // 1000
            )
        elif "epoch in nanoseconds" in text:
            iso = re.search(r"`([^`]+)`", text).group(1)
            prefix, frac = iso.removesuffix("Z").split(".")
            dt = datetime.fromisoformat(prefix + "+00:00")
            delta = dt - datetime(1970, 1, 1, tzinfo=timezone.utc)
            actual = str(
                (delta.days * 24 * 60 * 60 + delta.seconds) * 1_000_000_000
                + int(frac)
            )
        else:
            raise AssertionError(text)
        if actual != expected:
            failures.append(f"epoch_timestamps {test_case.name}: expected {actual}")

    calendar_puzzles = loader.load_problem(
        PROBLEMS_DIR / "datetime" / "calendar_puzzles.md"
    )
    expected_puzzles = {
        "Test 1": datetime(2400, 2, 29).strftime("%A"),
        "Test 2": str((datetime(2026, 3, 4) - datetime(2023, 8, 17)).days - 1),
        "Test 3": (datetime(2037, 11, 19) + timedelta(days=9876)).strftime(
            "%Y-%m-%d"
        ),
        "Test 4": str(
            sum(
                (datetime(2028, 1, 1) + timedelta(days=offset)).weekday() == 0
                for offset in range(366)
            )
        ),
        "Test 5": datetime(2100, 12, 31).strftime("%A"),
        "Test 6": str(
            sum(
                year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
                for year in range(1600, 2401)
            )
        ),
        "Test 7": datetime(2100, 2, 28).strftime("%A"),
        "Test 8": (datetime(2024, 2, 29) + timedelta(days=1000)).strftime(
            "%Y-%m-%d"
        ),
        "Test 9": str(
            sum(
                366
                if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
                else 365
                for year in range(1999, 2005)
            )
        ),
        "Test 10": (datetime(2030, 1, 1) - timedelta(days=75)).strftime("%Y-%m-%d"),
        "Test 11": (datetime(2027, 1, 31) + timedelta(days=60)).strftime("%Y-%m-%d"),
        "Test 12": str(
            sum(datetime(2032, 2, day).weekday() >= 5 for day in range(1, 30))
        ),
    }
    for test_case in calendar_puzzles.test_cases:
        if (
            _primary_expected(test_case.expected_output)
            != expected_puzzles[test_case.name]
        ):
            failures.append(
                f"calendar_puzzles {test_case.name}: expected {expected_puzzles[test_case.name]}"
            )

    assert failures == []


def test_conversion_answers_match_independent_unit_calculations():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    failures = []

    def check(problem_name, test_case, actual):
        if not _expected_numeric_matches(actual, test_case.expected_output):
            failures.append(
                f"{problem_name} {test_case.name}: calculated {actual}, expected {test_case.expected_output}"
            )

    multi_step = loader.load_problem(
        PROBLEMS_DIR / "conversions" / "multi_step_conversions.md"
    )
    expected_multi_step = [
        12.75 * 1.609344 * 1000,
        (451 - 32) * 5 / 9,
        17.5 * 3.78541,
        37 * 29 * 0.3048**2,
        83 * 1609.344 / 3600,
        12 * 28.3168,
        7.25 * 2.20462 * 16,
        72 * 5280 / 3600 * 3.5,
        (310 - 273.15) * 9 / 5 + 32,
        875 / 14.7868,
    ]
    for test_case, actual in zip(multi_step.test_cases, expected_multi_step):
        check("multi_step_conversions", test_case, actual)

    assert failures == []


def test_code_reading_python_print_outputs_match_expected_answers():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    failures = []

    for path in sorted((PROBLEMS_DIR / "code_reading").glob("*.md")):
        if "complexity_analysis" in path.name:
            continue
        problem = loader.load_problem(path)
        for test_case in problem.test_cases or []:
            match = re.search(
                r"```python\n(.*?)\n```", str(test_case.input), flags=re.DOTALL
            )
            if not match or "print(" not in match.group(1):
                continue

            code = match.group(1)
            stdout = StringIO()
            namespace = {}
            with redirect_stdout(stdout):
                exec(code, namespace)

            lines = [line.rstrip() for line in stdout.getvalue().splitlines()]
            actual_forms = {
                "\n".join(lines).strip(),
                "; ".join(lines).strip(),
                " ".join(lines).strip(),
            }
            expected_forms = set(_expected_lines(test_case.expected_output))
            if actual_forms.isdisjoint(expected_forms):
                failures.append(
                    f"{path} {test_case.name}: actual={sorted(actual_forms)!r} expected={sorted(expected_forms)!r}"
                )

    assert failures == []


def test_structured_output_expected_answers_parse():
    loader = ProblemLoader(str(PROBLEMS_DIR))

    json_problem = loader.load_problem(
        PROBLEMS_DIR / "json_output" / "json_generation.md"
    )
    for test_case in json_problem.test_cases:
        for expected in _expected_lines(test_case.expected_output):
            json.loads(expected)

    yaml_problem = loader.load_problem(
        PROBLEMS_DIR / "json_output" / "yaml_generation.md"
    )
    for test_case in yaml_problem.test_cases:
        for expected in _expected_lines(test_case.expected_output):
            yaml.safe_load(expected)


def test_deterministic_reasoning_answers_match_independent_calculations():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    failures = []

    advanced = loader.load_problem(
        PROBLEMS_DIR / "reasoning" / "advanced_state_machines.md"
    )
    vowels = set("AEIOU")

    def walk_state(start, steps):
        current = start
        for step in range(1, steps + 1):
            index = ord(current) - ord("A")
            if current in vowels:
                current = chr((index + step) % 26 + ord("A"))
                if current in vowels:
                    current = chr((ord(current) - ord("A") + 1) % 26 + ord("A"))
            elif step % 2 == 0:
                current = chr((index - 3) % 26 + ord("A"))
            else:
                current = chr((index + 2) % 26 + ord("A"))
        return current

    for test_case in advanced.test_cases:
        match = re.search(r"Start from ([A-Z]).*exactly (\d+) steps", test_case.input)
        expected = walk_state(match.group(1), int(match.group(2)))
        if _first_expected_line(test_case.expected_output) != expected:
            failures.append(
                f"advanced_state_machines {test_case.name}: expected {expected}"
            )

    vm = loader.load_problem(PROBLEMS_DIR / "reasoning" / "virtual_machine_tracing.md")

    def execute_vm(program):
        instructions = []
        for match in re.finditer(r"(\d+)\. ([A-Z]{3}) ([^\n]+)", program):
            instructions.append(
                (int(match.group(1)), match.group(2), match.group(3).split())
            )

        registers = {}

        def value(token):
            return (
                int(token) if re.fullmatch(r"-?\d+", token) else registers.get(token, 0)
            )

        pc = 1
        steps = 0
        while 1 <= pc <= len(instructions):
            steps += 1
            if steps > 1000:
                raise AssertionError("VM program did not halt")
            _, op, args = instructions[pc - 1]
            if op == "SET":
                registers[args[0]] = value(args[1])
                pc += 1
            elif op == "ADD":
                registers[args[0]] = value(args[0]) + value(args[1])
                pc += 1
            elif op == "SUB":
                registers[args[0]] = value(args[0]) - value(args[1])
                pc += 1
            elif op == "MUL":
                registers[args[0]] = value(args[0]) * value(args[1])
                pc += 1
            elif op == "SWP":
                registers[args[0]], registers[args[1]] = value(args[1]), value(args[0])
                pc += 1
            elif op == "JIZ":
                pc = int(args[1]) if value(args[0]) == 0 else pc + 1
            elif op == "JMP":
                pc = int(args[0])
            else:
                raise AssertionError(f"unknown VM op {op}")
        return registers

    for test_case in vm.test_cases:
        target = re.search(r"final value of (R\d)", test_case.input).group(1)
        actual = execute_vm(test_case.input).get(target, 0)
        if _first_expected_line(test_case.expected_output) != str(actual):
            failures.append(
                f"virtual_machine_tracing {test_case.name}: expected {actual}"
            )

    exact = loader.load_problem(PROBLEMS_DIR / "reasoning" / "exact_counting.md")
    for test_case in exact.test_cases:
        text = str(test_case.input)
        actual = None
        match = re.search(
            r"letter '([^']+)' appear in (?:the sentence: |the word )?\"([^\"]+)\"",
            text,
        )
        if match and len(match.group(1)) == 1:
            actual = match.group(2).lower().count(match.group(1).lower())
        match = re.search(r"How many letters are in the word \"([^\"]+)\"", text)
        if match:
            actual = len(match.group(1))
        match = re.search(
            r"How many consonants are in the word \"([^\"]+)\" if y is treated as a vowel",
            text,
        )
        if match:
            actual = sum(
                char.isalpha() and char.lower() not in "aeiouy"
                for char in match.group(1)
            )
        match = re.search(r"How many words are in this sentence: \"([^\"]+)\"", text)
        if match:
            actual = len(match.group(1).split())
        match = re.search(r"Count the total number of digits in: \"([^\"]+)\"", text)
        if match:
            actual = sum(char.isdigit() for char in match.group(1))
        if actual is not None and not _expected_contains(
            test_case.expected_output, actual
        ):
            failures.append(f"exact_counting {test_case.name}: expected {actual}")

    assert failures == []


def test_corrected_problem_answers_match_independent_checks():
    loader = ProblemLoader(str(PROBLEMS_DIR))

    formatted = (
        loader.load_problem(
            PROBLEMS_DIR / "instruction_following" / "format_constraints.md"
        )
        .test_cases[0]
        .expected_output
    )
    assert _expected_contains(formatted, "PITHON")
    assert "PYTHON" not in _expected_lines(formatted)
    assert (
        _first_expected_line(
            loader.load_problem(PROBLEMS_DIR / "code_reading" / "assembly_tracing.md")
            .test_cases[2]
            .expected_output
        )
        == "377"
    )
    assert (
        _first_expected_line(
            loader.load_problem(PROBLEMS_DIR / "reasoning" / "relational_reasoning.md")
            .test_cases[3]
            .expected_output
        )
        == "Evan"
    )

    nested = loader.load_problem(
        PROBLEMS_DIR / "reasoning" / "nested_conditionals.md"
    ).test_cases
    assert _expected_lines(nested[1].expected_output) == ["(110, 4)"]
    assert _expected_lines(nested[5].expected_output) == ["14"]

    paradox = loader.load_problem(
        PROBLEMS_DIR / "reasoning" / "paradox_problems.md"
    ).test_cases
    assert _expected_lines(paradox[0].expected_output) == ["A"]
    assert _expected_lines(paradox[2].expected_output) == ["1210"]

    constraint = loader.load_problem(
        PROBLEMS_DIR / "reasoning" / "constraint_propagation.md"
    ).test_cases
    assert _expected_lines(constraint[0].expected_output) == ["Blue"]
    assert _expected_lines(constraint[2].expected_output) == ["4"]

    grids = loader.load_problem(
        PROBLEMS_DIR / "reasoning" / "logic_grids.md"
    ).test_cases
    assert _expected_lines(grids[4].expected_output) == ["Blue"]

    system_case = loader.load_problem(
        PROBLEMS_DIR / "math" / "system_solving.md"
    ).test_cases[3]
    assert _expected_lines(system_case.expected_output) == ["2.70"]

    assert (
        _first_expected_line(
            loader.load_problem(
                PROBLEMS_DIR / "string_manipulation" / "extreme_transforms.md"
            )
            .test_cases[1]
            .expected_output
        )
        == "cdbra"
    )

    consonants = (
        loader.load_problem(PROBLEMS_DIR / "string_manipulation" / "character_ops.md")
        .test_cases[6]
        .expected_output
    )
    assert _expected_contains(consonants, 8)
    assert not _expected_contains(consonants, 7)

    assert (
        _first_expected_line(
            loader.load_problem(PROBLEMS_DIR / "string_manipulation" / "token_level.md")
            .test_cases[5]
            .expected_output
        )
        == "6"
    )


def test_coding_reference_solutions_pass_all_declared_tests():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = CodingEvaluator(timeout=2)
    failures = []

    for path in _all_problem_paths():
        problem = loader.load_problem(path)
        if problem.type != "coding":
            continue
        passed, error, score, _details = evaluator.evaluate(
            problem, problem.solution or ""
        )
        if not passed:
            failures.append(f"{path}: score={score}: {error}")

    assert failures == []


def test_qa_accepts_equivalent_short_answers_for_audited_misses():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = QAEvaluator()
    cases = [
        (
            PROBLEMS_DIR / "reasoning" / "paradox_problems.md",
            ["A", "A Knight, B Knave", "1210", "23", "A, C, E"],
        ),
        (
            PROBLEMS_DIR / "math" / "error_detection.md",
            ["Step 3, 10232", "No", "Step 2, 20/30", "Step 4, $234.60", "Step 3, 26"],
        ),
    ]

    for path, answers in cases:
        problem = loader.load_problem(path)
        passed, error, score, _details = evaluator.evaluate(problem, "\n".join(answers))

        assert passed is True, f"{path}: {error}"
        assert score == 1.0


def test_grok_46_audited_semantic_alternatives_match_locally():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = QAEvaluator()

    yaml_case = loader.load_problem(
        PROBLEMS_DIR / "json_output" / "yaml_generation.md"
    ).test_cases[1]
    assert any(
        evaluator._matches_scoring_method(
            "{pipeline: [{lint: {required: true}}, {test: {required: false}}]}",
            str(expected),
            "yaml",
        )
        for expected in yaml_case.all_expected_outputs or []
    )

    weather_case = loader.load_problem(
        PROBLEMS_DIR / "instruction_following" / "negative_instructions.md"
    ).test_cases[7]
    constraint_result = evaluator._evaluate_case_constraints(
        "The temperature dropped overnight.",
        weather_case.metadata,
        str(weather_case.input),
    )
    assert constraint_result is not None and constraint_result[0] is True


def test_qa_canonical_answers_pass_without_llm_judge():
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = QAEvaluator()
    failures = []

    def fail_if_called(*args, **kwargs):
        raise AssertionError("canonical QA answer should not need LLM judge")

    evaluator._judge_response = fail_if_called
    evaluator._judge_response_direct = fail_if_called

    for path in _all_problem_paths():
        problem = loader.load_problem(path)
        if problem.type != "qa":
            continue

        if problem.test_cases:
            response = "\n".join(
                _first_expected_line(case.expected_output)
                for case in problem.test_cases
            )
        else:
            response = problem.solution or ""

        passed, error, score, _details = evaluator.evaluate(problem, response)
        if not passed:
            failures.append(f"{path}: score={score}: {error}")

    assert failures == []


def test_writing_canonical_answers_pass_without_llm_judge(monkeypatch):
    loader = ProblemLoader(str(PROBLEMS_DIR))
    evaluator = WritingEvaluator()
    failures = []

    def fail_llm_judge(*args, **kwargs):
        raise AssertionError("canonical writing answer should not need LLM judge")

    monkeypatch.setitem(VerifierRegistry._verifiers, "llm_judge", fail_llm_judge)

    for path in _all_problem_paths():
        problem = loader.load_problem(path)
        if problem.type != "writing" or not problem.test_cases:
            continue

        response = "\n".join(
            _first_expected_line(case.expected_output) for case in problem.test_cases
        )

        passed, error, score, _details = evaluator.evaluate(problem, response)
        if not passed:
            failures.append(f"{path}: score={score}: {error}")

    assert failures == []
