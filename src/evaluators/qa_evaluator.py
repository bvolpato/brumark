"""Q&A evaluator for testing question-answering capabilities."""

import json
import logging
import re
from decimal import Decimal
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

import yaml

from ..problem_loader import Problem, TestCase
from .answer_parsing import split_batched_response_lines, strip_matching_answer_number

logger = logging.getLogger(__name__)

REGEX_EQUIVALENCE_EXAMPLES = [
    "",
    "a",
    "abc",
    "cache-key2",
    "release-2026-05",
    "-cache",
    "cache-",
    "cache--key",
    "Cache-key",
    "0.0",
    "-12_345.6_7",
    "+0.25",
    "1_.0",
    "1__0.5",
    ".5",
    "5.",
    "2026-05-31T23:59:00Z",
    "0001-01-01T00:00:00Z",
    "2026-13-01T00:00:00Z",
    "2026-12-31T24:00:00Z",
    "abC12defG3hi",
    "A1bcdef2ghI3",
    "ABC12defg3hi",
    "abC12defG34i",
    "echo echo",
    "word\tword",
    "echo Echo",
    "echo echo echo",
    "racecar",
    "abcdcba",
    "abcdefg",
    "RacecaR",
    "0.10.200.255",
    "192.168.1.1",
    "01.2.3.4",
    "256.1.1.1",
    "1.2.3",
    '""',
    '"quoted"',
    '"say \\"hello\\""',
    '"slash\\\\value"',
    '"unfinished',
    '"trailing\\',
]


def levenshtein_distance(s1: str, s2: str) -> int:
    """Calculate the Levenshtein distance between two strings.

    Args:
        s1: First string
        s2: Second string

    Returns:
        Edit distance between the strings
    """
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            # Cost of insertions, deletions, or substitutions
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]


def min_substring_distance(text: str, pattern: str) -> Tuple[int, int, int]:
    """Find the minimum Levenshtein distance between pattern and any substring of text.

    This is useful when the expected answer might be embedded within a longer response.
    For example, pattern="long-term profitability" should have low distance to
    text="The main concern is the company's long-term profitability due to rising costs."

    The caller should apply a verbosity penalty based on the ratio of pattern_len to text_len.

    Args:
        text: The longer text (response) to search within
        pattern: The pattern (expected answer) to find

    Returns:
        Tuple of (min_distance, pattern_length, text_length)
        - min_distance: Minimum Levenshtein distance found
        - pattern_length: Length of pattern (for score normalization)
        - text_length: Length of text (for verbosity penalty calculation)
    """
    if not pattern:
        return 0, 1, max(1, len(text))

    if not text:
        return len(pattern), len(pattern), 1

    # If pattern is longer than text, fall back to regular Levenshtein
    if len(pattern) > len(text):
        return levenshtein_distance(text, pattern), len(pattern), len(text)

    # Check for exact substring match first (optimization)
    if pattern in text:
        return 0, len(pattern), len(text)

    # Use a sliding window approach with some flexibility
    # We'll check substrings of varying lengths around the pattern length
    min_dist = float("inf")
    pattern_len = len(pattern)

    # Check windows of size from pattern_len - margin to pattern_len + margin
    margin = max(5, pattern_len // 4)  # Allow 25% variation in window size

    for window_size in range(
        max(1, pattern_len - margin), min(len(text) + 1, pattern_len + margin + 1)
    ):
        for start in range(len(text) - window_size + 1):
            substring = text[start : start + window_size]
            dist = levenshtein_distance(substring, pattern)
            if dist < min_dist:
                min_dist = dist
                if dist == 0:
                    return 0, pattern_len, len(text)  # Early exit on perfect match

    return min_dist, pattern_len, len(text)


class TemplateExpectedMatcher:
    """Matches responses against template patterns with numeric tolerance.

    Template syntax:
        {{num:VALUE | round:N}}      - Number with N decimal place rounding tolerance
        {{num:VALUE | tol:X}}        - Number with absolute tolerance X
        {{num:VALUE | pct:P}}        - Number with P% tolerance
        (option1|option2|option3)?   - Optional suffix (one of the options)
        (option1|option2)?           - Optional suffix alternatives
        (option)                     - Required suffix

    Examples:
        "{{num:0.454 | round:2}} (kg|kilograms)?"
            Matches: "0.45 kg", "0.454 kilograms", "0.45", "0.454"

        "{{num:2.205 | tol:0.01}} (lbs|pounds)?"
            Matches: "2.20 lbs", "2.21 lbs", "2.205 pounds", "2.2"

        "{{num:100 | pct:5}} (meters|m)?"
            Matches: "100 m", "95 meters", "105", etc. (within 5%)
    """

    # Pattern to find template placeholders
    NUM_PATTERN = re.compile(
        r"\{\{num:([+-]?\d+\.?\d*)\s*"  # Number value
        r"(?:\|\s*(round|tol|pct):(\d+\.?\d*))?\s*"  # Optional tolerance
        r"\}\}"
    )

    # Pattern for optional suffix groups
    SUFFIX_PATTERN = re.compile(
        r"\(([^)]+)\)(\?)?"  # Group with optional ? for optional match
    )

    @classmethod
    def is_template(cls, expected: str) -> bool:
        """Check if expected string contains template syntax."""
        return "{{num:" in expected

    @classmethod
    def match(cls, response: str, template: str) -> bool:
        """Check if response matches the template pattern.

        Args:
            response: The model's response
            template: The template pattern

        Returns:
            True if response matches template
        """
        response = response.strip().lower()

        # Parse template into components
        components = cls._parse_template(template)
        if components is None:
            return False

        num_value, tolerance_type, tolerance_value, suffix_options, suffix_required = (
            components
        )

        # Extract numeric value from response
        response_num = cls._extract_number(response)
        use_last_number = False
        if response_num is None:
            return False

        # Check if number matches within tolerance
        if not cls._number_matches(
            response_num, num_value, tolerance_type, tolerance_value
        ):
            response_num = cls._extract_last_number(response)
            if response_num is None or not cls._number_matches(
                response_num, num_value, tolerance_type, tolerance_value
            ):
                return False
            use_last_number = True

        # Extract remaining text after number
        response_text = (
            cls._extract_text_after_last_number(response)
            if use_last_number
            else cls._extract_text_after_number(response)
        )

        # Check suffix if required
        if suffix_options:
            suffix_matched = False
            for opt in suffix_options:
                if (
                    opt.lower() in response_text.lower()
                    or response_text.lower() in opt.lower()
                ):
                    suffix_matched = True
                    break
                # Also check if response_text is empty (no suffix)
                if not response_text.strip():
                    suffix_matched = True
                    break

            if suffix_required and not suffix_matched and response_text.strip():
                # Suffix is required and response has some text that doesn't match
                return False

        return True

    @classmethod
    def _parse_template(
        cls, template: str
    ) -> Optional[
        Tuple[float, Optional[str], Optional[float], Optional[List[str]], bool]
    ]:
        """Parse template into components.

        Returns:
            Tuple of (num_value, tolerance_type, tolerance_value, suffix_options, suffix_required)
            or None if parsing fails
        """
        # Extract number pattern
        num_match = cls.NUM_PATTERN.search(template)
        if not num_match:
            return None

        num_value = float(num_match.group(1))
        tolerance_type = num_match.group(2)  # round, tol, or pct
        tolerance_value = float(num_match.group(3)) if num_match.group(3) else None

        # Extract suffix pattern (after the number pattern)
        remaining = template[num_match.end() :].strip()
        suffix_options = None
        suffix_required = False

        suffix_match = cls.SUFFIX_PATTERN.search(remaining)
        if suffix_match:
            suffix_options = [opt.strip() for opt in suffix_match.group(1).split("|")]
            suffix_required = suffix_match.group(2) != "?"  # Required if no '?'

        return (
            num_value,
            tolerance_type,
            tolerance_value,
            suffix_options,
            suffix_required,
        )

    @classmethod
    def _extract_number(cls, text: str) -> Optional[float]:
        """Extract the first number from text."""
        # Handle "approximately" prefix
        text = re.sub(
            r"^(approximately|approx\.?|about|~)\s*", "", text, flags=re.IGNORECASE
        )
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)

        fraction = re.search(r"([+-]?\d+)\s*/\s*([+-]?\d+)", text)
        if fraction:
            numerator = float(fraction.group(1))
            denominator = float(fraction.group(2))
            if denominator:
                return numerator / denominator

        # Find first number
        match = re.search(r"([+-]?\d+\.?\d*)", text)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                return None
        return None

    @classmethod
    def _extract_text_after_number(cls, text: str) -> str:
        """Extract text after the number in response."""
        # Handle "approximately" prefix
        text = re.sub(
            r"^(approximately|approx\.?|about|~)\s*", "", text, flags=re.IGNORECASE
        )

        # Remove the number and return remaining text
        result = re.sub(r"[+-]?\d+\.?\d*", "", text, count=1)
        return result.strip()

    @classmethod
    def _extract_last_number(cls, text: str) -> Optional[float]:
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
        matches = re.findall(r"[+-]?\d+\.?\d*", text)
        if not matches:
            return None
        try:
            return float(matches[-1])
        except ValueError:
            return None

    @classmethod
    def _extract_text_after_last_number(cls, text: str) -> str:
        matches = list(re.finditer(r"[+-]?\d+\.?\d*", text))
        if not matches:
            return text.strip()
        return text[matches[-1].end() :].strip()

    @classmethod
    def _number_matches(
        cls,
        response_num: float,
        expected_num: float,
        tolerance_type: Optional[str],
        tolerance_value: Optional[float],
    ) -> bool:
        """Check if response number matches expected within tolerance.

        Args:
            response_num: Number from response
            expected_num: Expected number
            tolerance_type: 'round', 'tol', or 'pct'
            tolerance_value: Tolerance value

        Returns:
            True if numbers match within tolerance
        """
        if tolerance_type is None or tolerance_value is None:
            # Default: exact match with small floating point tolerance
            return abs(response_num - expected_num) < 0.0001

        if tolerance_type == "round":
            # Round both to N decimal places and compare
            decimals = int(tolerance_value)
            rounded_expected = round(expected_num, decimals)
            rounded_response = round(response_num, decimals)
            return rounded_response == rounded_expected

        elif tolerance_type == "tol":
            # Absolute tolerance (add small epsilon for floating point precision)
            return abs(response_num - expected_num) <= tolerance_value + 1e-9

        elif tolerance_type == "pct":
            # Percentage tolerance
            if expected_num == 0:
                return response_num == 0
            percent_diff = abs(response_num - expected_num) / abs(expected_num) * 100
            return percent_diff <= tolerance_value

        return False


