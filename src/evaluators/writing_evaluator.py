"""Writing evaluator with composable verifier system for testing text transformation capabilities."""

import os
import re
import json
import logging
from typing import Tuple, Optional, List, Dict, Any, Callable
from ..llm_client import OpenRouterClient
from ..problem_loader import Problem
from .answer_parsing import split_batched_response_lines, strip_matching_answer_number

logger = logging.getLogger(__name__)


# Type alias for verifier functions
# Verifiers take (response, expected, config) and return (passed, score, error_message)
VerifierFunc = Callable[[str, str, Dict[str, Any]], Tuple[bool, float, Optional[str]]]


class VerifierRegistry:
    """Registry for composable verifiers."""

    _verifiers: Dict[str, VerifierFunc] = {}

    @classmethod
    def register(cls, name: str) -> Callable[[VerifierFunc], VerifierFunc]:
        """Decorator to register a verifier function.

        Args:
            name: Name of the verifier

        Returns:
            Decorator function
        """

        def decorator(func: VerifierFunc) -> VerifierFunc:
            cls._verifiers[name] = func
            return func

        return decorator

    @classmethod
    def get(cls, name: str) -> Optional[VerifierFunc]:
        """Get a verifier by name.

        Args:
            name: Verifier name

        Returns:
            Verifier function or None
        """
        return cls._verifiers.get(name)

    @classmethod
    def list_verifiers(cls) -> List[str]:
        """List all registered verifiers.

        Returns:
            List of verifier names
        """
        return list(cls._verifiers.keys())


# ============================================================================
# SEGMENT VERIFIERS - For text segmentation tasks (like video cuts)
# ============================================================================


