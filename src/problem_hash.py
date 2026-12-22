"""Deterministic semantic hashes for benchmark problems."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .problem_loader import Problem


PROBLEM_CONTENT_HASH_METADATA_KEY = "problem_content_hash"


def problem_content_hash(problem: Problem) -> str:
    """Hash all prompt and evaluation content while excluding weight and file path."""
    payload = {
        "name": problem.name,
        "description": problem.description,
        "type": problem.type,
        "category": problem.category,
        "problem_text": problem.problem_text,
        "solution": problem.solution,
        "test_cases": [
            {
                "name": test_case.name,
                "input": test_case.input,
                "expected_output": test_case.expected_output,
                "metadata": test_case.metadata,
                "all_expected_outputs": test_case.all_expected_outputs,
            }
            for test_case in (problem.test_cases or [])
        ],
        "function_name": problem.function_name,
        "metadata": problem.metadata,
        "compare_mode": problem.compare_mode,
        "definitions": problem.definitions,
        "input_converters": problem.input_converters,
        "output_converters": problem.output_converters,
        "tools_code": problem.tools_code,
        "bugfix_files": problem.bugfix_files,
        "bugfix_test_command": problem.bugfix_test_command,
        "query_kind": problem.query_kind,
        "expected_result": problem.expected_result,
        "world_content": _world_content(problem.world_path),
    }
    encoded = json.dumps(
        _canonicalize(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def metadata_with_problem_hash(metadata: Any, content_hash: str) -> str:
    """Merge a problem hash into result metadata without dropping evaluator details."""
    value = load_result_metadata(metadata)
    value[PROBLEM_CONTENT_HASH_METADATA_KEY] = content_hash
    return json.dumps(value, sort_keys=True)


def problem_hash_from_metadata(metadata: Any) -> str | None:
    """Read a persisted problem hash from result metadata."""
    value = load_result_metadata(metadata)
    content_hash = value.get(PROBLEM_CONTENT_HASH_METADATA_KEY)
    return content_hash if isinstance(content_hash, str) and content_hash else None


def load_result_metadata(metadata: Any) -> dict[str, Any]:
    """Decode result metadata into a mutable object."""
    if isinstance(metadata, dict):
        return dict(metadata)
    if not metadata:
        return {}
    try:
        value = json.loads(metadata)
    except (TypeError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, dict) else {}


def _world_content(world_path: str | None) -> str | None:
    if not world_path:
        return None
    path = Path(world_path)
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return f"<unreadable:{path.name}>"


def _canonicalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): _canonicalize(item)
            for key, item in sorted(value.items(), key=lambda item: str(item[0]))
        }
    if isinstance(value, (list, tuple)):
        return [_canonicalize(item) for item in value]
    if isinstance(value, (set, frozenset)):
        normalized = [_canonicalize(item) for item in value]
        return sorted(
            normalized,
            key=lambda item: json.dumps(
                item, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ),
        )
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return repr(value)