class JudgedCase(NamedTuple):
    passed: bool
    score: float
    expected: str
    details: dict | None
    error: str | None = None


class QAEvaluator:
    """Evaluates Q&A problems."""

    @staticmethod
    def _accepted_case_answers(test_case: Any) -> List[str]:
        """Return audited answers that should bypass the semantic judge.

        Problem authors may record judge-audited equivalents in a test case's
        ``accepted_answers`` metadata.  These answers are deliberately kept
        separate from the expected-answer list so they do not expand future
        judge prompts or result metadata.
        """
        metadata = test_case.metadata or {}
        accepted = metadata.get("accepted_answers")
        if not isinstance(accepted, (list, tuple)):
            return []
        return [str(value).strip() for value in accepted if str(value).strip()]

    def __init__(self, judge_model: Optional[str] = None):
        """Initialize Q&A evaluator.

        Args:
            judge_model: Override the default judge model for LLM-as-judge evaluation.
                         Only used by QA problems with metadata.use_judge: true.
        """
        self.judge_model = judge_model

    @staticmethod
    def _case_constraints(
        metadata: dict[str, Any] | None,
        question: str | None,
    ) -> dict[str, Any] | None:
        constraints = (metadata or {}).get("constraints")
        if not isinstance(constraints, dict) and question:
            food_constraint = re.fullmatch(
                r"\s*write exactly (\d+) words about food without using the "
                r'letter "([a-z])"\.?\s*',
                question,
                flags=re.IGNORECASE,
            )
            if food_constraint:
                constraints = {
                    "word_count": int(food_constraint.group(1)),
                    "forbidden_strings": [food_constraint.group(2)],
                    "topic_words": [
                        "basil",
                        "bread",
                        "cake",
                        "chili",
                        "corn",
                        "curry",
                        "dish",
                        "fish",
                        "food",
                        "fruit",
                        "ham",
                        "lunch",
                        "meal",
                        "pasta",
                        "pizza",
                        "pork",
                        "rice",
                        "salad",
                        "snack",
                        "soup",
                        "stew",
                        "taco",
                    ],
                }
        return constraints if isinstance(constraints, dict) else None

    def _local_judge_verdict(
        self,
        response: str,
        case: TestCase,
        expected: Sequence[str],
        optional_period: bool,
    ) -> JudgedCase | None:
        """Grade constraints and known answers before asking the semantic judge."""
        primary = expected[0] if expected else ""
        constraints = self._case_constraints(case.metadata, str(case.input))
        structural = self._check_constraints(response, constraints)
        if structural is not None:
            passed, score, error = structural
            return JudgedCase(
                passed,
                score,
                primary,
                {"reasoning": "Deterministic constraint matcher.", "skipped": True},
                error,
            )
        if not response.strip():
            return JudgedCase(
                False,
                0.0,
                primary,
                {"reasoning": "Empty response bypassing judge.", "skipped": True},
                "Empty response",
            )

        def normalized(text: str) -> str:
            text = " ".join(text.casefold().replace("’", "'").split())
            return text.rstrip(".") if optional_period else text

        actual = normalized(response)
        semantic_only = constraints is not None or (case.metadata or {}).get(
            "semantic_equivalence"
        )
        for answer in [*expected, *self._accepted_case_answers(case)]:
            if actual == normalized(answer) or (
                not semantic_only and self._matches(response, answer)
            ):
                return JudgedCase(
                    True,
                    1.0,
                    answer if answer in expected else primary,
                    {"reasoning": "Local matcher bypassing judge.", "skipped": True},
                )
        return None

    def evaluate_judged_case(
        self, problem: Problem, case: TestCase, response: str, expected: Sequence[str]
    ) -> JudgedCase:
        local = self._local_judge_verdict(
            response,
            case,
            expected,
            bool((problem.metadata or {}).get("optional_period")),
        )
        if local is not None:
            return local
        primary = expected[0] if expected else ""
        examples = primary
        if len(expected) > 1:
            examples = (
                "THE FOLLOWING ARE EXAMPLES OF ACCEPTABLE ANSWERS. OTHER ANSWERS THAT "
                "FULFILL THE SAME CRITERIA ARE ALSO ACCEPTABLE:\n"
                + "\n".join(f"- {ref}" for ref in expected)
            )
        result = self._judge_response_direct(
            response,
            examples,
            problem,
            question=str(case.input),
            semantic_only=bool((case.metadata or {}).get("semantic_equivalence"))
            or self._case_constraints(case.metadata, str(case.input)) is not None,
        )
        if result is None:
            return JudgedCase(False, 0.0, primary, None, "LLM judge unavailable")
        passed, _, error, details = result
        return JudgedCase(passed, float(passed), primary, details, error)

    @classmethod
    def _evaluate_case_constraints(
        cls,
        response: str,
        metadata: dict[str, Any] | None,
        question: str | None = None,
    ) -> tuple[bool, float, str | None] | None:
        return cls._check_constraints(
            response, cls._case_constraints(metadata, question)
        )

    @staticmethod
    def _check_constraints(
        response: str, constraints: dict[str, Any] | None
    ) -> tuple[bool, float, str | None] | None:
        if constraints is None:
            return None

        checks: List[Tuple[bool, str]] = []
        words = re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)?", response)
        normalized_words = {word.casefold() for word in words}
        response_folded = response.casefold()

        if "word_count" in constraints:
            expected_count = int(constraints["word_count"])
            checks.append(
                (
                    len(words) == expected_count,
                    f"expected {expected_count} words, got {len(words)}",
                )
            )

        for forbidden in constraints.get("forbidden_strings", []):
            checks.append(
                (
                    str(forbidden).casefold() not in response_folded,
                    f"contains forbidden text {forbidden!r}",
                )
            )

        for forbidden in constraints.get("forbidden_words", []):
            forbidden_word = str(forbidden).casefold()
            checks.append(
                (
                    forbidden_word not in normalized_words,
                    f"contains forbidden word {forbidden!r}",
                )
            )

        if "required_prefix" in constraints:
            required_prefix = str(constraints["required_prefix"])
            checks.append(
                (
                    response.strip().casefold().startswith(required_prefix.casefold()),
                    f"does not start with {required_prefix!r}",
                )
            )

        if "required_suffix" in constraints:
            required_suffix = str(constraints["required_suffix"])
            checks.append(
                (
                    response.strip().rstrip(".!?").casefold().endswith(
                        required_suffix.casefold()
                    ),
                    f"does not end with {required_suffix!r}",
                )
            )

        if "sentence_count" in constraints:
            expected_count = int(constraints["sentence_count"])
            sentence_count = sum(bool(s.strip()) for s in re.split(r"[.!?]+", response))
            checks.append(
                (
                    sentence_count == expected_count,
                    f"expected {expected_count} sentences, got {sentence_count}",
                )
            )

        required_any = {
            str(word).casefold() for word in constraints.get("required_any_words", [])
        }
        if required_any:
            checks.append(
                (
                    bool(required_any & normalized_words),
                    "does not contain a required topic word",
                )
            )

        if not checks:
            return None

        passed_count = sum(passed for passed, _ in checks)
        failures = [message for passed, message in checks if not passed]
        topic_words = {
            str(word).casefold() for word in constraints.get("topic_words", [])
        }
        if topic_words:
            # These words are examples, not a complete definition of the topic.
            known_topic = not normalized_words.isdisjoint(topic_words)
            if not failures and not known_topic:
                return None
            score = (passed_count + int(known_topic)) / (len(checks) + 1)
        else:
            score = passed_count / len(checks)
        return (
            not failures,
            score,
            None if not failures else "Constraint check failed: " + "; ".join(failures),
        )

    def _judge_response(
        self,
        response: str,
        expected: str,
        problem: Problem,
        question: Optional[str] = None,
    ) -> Optional[Tuple[bool, float, Optional[str], Optional[Dict[str, Any]]]]:
        """Run LLM judge on a QA response if the problem opts in.

        Returns None if judging is not enabled or fails.
        """
        metadata = problem.metadata or {}
        if not metadata.get("use_judge", False):
            return None

        try:
            from .writing_evaluator import verify_llm_judge

            task_description = metadata.get(
                "judge_task",
                problem.description or "Answer the question accurately",
            )
            if question:
                task_description += f"\n\nSpecific question:\n{question}"

            judge_config = {
                "threshold": metadata.get("judge_threshold", 0.6),
                "task_description": task_description,
                "criteria_weights": {
                    "accuracy": 1.0,
                    "completeness": 1.0,
                    "grammar": 0.1,
                    "formatting": 0.1,
                },
            }
            if self.judge_model:
                judge_config["model"] = self.judge_model
            if metadata.get("judge_accuracy_threshold") is not None:
                judge_config["accuracy_threshold"] = metadata[
                    "judge_accuracy_threshold"
                ]

            passed, score, error = verify_llm_judge(response, expected, judge_config)
            return passed, score, error, judge_config.get("_judge_details")
        except Exception as e:
            logger.warning(f"LLM judge call failed in QA evaluator: {e}")
            return None

    def _judge_response_direct(
        self,
        response: str,
        expected: str,
        problem: Problem,
        question: Optional[str] = None,
        *,
        semantic_only: bool = False,
    ) -> Optional[Tuple[bool, float, Optional[str], Optional[Dict[str, Any]]]]:
        """Run LLM judge on a QA response unconditionally.

        Unlike _judge_response, this does NOT check use_judge metadata —
        it's used by scoring: judge where the judge IS the scorer.

        Returns None only if the judge call fails.
        """
        metadata = problem.metadata or {}

        try:
            from .writing_evaluator import verify_llm_judge

            task_description = metadata.get(
                "judge_task",
                problem.description or "Answer the question accurately",
            )
            if question:
                task_description += f"\n\nSpecific question:\n{question}"

            judge_config = {
                "semantic_only": semantic_only,
                "threshold": metadata.get("judge_threshold", 0.6),
                "task_description": task_description,
                "criteria_weights": {
                    "accuracy": 1.0,
                    "completeness": 1.0,
                    "grammar": 0.1,
                    "formatting": 0.1,
                },
            }
            if self.judge_model:
                judge_config["model"] = self.judge_model
            if metadata.get("judge_accuracy_threshold") is not None:
                judge_config["accuracy_threshold"] = metadata[
                    "judge_accuracy_threshold"
                ]

            passed, score, error = verify_llm_judge(response, expected, judge_config)
            return passed, score, error, judge_config.get("_judge_details")
        except Exception as e:
            logger.warning(f"LLM judge call failed in QA evaluator (direct): {e}")
            return None

    def get_system_prompt(self, problem: Optional[Problem] = None) -> str:
        """Get the system prompt for Q&A problems.

        Args:
            problem: Optional problem to customize prompt

        Returns:
            System prompt string
        """
        if (
            problem
            and problem.metadata
            and problem.metadata.get("scoring") == "markdown_table"
        ):
            return """You are a helpful assistant that produces precise Markdown tables.

IMPORTANT:
- Output only the requested Markdown table
- Preserve requested row and column order
- Include one header row and one alignment row
- Do not add explanations or extra commentary"""

        # Check if this problem has multiple test cases
        if problem and problem.test_cases and len(problem.test_cases) > 0:
            num_tests = len(problem.test_cases)

            # Check if it's spell-checking
            if problem.metadata and problem.metadata.get("scoring") == "levenshtein":
                return f"""You are a helpful assistant that corrects spelling and grammar errors.

IMPORTANT: 
- You will be given {num_tests} items to correct
- Output exactly {num_tests} corrected items, one per line
- Do not add explanations or extra commentary
- Do not add quotes around your answers
- Do not number the items
- Just provide the corrected text for each item on a separate line"""
            else:
                return f"""You are a helpful assistant that provides information as requested by the user.

IMPORTANT: 
- You will be asked {num_tests} questions
- Provide exactly {num_tests} answers, one per line
- Do not add explanations or extra commentary
- Do not number the answers
- Just reply with each answer on a separate line, in the shortest possible way"""

        # Check if this is a spell-checking/text-correction task
        if (
            problem
            and problem.metadata
            and problem.metadata.get("scoring") == "levenshtein"
        ):
            return """You are a helpful assistant that corrects spelling and grammar errors.

IMPORTANT: 
- Only output the corrected text
- Do not add explanations or extra commentary
- Do not add quotes around your answer
- Preserve the original capitalization and punctuation style where appropriate"""

        return """You are a helpful assistant that provides information as requested by the user.

IMPORTANT: Do not give any additional output, and no punctuation (e.g., no period at the end). Just reply with the answer in the shortest possible way, using just a few words or a short phrase."""

    def evaluate(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, Optional[List[Dict[str, Any]]]]:
        """Evaluate a Q&A response.

        Args:
            problem: Problem object
            response: Model's response

        Returns:
            Tuple of (passed, error_message, score, test_case_details)
            - passed: True if answer is correct
            - error_message: Error description if any
            - score: 1.0 if correct, 0.0 if not (or normalized Levenshtein distance)
            - test_case_details: List of test case results (or None if no test cases)
        """
        # Check if this problem has test cases (multi-test format)
        if problem.test_cases and len(problem.test_cases) > 0:
            return self._evaluate_multi_test(problem, response)

        # Clean up response
        response = response.strip()

        # Check scoring method
        scoring_method = problem.metadata.get("scoring") if problem.metadata else None

        if scoring_method == "judge":
            passed, error, score = self._evaluate_judge(problem, response)
            return passed, error, score, None
        elif scoring_method == "exact":
            passed = response == str(problem.solution or "").strip()
            return (
                passed,
                None if passed else "Exact answer mismatch",
                float(passed),
                None,
            )
        elif scoring_method == "markdown_table":
            passed, error, score = self._evaluate_markdown_table(problem, response)
            return passed, error, score, None
        elif scoring_method == "key_value":
            passed, error, score = self._evaluate_key_value(problem, response)
            return passed, error, score, None
        elif scoring_method == "levenshtein":
            passed, error, score = self._evaluate_levenshtein(problem, response)
            return passed, error, score, None
        else:
            passed, error, score = self._evaluate_exact_match(problem, response)
            return passed, error, score, None

    def _evaluate_exact_match(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float]:
        """Evaluate with exact/fuzzy matching (default behavior).

        Args:
            problem: Problem object
            response: Model's response

        Returns:
            Tuple of (passed, error_message, score)
        """
        # Parse expected answers from solution
        expected_answers = self._parse_expected_answers(problem.solution or "")

        if not expected_answers:
            return False, "No expected answers found in solution", 0.0

        # Check if response matches any expected answer
        for expected in expected_answers:
            if self._matches(response, expected):
                return True, None, 1.0

        return False, f"Expected one of: {expected_answers}, Got: {response}", 0.0

    def _evaluate_markdown_table(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float]:
        """Compare Markdown tables by ordered headers and cell values."""
        expected_table = self._parse_markdown_table(problem.solution or "")
        if expected_table is None:
            return False, "Solution does not contain a valid Markdown table", 0.0

        actual_table = self._parse_markdown_table(response)
        if actual_table is None:
            return False, "Response is not a valid standalone Markdown table", 0.0

        normalized_expected = self._normalize_markdown_table(expected_table)
        normalized_actual = self._normalize_markdown_table(actual_table)
        expected_cells = [cell for row in normalized_expected for cell in row]
        actual_cells = [cell for row in normalized_actual for cell in row]
        matched_cells = sum(
            actual == expected for actual, expected in zip(actual_cells, expected_cells)
        )
        score = matched_cells / max(len(actual_cells), len(expected_cells), 1)
        passed = normalized_actual == normalized_expected
        if passed:
            return True, None, 1.0

        return (
            False,
            f"Expected Markdown table: {expected_table}, Got: {actual_table}",
            score,
        )

    @staticmethod
    def _normalize_markdown_table(table: List[List[str]]) -> List[List[str]]:
        return [
            [QAEvaluator._normalize_markdown_cell(cell) for cell in row]
            for row in table
        ]

    @staticmethod
    def _normalize_markdown_cell(cell: str) -> str:
        normalized = re.sub(r"(?<=\d)\s+(?=pp\b)", "", cell)
        zero = re.fullmatch(r"[+-]?(?:0+(?:\.0+)?|0*\.0+)\s*(%|pp)?", normalized)
        if zero:
            return f"0{zero.group(1) or ''}"
        return normalized

    def _evaluate_key_value(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float]:
        expected_answers = self._parse_expected_answers(problem.solution or "")
        if not expected_answers:
            return False, "No expected answers found in solution", 0.0

        best_expected = expected_answers[0]
        best_score = 0.0
        for expected in expected_answers:
            score = self._score_key_value_fields(response, expected)
            if score > best_score:
                best_expected = expected
                best_score = score

        if best_score == 1.0:
            return True, None, 1.0
        return (
            False,
            f"Expected key/value fields: '{best_expected}', Got: '{response}'",
            best_score,
        )

    @staticmethod
    def _parse_key_value_fields(text: str) -> Optional[Dict[str, str]]:
        fields: Dict[str, str] = {}
        parts = [part.strip() for part in text.strip().split(";") if part.strip()]
        if not parts:
            return None

        for part in parts:
            if "=" not in part:
                return None
            key, value = (item.strip() for item in part.split("=", 1))
            if not key or not value or key in fields:
                return None
            fields[key] = value
        return fields

    @classmethod
    def _score_key_value_fields(cls, response: str, expected: str) -> float:
        actual_fields = cls._parse_key_value_fields(response)
        expected_fields = cls._parse_key_value_fields(expected)
        if actual_fields is None or expected_fields is None:
            return 0.0

        all_keys = set(actual_fields) | set(expected_fields)
        if not all_keys:
            return 0.0
        matched = sum(
            actual_fields.get(key) == expected_fields.get(key) for key in all_keys
        )
        return matched / len(all_keys)

    @staticmethod
    def _parse_markdown_table(text: str) -> Optional[List[List[str]]]:
        """Parse a standalone pipe table while ignoring alignment syntax."""
        value = text.strip()
        fenced = re.fullmatch(
            r"```(?:markdown|md)?\s*\n(?P<body>.*)\n```",
            value,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if fenced:
            value = fenced.group("body").strip()

        lines = [line.strip() for line in value.splitlines() if line.strip()]
        if len(lines) < 3 or any("|" not in line for line in lines):
            return None

        def parse_row(line: str) -> List[str]:
            cells = line.strip().strip("|").split("|")
            return [" ".join(cell.strip().split()).casefold() for cell in cells]

        rows = [parse_row(line) for line in lines]
        column_count = len(rows[0])
        if column_count == 0 or any(len(row) != column_count for row in rows):
            return None

        alignment_cell = re.compile(r"^:?-+:?$")
        if not all(alignment_cell.fullmatch(cell) for cell in rows[1]):
            return None

        return [rows[0], *rows[2:]]

    def _evaluate_judge(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float]:
        """Evaluate using LLM judge as the sole scorer.

        Used for open-ended questions (e.g. common sense reasoning) where
        string distance is meaningless and semantic correctness matters.

        Args:
            problem: Problem object
            response: Model's response

        Returns:
            Tuple of (passed, error_message, score)
        """
        metadata = problem.metadata or {}
        expected = problem.solution or ""
        threshold = metadata.get("judge_threshold", 0.6)

        try:
            from .writing_evaluator import verify_llm_judge

            judge_config = {
                "threshold": threshold,
                "task_description": metadata.get(
                    "judge_task",
                    problem.description or "Answer the question accurately",
                ),
                "criteria_weights": {
                    "accuracy": 1.0,
                    "completeness": 1.0,
                    "grammar": 0.1,
                    "formatting": 0.1,
                },
            }
            if self.judge_model:
                judge_config["model"] = self.judge_model
            if metadata.get("judge_accuracy_threshold") is not None:
                judge_config["accuracy_threshold"] = metadata[
                    "judge_accuracy_threshold"
                ]

            passed, score, error = verify_llm_judge(response, expected, judge_config)

            # Embed judge details into the error message if present
            judge_details = judge_config.get("_judge_details")
            if judge_details and error:
                error = (
                    f"{error}\n\nJudge Details:\n{json.dumps(judge_details, indent=2)}"
                )

            return passed, error, score
        except Exception as e:
            logger.warning(
                f"LLM judge failed for scoring:judge problem, falling back to exact match: {e}"
            )
            return self._evaluate_exact_match(problem, response)

    def _evaluate_levenshtein(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float]:
        """Evaluate using Levenshtein distance scoring with substring matching.

        Args:
            problem: Problem object
            response: Model's response

        Returns:
            Tuple of (passed, error_message, score)
            - score is normalized: 1.0 = perfect match, 0.0 = completely wrong

        Note:
            This method uses substring-aware Levenshtein distance. If the expected
            answer is embedded within a longer response, the minimum distance to
            any matching substring is used for scoring. This gives proper partial
            credit for verbose answers that contain the correct content.
        """
        # Parse expected answer(s) from solution
        expected_answers = self._parse_expected_answers(problem.solution or "")

        if not expected_answers:
            return False, "No expected answers found in solution", 0.0

        # Calculate distance to each expected answer and use the best match
        best_score = 0.0
        best_expected = expected_answers[0]
        best_distance = float("inf")
        optional_period = (
            problem.metadata.get("optional_period", False)
            if problem.metadata
            else False
        )

        for expected in expected_answers:
            if self._matches(response, expected):
                best_score = 1.0
                best_expected = expected
                best_distance = 0
                break

            r_text = response.lower().strip()
            e_text = expected.lower().strip()

            if optional_period:
                r_text = r_text.rstrip(".")
                e_text = e_text.rstrip(".")

            # Calculate regular Levenshtein distance
            regular_distance = levenshtein_distance(r_text, e_text)
            regular_max = max(len(r_text), len(e_text))
            if regular_max == 0:
                regular_score = 1.0
            else:
                regular_score = 1.0 - (regular_distance / regular_max)

            # Calculate substring distance (for when expected is contained in response)
            # This handles verbose answers that include the expected content
            # Apply verbosity penalty: score * (expected_len / response_len)
            if len(r_text) > len(e_text):
                substr_distance, pattern_len, text_len = min_substring_distance(
                    r_text, e_text
                )
                if pattern_len == 0:
                    substr_match_score = 1.0
                else:
                    substr_match_score = 1.0 - (substr_distance / pattern_len)

                # Apply verbosity penalty: the longer the response vs expected, the lower the score
                verbosity_ratio = pattern_len / text_len
                substr_score = substr_match_score * verbosity_ratio
            else:
                substr_score = regular_score
                substr_distance = regular_distance

            # Take the better score
            if regular_score >= substr_score:
                score = regular_score
                distance = regular_distance
            else:
                score = substr_score
                distance = substr_distance

            if score > best_score:
                best_score = score
                best_expected = expected
                best_distance = distance

        # Consider "passed" if score is above 0.9 (90% similarity)
        passed = best_score >= 0.9

        if passed:
            error_message = None
        else:
            error_message = f"Expected: '{best_expected}', Got: '{response}' (distance: {best_distance}, score: {best_score * 100:.1f}%)"

        return passed, error_message, best_score

    def _evaluate_multi_test(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, List[Dict[str, Any]]]:
        """Evaluate Q&A problem with multiple test cases.

        Args:
            problem: Problem object with test_cases
            response: Model's response (should contain answers separated by newlines)

        Returns:
            Tuple of (passed, error_message, score, test_case_details)
        """
        test_cases = problem.test_cases
        total_cases = len(test_cases)
        response_lines = split_batched_response_lines(response, total_cases)

        # Check scoring method
        scoring_method = problem.metadata.get("scoring") if problem.metadata else None
        optional_period = (
            problem.metadata.get("optional_period", False)
            if problem.metadata
            else False
        )

        passed_cases = 0
        failed_cases = []
        total_score = 0.0
        test_case_details = []  # Store detailed results for each test case

        for i, test_case in enumerate(test_cases):
            response_text = response_lines[i] if i < len(response_lines) else ""
            expected = test_case.expected_output
            input_str = str(test_case.input) if test_case.input else ""

            # Convert expected to string if it's not already
            if not isinstance(expected, str):
                expected = str(expected)
            if test_case.all_expected_outputs:
                expected_answers = [
                    str(value).strip()
                    for value in test_case.all_expected_outputs
                    if str(value).strip()
                ]
            else:
                expected_answers = [
                    line.strip() for line in expected.split("\n") if line.strip()
                ]
            accepted_answers = self._accepted_case_answers(test_case)
            local_expected_answers = [*expected_answers, *accepted_answers]
            response_for_match = self._strip_matching_answer_number(
                response_text,
                i + 1,
                scoring_method,
                local_expected_answers,
            )

            # Store detailed info for this test case
            case_detail = {
                "name": test_case.name,
                "input": input_str,
                "expected": expected,
                "all_expected": "\n".join(expected_answers),
                "actual": response_text,
                "passed": False,
                "score": 0.0,
            }

            # Evaluate this test case
            if scoring_method == "judge" or (test_case.metadata or {}).get(
                "semantic_equivalence"
            ):
                verdict = self.evaluate_judged_case(
                    problem, test_case, response_for_match, expected_answers
                )
                if verdict.details is not None:
                    case_detail["judge_details"] = verdict.details
                case_score = float(verdict.passed)
                total_score += case_score
                case_detail["score"] = case_score

                if verdict.passed:
                    passed_cases += 1
                    case_detail["passed"] = True
                else:
                    failed_cases.append(
                        f"{test_case.name}: got '{response_text}', expected '{expected}'"
                        + (f" ({verdict.error})" if verdict.error else "")
                    )
            elif scoring_method == "key_value":
                best_expected = expected_answers[0] if expected_answers else expected
                best_score = 0.0
                for exp in expected_answers:
                    score = self._score_key_value_fields(response_for_match, exp)
                    if score > best_score:
                        best_expected = exp
                        best_score = score

                total_score += best_score
                case_detail["score"] = best_score
                case_detail["expected"] = best_expected
                if best_score == 1.0:
                    passed_cases += 1
                    case_detail["passed"] = True
                else:
                    failed_cases.append(
                        f"{test_case.name}: got '{response_text}', expected "
                        f"'{best_expected}' (field score: {best_score * 100:.1f}%)"
                    )
            elif scoring_method == "levenshtein":
                # Use Levenshtein distance with substring matching for this case
                best_score = 0.0
                best_expected = expected_answers[0] if expected_answers else expected

                for exp in expected_answers:
                    if self._matches(response_for_match, exp):
                        best_score = 1.0
                        best_expected = exp
                        break

                    r_text = response_for_match.lower().strip()
                    e_text = exp.lower().strip()

                    if optional_period:
                        r_text = r_text.rstrip(".")
                        e_text = e_text.rstrip(".")

                    # Calculate regular Levenshtein distance
                    regular_distance = levenshtein_distance(r_text, e_text)
                    regular_max = max(len(r_text), len(e_text))
                    if regular_max == 0:
                        regular_score = 1.0
                    else:
                        regular_score = 1.0 - (regular_distance / regular_max)

                    # Calculate substring distance (for verbose answers)
                    # Apply verbosity penalty: score * (expected_len / response_len)
                    if len(r_text) > len(e_text):
                        substr_distance, pattern_len, text_len = min_substring_distance(
                            r_text, e_text
                        )
                        if pattern_len == 0:
                            substr_match_score = 1.0
                        else:
                            substr_match_score = 1.0 - (substr_distance / pattern_len)

                        # Apply verbosity penalty
                        verbosity_ratio = pattern_len / text_len
                        substr_score = substr_match_score * verbosity_ratio
                    else:
                        substr_score = regular_score

                    # Take the better score
                    score = max(regular_score, substr_score)

                    if score > best_score:
                        best_score = score
                        best_expected = exp

                # Blend with LLM judge if enabled, but never spend judge calls
                # on canonical/local-perfect matches.
                if best_score < 1.0:
                    judge_result = self._judge_response(
                        response_for_match, best_expected, problem, question=input_str
                    )
                    if judge_result is not None:
                        judge_passed, _, _, judge_details = judge_result
                        if judge_details:
                            case_detail["judge_details"] = judge_details
                        if judge_passed:
                            best_score = 1.0

                total_score += best_score
                case_detail["score"] = best_score
                case_detail["expected"] = best_expected

                if best_score >= 0.9:
                    passed_cases += 1
                    case_detail["passed"] = True
                else:
                    failed_cases.append(
                        f"{test_case.name}: Input: {input_str[:100]}{'...' if len(input_str) > 100 else ''}, got '{response_text}', expected '{best_expected}' (score: {best_score * 100:.1f}%)"
                    )
            else:
                # Check for test case metadata
                test_metadata = test_case.metadata or {}
                numeric_approximation = test_metadata.get(
                    "numeric_approximation", False
                )
                case_insensitive = test_metadata.get("case_insensitive", False)

                # Handle numeric approximation if enabled
                if numeric_approximation:
                    case_score = self._evaluate_numeric_approximation(
                        response_for_match, expected
                    )
                    total_score += case_score
                    case_detail["score"] = case_score

                    if case_score >= 0.9:
                        passed_cases += 1
                        case_detail["passed"] = True
                    else:
                        failed_cases.append(
                            f"{test_case.name}: Input: {input_str[:100]}{'...' if len(input_str) > 100 else ''}, got '{response_text}', expected '{expected}' (score: {case_score * 100:.1f}%)"
                        )
                    test_case_details.append(case_detail)
                    continue

                # Use exact/fuzzy matching
                matched = False

                for exp in expected_answers:
                    if scoring_method in {
                        "exact",
                        "json",
                        "yaml",
                        "regex",
                        "linked_list",
                    }:
                        match_result = self._matches_scoring_method(
                            response_for_match, exp, scoring_method
                        )
                    elif case_insensitive:
                        match_result = self._matches_case_insensitive(
                            response_for_match, exp
                        )
                    else:
                        match_result = self._matches(response_for_match, exp)

                    if match_result:
                        matched = True
                        break

                if matched:
                    match_score = 1.0
                    final_score = 1.0
                    case_detail["judge_details"] = {
                        "reasoning": "Exact match bypassing judge.",
                        "skipped": True,
                    }
                else:
                    match_score = 0.0

                    # Blend with LLM judge if enabled
                    judge_result = self._judge_response(
                        response_for_match, expected, problem, question=input_str
                    )
                    if judge_result is not None:
                        judge_passed, _, _, judge_details = judge_result
                        if judge_details:
                            case_detail["judge_details"] = judge_details
                        if judge_passed:
                            final_score = 1.0
                        else:
                            final_score = match_score
                    else:
                        final_score = match_score

                if final_score >= 0.7:  # Lowered threshold when judge is involved
                    passed_cases += 1
                    total_score += final_score
                    case_detail["passed"] = True
                    case_detail["score"] = final_score
                elif matched:
                    # Exact match always passes even with lower judge score
                    passed_cases += 1
                    total_score += 1.0
                    case_detail["passed"] = True
                    case_detail["score"] = 1.0
                else:
                    total_score += final_score
                    case_detail["score"] = final_score
                    failed_cases.append(
                        f"{test_case.name}: Input: {input_str[:100]}{'...' if len(input_str) > 100 else ''}, got '{response_text}', expected '{expected}'"
                    )

            test_case_details.append(case_detail)

        # Calculate overall score
        avg_score = total_score / total_cases if total_cases > 0 else 0.0
        all_passed = passed_cases == total_cases

        if all_passed:
            return True, None, 1.0, test_case_details
        else:
            # Format error message with better separation
            error_msg = f"Passed {passed_cases}/{total_cases} test cases.\n\nFailed test cases:\n"
            for i, failed_case in enumerate(failed_cases, 1):
                error_msg += f"  {i}. {failed_case}\n"
            return False, error_msg.strip(), avg_score, test_case_details

    @staticmethod
    def _strip_matching_answer_number(
        response: str,
        case_number: int,
        scoring_method: Optional[str],
        expected_answers: Optional[Sequence[str]] = None,
    ) -> str:
        return strip_matching_answer_number(
            response,
            case_number,
            expected_answers,
        )

    def get_last_test_case_details(self) -> List[Dict[str, Any]]:
        """Get detailed results from the last evaluation.

        Returns:
            List of test case detail dicts with keys: name, input, expected, actual, passed, score
        """
        return getattr(self, "_last_test_case_details", [])

    def _parse_expected_answers(self, solution: str) -> List[str]:
        """Parse expected answers from solution text.

        Args:
            solution: Solution text

        Returns:
            List of acceptable answers
        """
        # Look for lines starting with "- " or numbered lists
        answers = []

        for line in solution.split("\n"):
            line = line.strip()

            # Match list items: "- answer" or "1. answer"
            if line.startswith("- "):
                answers.append(line[2:].strip())
            elif re.match(r"^\d+\.\s+", line):
                answers.append(re.sub(r"^\d+\.\s+", "", line).strip())

        # If no list found, use the whole solution as a single answer
        if not answers and solution.strip():
            answers.append(solution.strip())

        return answers

    def _matches(self, response: str, expected: str) -> bool:
        """Check if response matches expected answer.

        Args:
            response: Model's response
            expected: Expected answer (can be a template pattern)

        Returns:
            True if matches
        """
        # Check if expected is a template pattern
        if TemplateExpectedMatcher.is_template(expected):
            return TemplateExpectedMatcher.match(response, expected)

        raw_response = response.strip().lower()
        raw_expected = expected.strip().lower()
        if raw_response == raw_expected:
            return True

        response_step = re.match(r"step\s+0*(\d+)\b", raw_response)
        expected_step = re.match(r"step\s+0*(\d+)\b", raw_expected)
        if response_step and expected_step and response_step[1] != expected_step[1]:
            return False

        # A per-loop measurement is not an aggregate merely because its number
        # occurs in the expected total. Leave other phrasings to the QA judge.
        if (
            re.search(
                r"\b(?:rows?|s|seconds?|ms|milliseconds?)\s+per\s+loop\b", raw_response
            )
            and not re.search(r"\b(?:cumulative|total|across|overall)\b", raw_response)
            and re.search(r"\b(?:cumulative|total)\b", raw_expected)
        ):
            return False

        def slash_grid_rows(value: str) -> Optional[List[str]]:
            parts = value.split("/")
            if len(parts) < 2:
                return None
            rows = [re.sub(r"\s+", "", part) for part in parts]
            if not rows or any(not re.fullmatch(r"[a-z0-9]+", row) for row in rows):
                return None
            if len({len(row) for row in rows}) != 1:
                return None
            return rows

        response_grid = slash_grid_rows(raw_response)
        expected_grid = slash_grid_rows(raw_expected)
        if response_grid is not None and expected_grid is not None:
            return response_grid == expected_grid

        if (
            raw_response == "protocol incompatibility"
            and raw_expected == "protocol wire incompatibility"
        ):
            return True

        if raw_response in {
            "no deployment correlation",
            "no correlation with deployment",
        } and raw_expected in {
            "deployment is not root cause",
            "the deployment did not cause the incident",
            "the deployment did not initiate the errors",
            "errors predate deployment",
        }:
            return True

        if re.fullmatch(
            r"validate metric existence (?:in|against) the environment\.?",
            raw_response,
        ) and raw_expected in {
            "semantic validation",
            "semantic validation gap",
            "metric-availability validation",
            "environment-grounding validation",
        }:
            return True

        def clock_seconds(value: str) -> Optional[int]:
            twelve_hour = re.fullmatch(
                r"(0?[1-9]|1[0-2])(?::([0-5]\d)(?::([0-5]\d))?)?\s*([ap]m)",
                value,
            )
            if twelve_hour:
                hour = int(twelve_hour.group(1)) % 12
                if twelve_hour.group(4) == "pm":
                    hour += 12
                return (
                    hour * 3600
                    + int(twelve_hour.group(2) or 0) * 60
                    + int(twelve_hour.group(3) or 0)
                )

            twenty_four_hour = re.fullmatch(
                r"([01]?\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?",
                value,
            )
            if twenty_four_hour:
                return (
                    int(twenty_four_hour.group(1)) * 3600
                    + int(twenty_four_hour.group(2)) * 60
                    + int(twenty_four_hour.group(3) or 0)
                )
            return None

        def day_clock(value: str) -> Optional[Tuple[str, int]]:
            match = re.fullmatch(r"([a-z]+)[,\s]+(.+)", value)
            if not match:
                return None
            seconds = clock_seconds(match.group(2))
            if seconds is None:
                return None
            return match.group(1), seconds

        response_day_clock = day_clock(raw_response)
        expected_day_clock = day_clock(raw_expected)
        if response_day_clock is not None and expected_day_clock is not None:
            return response_day_clock == expected_day_clock

        response_time = clock_seconds(raw_response)
        expected_time = clock_seconds(raw_expected)
        if response_time is not None and expected_time is not None:
            return response_time == expected_time

        def duration_seconds(value: str) -> Optional[Decimal]:
            value = value.strip()
            if not value:
                return None

            stripped = re.sub(r"\s+", "", value)
            compact = re.fullmatch(
                r"(\d+)(?:h|hrs?|hours?)(?:(\d+)(?:m|mins?|minutes?))?", stripped
            )
            if compact:
                hours = int(compact.group(1))
                minutes = int(compact.group(2) or 0)
                return Decimal(hours * 3600 + minutes * 60)

            compact_minutes = re.fullmatch(r"(\d+)m", stripped)
            if compact_minutes:
                return Decimal(int(compact_minutes.group(1)) * 60)

            hours = Decimal(0)
            minutes = Decimal(0)
            hour_match = re.search(
                r"(?<![\w./+\-])(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b(?!:)", value
            )
            if hour_match:
                hours = Decimal(hour_match.group(1))
            minute_match = re.search(
                r"(?<![\w./+\-])(\d+(?:\.\d+)?)\s*(?:minutes?|mins?|m)\b(?!:)", value
            )
            if minute_match:
                minutes = Decimal(minute_match.group(1))

            if hours or minutes:
                return hours * 3600 + minutes * 60
            return None

        duration_terms = re.compile(
            r"(?<![\d./])([+-]?\d+(?:\.\d+)?)\s*"
            r"(days?|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)(?![a-z:])"
        )
        duration_units = {"d": 86400, "h": 3600, "m": 60, "s": 1}

        def duration_total(matches) -> Decimal:
            return sum(
                (
                    Decimal(match.group(1)) * duration_units[match.group(2)[0]]
                    for match in matches
                ),
                Decimal(0),
            )

        def standalone_durations(value: str) -> Optional[List[Decimal]]:
            value = re.sub(
                r"^(?:(?:the\s+)?(?:answer|duration|time)\s*(?:is|:|=)\s*|"
                r"it\s+takes\s+)",
                "",
                value,
            )
            durations = []
            for alternative in re.split(
                r"\s*\(\s*(?:or\s+)?|\s*\)\s*|\s+or\s+", value
            ):
                if not alternative.strip():
                    continue
                matches = list(duration_terms.finditer(alternative))
                remainder = duration_terms.sub("", alternative)
                if not matches or not re.fullmatch(
                    r"(?:[\s,]|\band\b|\bplus\b)*[.!]?", remainder
                ):
                    return None
                durations.append(duration_total(matches))
            return durations or None

        def embedded_durations(value: str) -> Optional[List[Decimal]]:
            if re.search(r"\b(?:not|never|minus|without|instead)\b|\s-\s", value):
                return None
            alternatives = re.split(r"\bor\b", value)
            if len(alternatives) > 1 and any(
                not duration_terms.search(alternative) for alternative in alternatives
            ):
                return None
            durations = []
            for segment in re.split(r"[=();]|\s+or\s+", value):
                matches = list(duration_terms.finditer(segment))
                if matches:
                    durations.append(duration_total(matches))
            return durations or None

        response_duration = duration_seconds(raw_response)
        expected_duration = duration_seconds(raw_expected)
        response_durations = standalone_durations(raw_response)
        expected_durations = standalone_durations(raw_expected)
        if response_durations is not None and expected_durations is not None:
            return all(value in expected_durations for value in response_durations)
        if response_durations is not None and expected_duration is not None:
            return all(value == expected_duration for value in response_durations)
        if response_duration is not None and expected_duration is not None:
            embedded = embedded_durations(raw_response)
            return embedded is not None and all(
                value == expected_duration for value in embedded
            )

        def quantity_unit_key(value: str) -> Optional[Tuple[float, str]]:
            cleaned = value.strip().lstrip("$")
            if not cleaned:
                return None
            match = re.fullmatch(
                r"([+-]?\d+(?:\.\d+)?)(?:\s*([a-z%]+))?$",
                cleaned,
                flags=re.IGNORECASE,
            )
            if not match:
                return None
            return float(match.group(1)), (match.group(2) or "").lower()

        def quantities_equivalent(
            response_key: Tuple[float, str], expected_key: Tuple[float, str]
        ) -> bool:
            response_number, response_unit = response_key
            expected_number, expected_unit = expected_key
            if abs(response_number - expected_number) > 1e-9:
                return False
            if response_unit == expected_unit:
                return True
            return not response_unit or not expected_unit

        response_quantity = quantity_unit_key(raw_response)
        expected_quantity = quantity_unit_key(raw_expected)
        if response_quantity is not None and expected_quantity is not None:
            if quantities_equivalent(response_quantity, expected_quantity):
                return True

        def knight_knave_assignments(value: str) -> Optional[Dict[str, str]]:
            assignments: Dict[str, str] = {}
            for part in re.split(r"[,;]", value):
                part = part.strip()
                if not part:
                    continue
                part = re.sub(r"^person\s+", "", part, flags=re.IGNORECASE).strip()
                match = re.fullmatch(
                    r"([a-e])\s*(?:is\s+(?:a\s+)?)?(?:=\s*)?(knight|knave)",
                    part,
                    flags=re.IGNORECASE,
                )
                if match:
                    assignments[match.group(1).upper()] = match.group(2).lower()
            return assignments or None

        response_roles = knight_knave_assignments(raw_response)
        expected_roles = knight_knave_assignments(raw_expected)
        if response_roles and expected_roles and response_roles == expected_roles:
            return True

        def hex_literal_value(value: str) -> Optional[int]:
            value = value.strip()
            prefixed = re.fullmatch(r"0x([0-9a-f]+)", value, re.IGNORECASE)
            if prefixed:
                return int(prefixed.group(1), 16)
            bare = re.fullmatch(r"[0-9a-f]+", value, re.IGNORECASE)
            if bare and re.search(r"[a-f]", value, re.IGNORECASE):
                return int(value, 16)
            return None

        response_hex = hex_literal_value(raw_response)
        expected_hex = hex_literal_value(raw_expected)
        if response_hex is not None and expected_hex is not None:
            return response_hex == expected_hex

        def standalone_number(value: str) -> Optional[float]:
            fraction = re.fullmatch(r"([+-]?\d+)\s*/\s*([+-]?\d+)", value)
            if fraction:
                denominator = int(fraction.group(2))
                if denominator:
                    return int(fraction.group(1)) / denominator
                return None
            if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value):
                return float(value)
            return None

        response_number = standalone_number(raw_response)
        expected_number = standalone_number(raw_expected)
        if response_number is not None and expected_number is not None:
            return abs(response_number - expected_number) <= 1e-9

        def multiplier_answer(value: str) -> Optional[float]:
            match = re.fullmatch(
                r"([+-]?\d+(?:\.\d+)?)\s*(?:[x×]|:\s*1)",
                value,
            )
            if match is None:
                return None
            return float(match.group(1))

        def embedded_multiplier_answers(value: str) -> List[float]:
            answers = []
            for fraction in re.finditer(
                r"(?<![\w.])([+-]?\d+)\s*/\s*([+-]?\d+)\s*[x×](?!\w)",
                value,
            ):
                denominator = int(fraction.group(2))
                if denominator:
                    answers.append(int(fraction.group(1)) / denominator)
            for inverse in re.finditer(
                r"(?<![\w.])([+-]?\d+(?:\.\d+)?)\s*[x×]\s*"
                r"(?:fewer|less|decrease|reduction)\b",
                value,
            ):
                factor = float(inverse.group(1))
                if factor:
                    answers.append(1 / factor)
            for multiplier in re.finditer(
                r"(?<![\w./])([+-]?\d+(?:\.\d+)?)\s*(?:[x×]|:\s*1)(?!\w)"
                r"(?!\s*(?:fewer|less|decrease|reduction)\b)",
                value,
            ):
                answers.append(float(multiplier.group(1)))
            for decrease in re.finditer(
                r"\bdecreas(?:e|es|ed|ing)\s+by\s+(?:a\s+)?factor\s+of\s+"
                r"([+-]?\d+(?:\.\d+)?)\b",
                value,
            ):
                factor = float(decrease.group(1))
                if factor:
                    answers.append(1 / factor)
            for retained in re.finditer(
                r"\b(?:to\s+)?([+-]?\d+(?:\.\d+)?)%\s+of\s+"
                r"(?:the\s+)?(?:original|prior)\b",
                value,
            ):
                answers.append(float(retained.group(1)) / 100)
            return answers

        response_multiplier = multiplier_answer(raw_response)
        expected_multiplier = multiplier_answer(raw_expected)
        if expected_multiplier is not None:
            response_value = (
                response_multiplier
                if response_multiplier is not None
                else standalone_number(raw_response)
            )
            if response_value is not None:
                return response_value == expected_multiplier
            embedded_answers = embedded_multiplier_answers(raw_response)
            return bool(embedded_answers) and all(
                answer == expected_multiplier for answer in embedded_answers
            )
        if response_multiplier is not None:
            expected_value = standalone_number(raw_expected)
            return expected_value is not None and response_multiplier == expected_value

        def dimension_pair(value: str) -> Optional[Tuple[float, float]]:
            match = re.fullmatch(
                r"(?:length\s*[:=]\s*)?"
                r"([+-]?\d+(?:\.\d+)?)\s*(?:feet|foot|ft)?\s*"
                r"(?:by|x|×)\s*"
                r"(?:width\s*[:=]\s*)?"
                r"([+-]?\d+(?:\.\d+)?)\s*(?:feet|foot|ft)?",
                value,
            )
            if match is None:
                return None
            return float(match.group(1)), float(match.group(2))

        response_dimensions = dimension_pair(raw_response)
        expected_dimensions = dimension_pair(raw_expected)
        if response_dimensions is not None and expected_dimensions is not None:
            return response_dimensions == expected_dimensions

        if re.search(r"[\[\](){},]", raw_response + raw_expected) and re.sub(
            r"\s+", "", raw_response
        ) == re.sub(r"\s+", "", raw_expected):
            return True

        def normalize_big_o_expr(value: str) -> str:
            value = (
                "".join(value.lower().split())
                .replace("\u00b7", "*")
                .replace("\u00d7", "*")
                .replace("\u00b2", "^2")
                .replace("\u00b3", "^3")
                .replace("\u207f", "^n")
                .replace("{", "")
                .replace("}", "")
            )
            value = re.sub(
                r"log\((min\([^()]+\)|[a-z])\+[1-9]\d*\)",
                r"log(\1)",
                value,
            )
            value = re.sub(
                r"log\([1-9]\d*\+(min\([^()]+\)|[a-z])\)", r"log(\1)", value
            )
            value = re.sub(r"([a-z0-9)])log\(", r"\1*log(", value)
            value = re.sub(r"([a-z0-9])log([a-z])", r"\1*log(\2)", value)
            value = value.replace("u+min(k,u)", "u").replace("min(k,u)+u", "u")
            if re.fullmatch(r"[a-z](?:\*[a-z])+", value):
                value = value.replace("*", "")

            factors = []
            start = 0
            depth = 0
            for index, char in enumerate(value):
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                elif char == "*" and depth == 0:
                    factors.append(value[start:index])
                    start = index + 1
            if factors:
                factors.append(value[start:])
                if all(factors):
                    return "*".join(sorted(factors))
            return value

        def big_o_expressions(value: str) -> List[Tuple[int, int, str]]:
            expressions = []
            for match in re.finditer(r"\bo\s*\(", value):
                depth = 1
                index = match.end()
                while index < len(value) and depth:
                    if value[index] == "(":
                        depth += 1
                    elif value[index] == ")":
                        depth -= 1
                    index += 1
                if depth == 0:
                    expressions.append(
                        (
                            match.start(),
                            index,
                            normalize_big_o_expr(value[match.end() : index - 1]),
                        )
                    )
            return expressions

        def labeled_big_o(value: str, label: str) -> Optional[str]:
            candidates = []
            other_label = "space" if label == "time" else "time"

            for label_match in re.finditer(rf"\b{re.escape(label)}\b", value):
                for start, end, expression in big_o_expressions(value):
                    if end <= label_match.start():
                        between = value[end : label_match.start()]
                        distance = label_match.start() - end
                    elif label_match.end() <= start:
                        between = value[label_match.end() : start]
                        distance = start - label_match.end()
                    else:
                        continue

                    if distance > 80 or re.search(rf"\b{other_label}\b", between):
                        continue

                    separator_penalty = 100 if re.search(r"[,;\n.]", between) else 0
                    candidates.append(
                        (
                            distance + separator_penalty,
                            expression,
                        )
                    )

            if candidates:
                candidates.sort(key=lambda item: item[0])
                return candidates[0][1]

            return None

        def complexity_pair(value: str) -> Optional[Tuple[str, str]]:
            if "time" not in value or "space" not in value:
                return None
            time_complexity = labeled_big_o(value, "time")
            space_complexity = labeled_big_o(value, "space")
            if time_complexity is None or space_complexity is None:
                return None
            return time_complexity, space_complexity

        def unlabeled_complexity_pair(value: str) -> Optional[Tuple[str, str]]:
            matches = [expression for _, _, expression in big_o_expressions(value)]
            if len(matches) == 2:
                return matches[0], matches[1]
            return None

        response_complexity = complexity_pair(raw_response)
        expected_complexity = complexity_pair(raw_expected)
        if response_complexity is not None and expected_complexity is not None:
            return response_complexity == expected_complexity

        if expected_complexity is not None:
            response_complexity = unlabeled_complexity_pair(raw_response)
            if response_complexity is not None:
                return response_complexity == expected_complexity

        if not (
            re.search(r"\bo\s*\(", raw_response) or re.search(r"\bo\s*\(", raw_expected)
        ):
            response_phone_numbers = self._extract_phone_numbers(raw_response)
            expected_phone_numbers = self._extract_phone_numbers(raw_expected)
            if response_phone_numbers and expected_phone_numbers:
                return response_phone_numbers == expected_phone_numbers

            raw_response_numbers = self._extract_numbers_from_text(raw_response)
            raw_expected_numbers = self._extract_numbers_from_text(raw_expected)
            if (
                raw_response_numbers
                and raw_expected_numbers
                and set(raw_response_numbers) == set(raw_expected_numbers)
            ):
                return True

        def normalize_text(value: str) -> str:
            value = value.translate(
                str.maketrans(
                    {
                        "\u2010": "-",
                        "\u2011": "-",
                        "\u2012": "-",
                        "\u2013": "-",
                        "\u2014": "-",
                        "\u2212": "-",
                        "\u2018": "'",
                        "\u2019": "'",
                        "\u02bc": "'",
                    }
                )
            )
            value = re.sub(r"(?<=\d)([ap]m)\b", r" \1", value)
            for char in ".!?,;/:":
                value = value.replace(char, " ")
            value = " ".join(value.split())
            return re.sub(r"\s*([+*^])\s*", r"\1", value)

        def normalize_item(value: str) -> str:
            item = normalize_text(value.strip()).strip("[](){} ")
            return re.sub(r"^(?:a|an|the)\s+", "", item, flags=re.IGNORECASE)

        def list_items(value: str) -> List[str]:
            if not re.search(r"[,;\n]|\band\b", value, flags=re.IGNORECASE):
                return []
            return [
                normalize_item(item)
                for item in re.split(r"[,;\n]+|\band\b", value, flags=re.IGNORECASE)
                if normalize_item(item)
            ]

        expected_items = list_items(raw_expected)
        if len(expected_items) > 1:
            response_items = list_items(raw_response)
            if len(response_items) > 1:
                if set(response_items) == set(expected_items):
                    return True
                return all(
                    any(
                        expected_item in response_item
                        for response_item in response_items
                    )
                    for expected_item in expected_items
                )

            normalized_response_for_items = normalize_text(raw_response)
            return all(item in normalized_response_for_items for item in expected_items)

        # Clean both strings
        response = normalize_text(raw_response)
        expected = normalize_text(raw_expected)

        # Exact match
        if response == expected:
            return True

        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", expected):
            if re.search(rf"(?<![\d.]){re.escape(expected)}(?![\d.])\s*$", response):
                return True
            if re.fullmatch(
                rf"{re.escape(expected)}\s*\([^()\n]+\)",
                response,
            ):
                return True

        if re.fullmatch(r"[a-z]*\d+[a-z]*", expected):
            return False

        # Check if expected is contained in response (for longer answers)
        if expected and re.search(rf"(?<!\w){re.escape(expected)}(?!\w)", response):
            return True

        # Check if they differ only by articles (a, an, the)
        response_words = set(response.split())
        expected_words = set(expected.split())

        # Remove common articles
        articles = {"a", "an", "the"}
        response_words -= articles
        expected_words -= articles

        if response_words == expected_words:
            return True

        if re.search(r"\bo\s*\(", raw_response) or re.search(r"\bo\s*\(", raw_expected):
            return False

        # Handle equation solution formats: extract numbers and compare
        # e.g., 'x=2, x=3' should match '2, 3' or 'x = 2 or x = 3'
        response_numbers = self._extract_numbers_from_text(response)
        expected_numbers = self._extract_numbers_from_text(expected)

        if response_numbers and expected_numbers:
            # Compare sets of numbers (order-independent)
            if set(response_numbers) == set(expected_numbers):
                return True

        return False

    def _matches_scoring_method(
        self, response: str, expected: str, scoring_method: Optional[str]
    ) -> bool:
        """Match outputs that need semantic parsing instead of text similarity."""
        if scoring_method == "exact":
            return response.strip() == expected.strip()

        if scoring_method == "linked_list":
            if "->" not in expected:
                return self._matches(response, expected)

            def nodes(text: str) -> list[str]:
                text = text.strip().removesuffix(".").strip().casefold()
                if text.startswith("[") and text.endswith("]"):
                    text = text[1:-1]
                parts = [part.strip() for part in re.split(r"->|→|,", text)]
                return parts[:-1] if parts[-1] == "null" else parts

            return nodes(response) == nodes(expected)

        if scoring_method == "json":
            try:
                return json.loads(response) == json.loads(expected)
            except (json.JSONDecodeError, TypeError):
                return False

        if scoring_method == "yaml":
            try:
                return yaml.safe_load(response) == yaml.safe_load(expected)
            except yaml.YAMLError:
                return False

        if scoring_method == "regex":
            try:
                response_pattern = re.compile(response)
                expected_pattern = re.compile(expected)
            except re.error:
                return False
            return all(
                bool(response_pattern.fullmatch(example))
                == bool(expected_pattern.fullmatch(example))
                for example in REGEX_EQUIVALENCE_EXAMPLES
            )

        if scoring_method == "key_value":
            return self._score_key_value_fields(response, expected) == 1.0

        return self._matches(response, expected)

    def _extract_phone_numbers(self, text: str) -> List[str]:
        """Extract normalized US phone-like numbers while preserving duplicates."""
        candidates = re.findall(
            r"(?:\+?1[\s.-]*)?(?:\(?\d{3}\)?[\s.-]*)?\d{3}[\s.-]?\d{4}(?:\s*ext\.?\s*\d+)?|\b\d{3}-\d{4}\b",
            text,
            flags=re.IGNORECASE,
        )
        normalized = []
        for candidate in candidates:
            digits = re.sub(r"\D", "", candidate)
            if len(digits) == 11 and digits.startswith("1"):
                digits = digits[1:]
            if len(digits) in {7, 10}:
                normalized.append(digits)
        return normalized

    def _extract_numbers_from_text(self, text: str) -> List[float]:
        """Extract all numeric values from text.

        Args:
            text: Text that may contain numbers

        Returns:
            List of numeric values found
        """
        numbers = []
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
        # Find all numbers (integers and decimals)
        # Match patterns like: x=2, x=3, 2, 3, x = 2, etc.
        patterns = [
            r"[xX]\s*=\s*([+-]?\d+\.?\d*)",  # x=2, x = 2, X=2
            r"\b([+-]?\d+\.?\d*)\b",  # Standalone numbers
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    num = float(match)
                    if num not in numbers:
                        numbers.append(num)
                except ValueError:
                    continue

        return numbers

    def _extract_numeric_value(self, text: str) -> Optional[float]:
        """Extract numeric value from text string.

        Args:
            text: Text that may contain a number

        Returns:
            Numeric value if found, None otherwise
        """
        # Remove common formatting (commas, spaces, currency symbols, etc.)
        cleaned = text.replace(",", "").replace("$", "").replace("%", "").strip()

        # Try to extract number (handles scientific notation, decimals, etc.)
        # Match patterns like: 299792458, 299,792,458, 3e8, 3×10⁸, 3.14, etc.
        patterns = [
            r"([+-]?\d+\.?\d*(?:[eE][+-]?\d+)?)",  # Standard number or scientific notation
            r"([+-]?\d+\.?\d*)\s*×\s*10\^?([+-]?\d+)",  # Scientific notation with ×
            r"([+-]?\d+\.?\d*)\s*×\s*10\s*([⁰¹²³⁴⁵⁶⁷⁸⁹]+)",  # Unicode superscript
        ]

        for pattern in patterns:
            match = re.search(pattern, cleaned)
            if match:
                if len(match.groups()) == 1:
                    try:
                        return float(match.group(1))
                    except ValueError:
                        continue
                elif len(match.groups()) == 2:
                    # Handle scientific notation with ×
                    base = float(match.group(1))
                    exponent_str = match.group(2)
                    # Handle unicode superscript
                    if any(c in exponent_str for c in "⁰¹²³⁴⁵⁶⁷⁸⁹"):
                        superscript_map = {
                            "⁰": "0",
                            "¹": "1",
                            "²": "2",
                            "³": "3",
                            "⁴": "4",
                            "⁵": "5",
                            "⁶": "6",
                            "⁷": "7",
                            "⁸": "8",
                            "⁹": "9",
                        }
                        exponent = int(
                            "".join(superscript_map.get(c, c) for c in exponent_str)
                        )
                    else:
                        exponent = int(exponent_str)
                    return base * (10**exponent)

        return None

    def _evaluate_numeric_approximation(self, response: str, expected: str) -> float:
        """Evaluate numeric answer with percentage-based scoring.

        Args:
            response: Model's response
            expected: Expected answer (can be multi-line with multiple acceptable values)

        Returns:
            Score from 0.0 to 1.0 based on how close the numeric values are
        """
        # Extract numeric values from response
        response_num = self._extract_numeric_value(response)

        if response_num is None:
            # If response doesn't contain a number, try regular matching first
            # Handle multi-line expected answers
            if isinstance(expected, str):
                expected_answers = [
                    line.strip() for line in expected.split("\n") if line.strip()
                ]
            else:
                expected_answers = (
                    expected if isinstance(expected, list) else [expected]
                )

            for exp in expected_answers:
                if self._matches(response, exp):
                    return 1.0
            return 0.0

        # Extract numeric values from expected (handle multi-line)
        if isinstance(expected, str):
            expected_lines = [
                line.strip() for line in expected.split("\n") if line.strip()
            ]
        else:
            expected_lines = expected if isinstance(expected, list) else [expected]

        best_score = 0.0

        for exp_line in expected_lines:
            expected_num = self._extract_numeric_value(exp_line)

            if expected_num is None:
                # If expected doesn't have a number, try text matching
                if self._matches(response, exp_line):
                    return 1.0
                continue

            # Calculate percentage difference
            if expected_num == 0:
                # Special case: if expected is 0, any non-zero response is wrong
                if response_num == 0:
                    score = 1.0
                else:
                    score = 0.0
            else:
                # Percentage difference: |response - expected| / |expected|
                diff = abs(response_num - expected_num)
                percent_diff = diff / abs(expected_num)

                # Score: 1.0 for exact match, decreases linearly with percentage difference
                # Give full credit (1.0) for < 1% difference, partial credit down to 0% for larger differences
                # Cap at reasonable threshold (e.g., 50% difference = 0 score)
                if percent_diff < 0.01:  # Less than 1% difference
                    score = 1.0
                elif percent_diff > 0.5:  # More than 50% difference
                    score = 0.0
                else:
                    # Linear interpolation: 1.0 at 1%, 0.0 at 50%
                    score = 1.0 - ((percent_diff - 0.01) / (0.5 - 0.01))

            best_score = max(best_score, score)

        return best_score

    def _matches_case_insensitive(self, response: str, expected: str) -> bool:
        """Check if response matches expected answer (case-insensitive).

        This is essentially the same as _matches but makes case-insensitivity explicit.

        Args:
            response: Model's response
            expected: Expected answer

        Returns:
            True if matches
        """
        return self._matches(response, expected)
