"""Shared parsing helpers for batched one-answer-per-case responses."""

import re
from typing import Sequence


ANSWER_PREFIX_PATTERN = re.compile(
    r"^\s*(?:"
    r"answer\s+(\d+)\s*[:.)]\s*|"
    r"(\d+)\s*\)\s*|"
    r"(\d+)\.\s+"
    r")",
    flags=re.IGNORECASE,
)


def split_batched_response_lines(response: str, total_cases: int) -> list[str]:
    lines = [line.strip() for line in response.strip().splitlines() if line.strip()]
    without_separators = [
        line for line in lines if not re.fullmatch(r"[-*_]{3,}", line)
    ]
    if len(lines) != total_cases and len(without_separators) == total_cases:
        lines = without_separators
    lines.extend("" for _ in range(total_cases - len(lines)))
    return lines


def strip_matching_answer_number(
    response: str,
    case_number: int,
    expected_answers: Sequence[str] | None = None,
) -> str:
    if expected_answers and any(
        ANSWER_PREFIX_PATTERN.match(expected) for expected in expected_answers
    ):
        return response
    match = ANSWER_PREFIX_PATTERN.match(response)
    if match is None:
        return response
    answer_number = int(next(group for group in match.groups() if group))
    if answer_number != case_number:
        return ""
    return response[match.end() :]