@VerifierRegistry.register("segment_count")
def verify_segment_count(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify that the response has the expected number of segments.

    Config options:
        - delimiter: str - The delimiter to split on (default: "~~~ cut ~~~")
        - count: int - Expected number of segments
        - min_count: int - Minimum number of segments (alternative to exact count)
        - max_count: int - Maximum number of segments (alternative to exact count)
    """
    delimiter = config.get("delimiter", "~~~ cut ~~~")
    expected_count = config.get("count")
    min_count = config.get("min_count")
    max_count = config.get("max_count")

    segments = response.split(delimiter)
    actual_count = len(segments)

    if expected_count is not None:
        if actual_count == expected_count:
            return True, 1.0, None
        else:
            return False, 0.0, f"Expected {expected_count} segments, got {actual_count}"

    if min_count is not None and actual_count < min_count:
        return False, 0.0, f"Expected at least {min_count} segments, got {actual_count}"

    if max_count is not None and actual_count > max_count:
        return False, 0.0, f"Expected at most {max_count} segments, got {actual_count}"

    return True, 1.0, None


@VerifierRegistry.register("segment_size_ratio")
def verify_segment_size_ratio(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify that segments follow a size ratio pattern.

    Config options:
        - delimiter: str - The delimiter to split on (default: "~~~ cut ~~~")
        - pattern: str - Size pattern like "small-large-large-small" or "ascending" or "descending"
        - ratios: list - Explicit ratio list like [1, 2, 2, 1] (relative sizes)
        - tolerance: float - How much deviation is allowed (default: 0.3 = 30%)
    """
    delimiter = config.get("delimiter", "~~~ cut ~~~")
    pattern = config.get("pattern", "")
    ratios = config.get("ratios", [])
    tolerance = config.get("tolerance", 0.3)

    segments = [s.strip() for s in response.split(delimiter)]
    segment_sizes = [len(s) for s in segments]

    if not segment_sizes:
        return False, 0.0, "No segments found"

    # Handle named patterns
    if pattern == "bookend-small":
        # First and last should be smaller than middle segments
        if len(segments) < 3:
            return False, 0.0, "Need at least 3 segments for bookend-small pattern"

        first_size = segment_sizes[0]
        last_size = segment_sizes[-1]
        middle_sizes = segment_sizes[1:-1]
        avg_middle = sum(middle_sizes) / len(middle_sizes) if middle_sizes else 0

        first_ok = first_size < avg_middle * (1 + tolerance)
        last_ok = last_size < avg_middle * (1 + tolerance)
        middle_bigger = all(
            m > first_size * (1 - tolerance) for m in middle_sizes
        ) and all(m > last_size * (1 - tolerance) for m in middle_sizes)

        if first_ok and last_ok and middle_bigger:
            return True, 1.0, None
        else:
            errors = []
            if not first_ok:
                errors.append(
                    f"first segment too large ({first_size} chars vs avg middle {avg_middle:.0f})"
                )
            if not last_ok:
                errors.append(
                    f"last segment too large ({last_size} chars vs avg middle {avg_middle:.0f})"
                )
            if not middle_bigger:
                errors.append("middle segments not larger than bookends")
            return False, 0.5, f"Bookend pattern not satisfied: {'; '.join(errors)}"

    elif pattern == "ascending":
        for i in range(len(segment_sizes) - 1):
            if segment_sizes[i] > segment_sizes[i + 1] * (1 + tolerance):
                return (
                    False,
                    0.5,
                    f"Segment {i + 1} is larger than segment {i + 2} (not ascending)",
                )
        return True, 1.0, None

    elif pattern == "descending":
        for i in range(len(segment_sizes) - 1):
            if segment_sizes[i] < segment_sizes[i + 1] * (1 - tolerance):
                return (
                    False,
                    0.5,
                    f"Segment {i + 1} is smaller than segment {i + 2} (not descending)",
                )
        return True, 1.0, None

    # Handle explicit ratios
    if ratios:
        if len(ratios) != len(segment_sizes):
            return (
                False,
                0.0,
                f"Expected {len(ratios)} segments, got {len(segment_sizes)}",
            )

        # Normalize both to compare ratios
        ratio_sum = sum(ratios)
        size_sum = sum(segment_sizes)

        if size_sum == 0:
            return False, 0.0, "All segments are empty"

        expected_proportions = [r / ratio_sum for r in ratios]
        actual_proportions = [s / size_sum for s in segment_sizes]

        score = 1.0
        errors = []
        for i, (exp, act) in enumerate(zip(expected_proportions, actual_proportions)):
            diff = abs(exp - act)
            if diff > tolerance:
                score -= diff
                errors.append(
                    f"Segment {i + 1}: expected {exp * 100:.0f}%, got {act * 100:.0f}%"
                )

        score = max(0.0, score)
        if errors:
            return score >= 0.7, score, "; ".join(errors)
        return True, 1.0, None

    return True, 1.0, None


@VerifierRegistry.register("content_preserved")
def verify_content_preserved(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify that the original content is preserved (minus allowed transformations).

    Config options:
        - delimiter: str - Delimiter to remove before comparison (default: "~~~ cut ~~~")
        - ignore_whitespace: bool - Ignore whitespace differences (default: True)
        - ignore_case: bool - Ignore case differences (default: False)
        - source_field: str - Which field contains source text: "expected" or "input" (default: "expected")
    """
    delimiter = config.get("delimiter", "~~~ cut ~~~")
    ignore_whitespace = config.get("ignore_whitespace", True)
    ignore_case = config.get("ignore_case", False)

    # Remove delimiters to get the content
    cleaned_response = response.replace(delimiter, " ")
    cleaned_expected = expected.replace(delimiter, " ")

    if ignore_whitespace:
        cleaned_response = " ".join(cleaned_response.split())
        cleaned_expected = " ".join(cleaned_expected.split())

    if ignore_case:
        cleaned_response = cleaned_response.lower()
        cleaned_expected = cleaned_expected.lower()

    if cleaned_response == cleaned_expected:
        return True, 1.0, None

    # Calculate similarity score
    from difflib import SequenceMatcher

    ratio = SequenceMatcher(None, cleaned_response, cleaned_expected).ratio()

    if ratio >= 0.95:
        return True, ratio, None
    elif ratio >= 0.8:
        return (
            False,
            ratio,
            f"Content partially preserved ({ratio * 100:.0f}% similarity)",
        )
    else:
        return (
            False,
            ratio,
            f"Content significantly altered ({ratio * 100:.0f}% similarity)",
        )


# ============================================================================
# TEXT FORMATTING VERIFIERS - For capitalization, punctuation, etc.
# ============================================================================


@VerifierRegistry.register("capitalization")
def verify_capitalization(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify proper capitalization rules.

    Config options:
        - rules: list - Which rules to check: ["sentence_start", "proper_nouns", "i_pronoun", "all_caps", "title_case"]
        - check_against_expected: bool - Compare against expected output (default: True)
    """
    rules = config.get("rules", ["sentence_start", "i_pronoun"])
    check_against_expected = config.get("check_against_expected", True)

    errors = []
    score = 1.0

    if check_against_expected:
        # Compare response capitalization to expected
        response_words = response.split()
        expected_words = expected.split()

        if len(response_words) != len(expected_words):
            # Different number of words - fall back to content comparison
            pass
        else:
            mismatches = 0
            for r_word, e_word in zip(response_words, expected_words):
                # Check if capitalization matches
                if r_word.lower() == e_word.lower() and r_word != e_word:
                    mismatches += 1

            if mismatches > 0:
                score = max(0.0, 1.0 - (mismatches / len(expected_words)))
                errors.append(f"{mismatches} word(s) have incorrect capitalization")

    # Check specific rules
    if "sentence_start" in rules:
        sentences = re.split(r"[.!?]+\s*", response)
        for sent in sentences:
            sent = sent.strip()
            if sent and sent[0].isalpha() and not sent[0].isupper():
                errors.append(f"Sentence should start with capital: '{sent[:20]}...'")
                score -= 0.1

    if "i_pronoun" in rules:
        # Check that standalone "i" is capitalized
        if re.search(r"\bi\b", response):
            errors.append("Lowercase 'i' pronoun should be 'I'")
            score -= 0.1

    score = max(0.0, score)

    if errors:
        return score >= 0.9, score, "; ".join(errors)
    return True, 1.0, None


@VerifierRegistry.register("punctuation")
def verify_punctuation(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify punctuation rules.

    Config options:
        - check_commas: bool - Check comma placement (default: True)
        - check_periods: bool - Check period placement (default: True)
        - check_against_expected: bool - Compare against expected output (default: True)
    """
    check_commas = config.get("check_commas", True)
    check_periods = config.get("check_periods", True)
    check_against_expected = config.get("check_against_expected", True)

    errors = []
    score = 1.0

    if check_against_expected:
        # Count punctuation differences
        response_commas = response.count(",")
        expected_commas = expected.count(",")
        response_periods = response.count(".")
        expected_periods = expected.count(".")

        if check_commas and response_commas != expected_commas:
            diff = abs(response_commas - expected_commas)
            penalty = min(0.3, diff * 0.05)
            score -= penalty
            errors.append(f"Expected {expected_commas} commas, got {response_commas}")

        if check_periods and response_periods != expected_periods:
            diff = abs(response_periods - expected_periods)
            penalty = min(0.3, diff * 0.05)
            score -= penalty
            errors.append(
                f"Expected {expected_periods} periods, got {response_periods}"
            )

    score = max(0.0, score)

    if errors:
        return score >= 0.9, score, "; ".join(errors)
    return True, 1.0, None


@VerifierRegistry.register("exact_match")
def verify_exact_match(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify exact string match.

    Config options:
        - ignore_whitespace: bool - Normalize whitespace before comparison (default: True)
        - ignore_case: bool - Case-insensitive comparison (default: False)
        - strip: bool - Strip leading/trailing whitespace (default: True)
    """
    ignore_whitespace = config.get("ignore_whitespace", True)
    ignore_case = config.get("ignore_case", False)
    strip = config.get("strip", True)

    r = response
    e = expected

    if strip:
        r = r.strip()
        e = e.strip()

    if ignore_whitespace:
        r = " ".join(r.split())
        e = " ".join(e.split())

    if ignore_case:
        r = r.lower()
        e = e.lower()

    if r == e:
        return True, 1.0, None

    # Calculate similarity for partial credit
    from difflib import SequenceMatcher

    ratio = SequenceMatcher(None, r, e).ratio()

    return (
        False,
        ratio,
        f"Response does not match expected (similarity: {ratio * 100:.0f}%)",
    )


@VerifierRegistry.register("forbidden_strings")
def verify_forbidden_strings(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify that the response does not contain specific strings/letters (case-insensitive)."""
    forbidden = config.get("forbidden", [])
    response_lower = response.lower()
    for f in forbidden:
        if f.lower() in response_lower:
            return False, 0.0, f"Found forbidden string/letter: '{f}'"
    return True, 1.0, None


@VerifierRegistry.register("word_count")
def verify_word_count(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify exact word count."""
    words = [w for w in re.split(r"\s+", response.strip()) if w]
    expected_count = config.get("count")
    if len(words) != expected_count:
        return False, 0.0, f"Expected {expected_count} words but got {len(words)} words"
    return True, 1.0, None


@VerifierRegistry.register("levenshtein")
def verify_levenshtein(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify using Levenshtein distance scoring.

    Config options:
        - threshold: float - Minimum similarity for passing (default: 0.9)
        - ignore_case: bool - Case-insensitive comparison (default: True)
    """
    threshold = config.get("threshold", 0.9)
    ignore_case = config.get("ignore_case", True)

    r = response.strip()
    e = expected.strip()

    if ignore_case:
        r = r.lower()
        e = e.lower()

    # Calculate Levenshtein distance
    def levenshtein_distance(s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return levenshtein_distance(s2, s1)
        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    distance = levenshtein_distance(r, e)
    max_length = max(len(r), len(e))

    if max_length == 0:
        score = 1.0
    else:
        score = 1.0 - (distance / max_length)

    passed = score >= threshold

    if passed:
        return True, score, None
    else:
        return (
            False,
            score,
            f"Levenshtein similarity: {score * 100:.0f}% (threshold: {threshold * 100:.0f}%)",
        )


@VerifierRegistry.register("contains_delimiter")
def verify_contains_delimiter(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Verify that the response contains required delimiters.

    Config options:
        - delimiter: str - The delimiter to look for (default: "~~~ cut ~~~")
        - min_occurrences: int - Minimum number of occurrences (default: 1)
    """
    delimiter = config.get("delimiter", "~~~ cut ~~~")
    min_occurrences = config.get("min_occurrences", 1)

    count = response.count(delimiter)

    if count >= min_occurrences:
        return True, 1.0, None
    else:
        return (
            False,
            count / min_occurrences,
            f"Expected at least {min_occurrences} delimiter(s), found {count}",
        )


# ============================================================================
# LLM JUDGE VERIFIER
# ============================================================================

# Resolve paths to prompt/config files relative to this module
_PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "prompts")


def _load_prompt_file(filename: str) -> str:
    """Load a prompt template from the prompts directory."""
    path = os.path.join(_PROMPTS_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def _load_json_file(filename: str) -> Dict[str, Any]:
    """Load a JSON config/schema from the prompts directory."""
    path = os.path.join(_PROMPTS_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_judge_config() -> Dict[str, Any]:
    """Load the judge configuration from judge_config.json.

    Returns default config if the file can't be read.
    """
    try:
        return _load_json_file("judge_config.json")
    except Exception:
        return {
            "model": "codex/gpt-6-luna:low",
            "temperature": 0.1,
            "max_tokens": 512,
            "criteria_weights": {
                "accuracy": 1.0,
                "completeness": 1.0,
                "grammar": 0.5,
                "formatting": 0.5,
            },
            "default_threshold": 0.7,
        }


def _get_judge_system_prompt() -> str:
    """Load the judge system prompt from judge_system.txt."""
    try:
        return _load_prompt_file("judge_system.txt")
    except Exception:
        return "You are an expert writing evaluator. Score the response compared to the expected output."


def _get_judge_user_template() -> str:
    """Load the judge user prompt template from judge_user.txt."""
    try:
        return _load_prompt_file("judge_user.txt")
    except Exception:
        return "Task: {task_description}\n\nExpected output:\n{expected}\n\nActual response:\n{response}"


def _get_judge_schema() -> Dict[str, Any]:
    """Load the JSON Schema for structured outputs from judge_schema.json."""
    try:
        return _load_json_file("judge_schema.json")
    except Exception:
        return {
            "name": "writing_evaluation",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "accuracy": {"type": "integer", "description": "Score 0-10"},
                    "completeness": {"type": "integer", "description": "Score 0-10"},
                    "grammar": {"type": "integer", "description": "Score 0-10"},
                    "formatting": {"type": "integer", "description": "Score 0-10"},
                    "reasoning": {"type": "string", "description": "Brief explanation"},
                },
                "required": [
                    "accuracy",
                    "completeness",
                    "grammar",
                    "formatting",
                    "reasoning",
                ],
                "additionalProperties": False,
            },
        }


def _call_judge_model(
    prompt: str,
    system_prompt: str,
    model: str,
    response_schema: Dict[str, Any],
    temperature: float = 0.1,
    max_tokens: int = 512,
    api_key: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Call the judge model through the shared provider-routed client.

    Uses response_format with json_schema to guarantee the model returns
    valid JSON matching our schema, no brittle parsing of free-form text.

    Args:
        prompt: The user prompt with task details
        system_prompt: System prompt for the judge
        model: Model identifier
        response_schema: JSON Schema dict for structured output
        temperature: Sampling temperature (default: 0.1 for consistency)
        max_tokens: Max tokens for the response
        api_key: API key override for OpenRouter-routed models

    Returns:
        Parsed JSON response dict or None on failure
    """
    models = [model]
    if model == "codex/gpt-6-luna:low":
        models.append("openrouter/openai/gpt-6-luna:low")

    for judge_model in models:
        try:
            client = OpenRouterClient(
                api_key=api_key,
                model=judge_model,
                timeout=120,
                max_retries=3,
                initial_backoff=1.0,
                max_backoff=5.0,
            )
            content = client.complete(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={
                    "type": "json_schema",
                    "json_schema": response_schema,
                },
            )
            result = json.loads(content)
            if not isinstance(result, dict):
                raise ValueError("LLM judge returned non-object JSON")
            result["_judge_model"] = judge_model
            return result
        except Exception as e:
            logger.warning("LLM judge call failed for %s: %s", judge_model, e)
    return None


@VerifierRegistry.register("llm_judge")
def verify_llm_judge(
    response: str, expected: str, config: Dict[str, Any]
) -> Tuple[bool, float, Optional[str]]:
    """Use an LLM to judge writing quality by comparing response to expected output.

    All configuration (model, prompts, schema) is loaded from files under
    src/evaluators/prompts/. Per-problem overrides via config dict:

        - model: str - Override the judge model
        - api_key: str - API key override for OpenRouter-routed models
        - system_prompt: str - Override the system prompt (else loaded from judge_system.txt)
        - threshold: float - Minimum score to pass (default: from judge_config.json)
        - criteria_weights: dict - Override weights for criteria
        - task_description: str - Description of the writing task for context
        - semantic_only: bool - Require a judge verdict after local QA checks.
    """

    # First check for a local matcher hit to bypass the judge.
    semantic_only = config.get("semantic_only", False)
    if not semantic_only and response.strip().lower() == expected.strip().lower():
        config["_judge_details"] = {
            "reasoning": "Exact match bypassing judge.",
            "skipped": True,
        }
        return True, 1.0, None

    from .qa_evaluator import QAEvaluator

    if not semantic_only and QAEvaluator()._matches(response, expected):
        config["_judge_details"] = {
            "reasoning": "Local matcher bypassing judge.",
            "skipped": True,
        }
        return True, 1.0, None

    if not response.strip():
        config["_judge_details"] = {
            "reasoning": "Empty response bypassing judge.",
            "skipped": True,
        }
        return False, 0.0, "Empty response"

    # Load defaults from files
    judge_cfg = _get_judge_config()

    model = config.get("model", judge_cfg.get("model", "codex/gpt-6-luna:low"))
    api_key = config.get("api_key")
    system_prompt = config.get("system_prompt", _get_judge_system_prompt())
    threshold = config.get("threshold", judge_cfg.get("default_threshold", 0.7))
    accuracy_threshold = config.get("accuracy_threshold", threshold)
    criteria_weights = config.get(
        "criteria_weights",
        judge_cfg.get(
            "criteria_weights",
            {
                "accuracy": 1.0,
                "completeness": 1.0,
                "grammar": 0.5,
                "formatting": 0.5,
            },
        ),
    )
    task_description = config.get("task_description", "")
    temperature = judge_cfg.get("temperature", 0.1)
    max_tokens = judge_cfg.get("max_tokens", 512)

    # Build the user prompt from template
    user_template = _get_judge_user_template()
    judge_prompt = user_template.format(
        task_description=task_description or "Evaluate writing quality",
        expected=expected,
        response=response,
    )

    # Load structured output schema
    response_schema = _get_judge_schema()

    # Call the judge with structured outputs
    result = _call_judge_model(
        prompt=judge_prompt,
        system_prompt=system_prompt,
        model=model,
        response_schema=response_schema,
        temperature=temperature,
        max_tokens=max_tokens,
        api_key=api_key,
    )

    if result is None:
        if semantic_only:
            return False, 0.0, "LLM judge unavailable"
        # Judge failed — fall back to basic text similarity
        from difflib import SequenceMatcher

        ratio = SequenceMatcher(
            None, response.strip().lower(), expected.strip().lower()
        ).ratio()
        return (
            ratio >= threshold,
            ratio,
            "LLM judge unavailable, used text similarity fallback",
        )

    # Calculate weighted score from criteria
    total_weighted = 0.0
    total_weight = 0.0
    details = []

    for criterion, weight in criteria_weights.items():
        raw_score = result.get(criterion, 5)
        try:
            raw_score = float(raw_score)
        except (ValueError, TypeError):
            raw_score = 5.0
        normalized = raw_score / 10.0
        total_weighted += normalized * weight
        total_weight += weight
        details.append(f"{criterion}={raw_score:.0f}/10")

    final_score = total_weighted / total_weight if total_weight > 0 else 0.0
    try:
        accuracy_score = float(result.get("accuracy", 5)) / 10.0
    except (ValueError, TypeError):
        accuracy_score = 0.5
    reasoning = result.get("reasoning", "")

    detail_str = ", ".join(details)
    if reasoning:
        detail_str += f" | {reasoning}"

    accuracy_passed = accuracy_threshold is None or accuracy_score >= float(
        accuracy_threshold
    )
    passed = final_score >= threshold and accuracy_passed

    config["_judge_details"] = {
        "model": result.get("_judge_model", model),
        "prompt": judge_prompt,
        "response": result,
        "detail_str": detail_str,
    }

    if passed:
        return True, final_score, None
    elif not accuracy_passed:
        return (
            False,
            final_score,
            f"LLM judge accuracy {accuracy_score * 100:.0f}% < {float(accuracy_threshold) * 100:.0f}% threshold ({detail_str})",
        )
    else:
        return (
            False,
            final_score,
            f"LLM judge score {final_score * 100:.0f}% < {threshold * 100:.0f}% threshold ({detail_str})",
        )


# ============================================================================
# WRITING EVALUATOR
# ============================================================================


class WritingEvaluator:
    """Evaluates writing problems using composable verifiers.

    Supports LLM-as-judge evaluation via the 'llm_judge' verifier for open-ended
    writing tasks. By default, writing problems without explicit verifiers use
    both levenshtein similarity AND llm_judge for comprehensive evaluation.
    """

    # Default verifiers applied when a writing problem has no explicit verifiers
    DEFAULT_VERIFIERS = [
        {
            "name": "levenshtein",
            "weight": 0.3,
            "options": {"threshold": 0.85, "ignore_case": True},
        },
        {"name": "llm_judge", "weight": 0.7, "options": {"threshold": 0.6}},
    ]

    def __init__(self, judge_model: Optional[str] = None):
        """Initialize writing evaluator.

        Args:
            judge_model: Override the default judge model for LLM-as-judge evaluation.
                         Defaults to model from judge_config.json.
        """
        self.judge_model = judge_model or _get_judge_config().get(
            "model", "codex/gpt-6-luna:low"
        )

    def _judge_response_direct(
        self,
        response: str,
        expected: str,
        problem: Problem,
        question: Optional[str] = None,
    ) -> Optional[Tuple[bool, float, Optional[str], Optional[Dict[str, Any]]]]:
        """Run LLM judge on a response. This method provides parity with QAEvaluator for runner.py.

        Returns:
            Tuple of (passed, score, error_message, judge_details) or None if fails
        """
        try:
            metadata = problem.metadata or {}
            task_description = metadata.get(
                "judge_task", problem.description or "Evaluate writing quality"
            )
            if question:
                task_description += f"\n\nSpecific question:\n{question}"

            judge_config = {
                "threshold": metadata.get("judge_threshold", 0.6),
                "task_description": task_description,
                "criteria_weights": {
                    "accuracy": 1.0,
                    "completeness": 1.0,
                    "grammar": 0.5,
                    "formatting": 0.5,
                },
            }
            if self.judge_model:
                judge_config["model"] = self.judge_model

            passed, score, error = verify_llm_judge(response, expected, judge_config)
            details = judge_config.get("_judge_details") or {
                "reasoning": error or "LLM Judge evaluation completed",
                "skipped": False,
            }
            return passed, score, error, details
        except Exception as e:
            logger.warning(f"LLM judge call failed in Writing evaluator (direct): {e}")
            return None

    def get_system_prompt(self, problem: Optional[Problem] = None) -> str:
        """Get the system prompt for writing problems.

        Args:
            problem: Optional problem to customize prompt

        Returns:
            System prompt string
        """
        # Check for custom system prompt in metadata
        if problem and problem.metadata:
            custom_prompt = problem.metadata.get("system_prompt")
            if custom_prompt:
                return custom_prompt

        # Default prompt based on task type
        if problem and problem.metadata:
            task_type = problem.metadata.get("task_type", "")

            if task_type == "video_cuts":
                return """You are a skilled editor preparing text for video narration.

TASK: Split the given text into segments for video, using the delimiter "~~~ cut ~~~" between segments.

RULES:
- The first and last segments should be shorter (good for intro/outro)
- Middle segments should be longer (main content)
- Preserve all original text - only add the delimiters
- Do not add any other commentary or explanation
- Output ONLY the segmented text"""

            elif task_type == "text_formatting":
                return """You are a text editor fixing formatting issues.

TASK: Fix all formatting issues in the given text, including:
- Proper capitalization (sentence starts, proper nouns, "I" pronoun)
- Missing or incorrect punctuation (commas, periods)

RULES:
- Only fix formatting issues, do not change the content
- Output ONLY the corrected text without explanations"""

        return """You are a writing assistant. Follow the instructions carefully and output only the requested result without explanations."""

    def evaluate(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, Optional[List[Dict[str, Any]]]]:
        """Evaluate a writing response using configured verifiers.

        Args:
            problem: Problem object
            response: Model's response

        Returns:
            Tuple of (passed, error_message, score, test_case_details)
        """
        # Handle test cases if present
        if problem.test_cases and len(problem.test_cases) > 0:
            return self._evaluate_multi_test(problem, response)

        # Get verifiers from metadata
        verifiers_config = []
        if problem.metadata:
            verifiers_config = problem.metadata.get("verifiers", [])

        if not verifiers_config:
            # Default to levenshtein + llm_judge for comprehensive writing evaluation
            verifiers_config = self.DEFAULT_VERIFIERS

        # Get expected output
        expected = problem.solution or ""

        # Run all verifiers and combine results
        all_errors = []
        total_score = 0.0
        weights_sum = 0.0
        all_passed = True

        for v_config in verifiers_config:
            v_name = v_config.get("name")
            v_weight = v_config.get("weight", 1.0)
            v_options = v_config.get("options", {})

            verifier = VerifierRegistry.get(v_name)
            if not verifier:
                all_errors.append(f"Unknown verifier: {v_name}")
                continue

            # Inject judge model override into llm_judge options
            if v_name == "llm_judge" and self.judge_model:
                v_options = {
                    **v_options,
                    "model": v_options.get("model", self.judge_model),
                }

            passed, score, error = verifier(response, expected, v_options)

            total_score += score * v_weight
            weights_sum += v_weight

            if not passed:
                all_passed = False
                if error:
                    all_errors.append(f"[{v_name}] {error}")

        # Calculate final score
        final_score = total_score / weights_sum if weights_sum > 0 else 0.0

        if all_passed:
            return True, None, final_score, None
        else:
            return False, "; ".join(all_errors), final_score, None

    def _evaluate_multi_test(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, List[Dict[str, Any]]]:
        """Evaluate writing problem with multiple test cases.

        Args:
            problem: Problem object with test_cases
            response: Model's response (should contain answers separated by newlines)

        Returns:
            Tuple of (passed, error_message, score, test_case_details)
        """
        test_cases = problem.test_cases
        total_cases = len(test_cases)
        response_lines = split_batched_response_lines(response, total_cases)

        # Get verifiers from metadata
        verifiers_config = []
        if problem.metadata:
            verifiers_config = problem.metadata.get("verifiers", [])

        if not verifiers_config:
            verifiers_config = self.DEFAULT_VERIFIERS

        passed_cases = 0
        failed_cases = []
        total_score = 0.0
        test_case_details = []  # Store detailed results

        for i, test_case in enumerate(test_cases):
            response_text = response_lines[i] if i < len(response_lines) else ""
            expected = test_case.expected_output

            if not isinstance(expected, str):
                expected = str(expected)
            expected_options = [
                line.strip() for line in expected.split("\n") if line.strip()
            ]
            if not expected_options:
                expected_options = [expected]
            response_text = strip_matching_answer_number(
                response_text,
                i + 1,
                expected_options,
            )

            exact_option = next(
                (
                    option
                    for option in expected_options
                    if response_text.strip().lower() == option.strip().lower()
                ),
                None,
            )

            if exact_option is not None:
                case_passed = True
                case_score = 1.0
                case_errors = []
                best_expected = exact_option
            else:
                best_score = -1.0
                best_passed = False
                best_errors = []
                best_expected = expected_options[0]

                for expected_option in expected_options:
                    option_passed = True
                    option_score = 0.0
                    option_errors = []
                    weights_sum = 0.0

                    for v_config in verifiers_config:
                        v_name = v_config.get("name")
                        v_weight = v_config.get("weight", 1.0)
                        v_options = v_config.get("options", {})

                        verifier = VerifierRegistry.get(v_name)
                        if not verifier:
                            continue

                        # Inject judge model override into llm_judge options
                        if v_name == "llm_judge" and self.judge_model:
                            v_options = {
                                **v_options,
                                "model": v_options.get("model", self.judge_model),
                            }

                        passed, score, error = verifier(
                            response_text, expected_option, v_options
                        )

                        option_score += score * v_weight
                        weights_sum += v_weight

                        if not passed:
                            option_passed = False
                            if error:
                                option_errors.append(error)

                    option_score = (
                        option_score / weights_sum if weights_sum > 0 else 0.0
                    )
                    if option_score > best_score:
                        best_score = option_score
                        best_passed = option_passed
                        best_errors = option_errors
                        best_expected = expected_option

                case_passed = best_passed
                case_score = best_score
                case_errors = best_errors

            total_score += case_score

            input_str = str(test_case.input) if test_case.input else ""

            # Store test case detail
            case_detail = {
                "name": test_case.name,
                "input": input_str,
                "expected": best_expected,
                "actual": response_text,
                "passed": case_passed,
                "score": case_score,
            }
            test_case_details.append(case_detail)

            if case_passed:
                passed_cases += 1
            else:
                failed_cases.append(
                    f"{test_case.name}: Input: {input_str[:50]}{'...' if len(input_str) > 50 else ''}, "
                    f"got '{response_text[:50]}...', expected '{expected[:50]}...' "
                    f"({'; '.join(case_errors)})"
                )

        avg_score = total_score / total_cases if total_cases > 0 else 0.0
        all_passed = passed_cases == total_cases

        if all_passed:
            return True, None, 1.0, test_case_details
        else:
            error_msg = f"Passed {passed_cases}/{total_cases} test cases.\n\nFailed:\n"
            for fc in failed_cases:
                error_msg += f"  - {fc}\n"
            return False, error_msg.strip(), avg_score, test_case_details
