#!/usr/bin/env -S uv run python
"""Refresh sqllogictest-style expected result blocks for Datadog query tasks."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.evaluators.datadog_query_evaluator import DatadogWorld  # noqa: E402
from src.problem_loader import ProblemLoader  # noqa: E402


EXPECTED_RESULT_RE = re.compile(
    r"\n# Expected Result\n\n```json\n.*?\n```\s*$",
    flags=re.DOTALL,
)


def expected_result_block(result) -> str:
    return f"\n# Expected Result\n\n```json\n{json.dumps(result, indent=2)}\n```\n"


def refreshed_content(path: Path, result) -> str:
    content = path.read_text(encoding="utf-8").rstrip()
    content = EXPECTED_RESULT_RE.sub("", content)
    return content + expected_result_block(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problems-dir", default="problems")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    changed = []
    loader = ProblemLoader(args.problems_dir)
    problems = [
        problem
        for problem in loader.load_all_problems()
        if problem.type == "datadog_query"
    ]
    for problem in problems:
        if not problem.file_path or not problem.world_path or not problem.solution:
            raise ValueError(f"Incomplete Datadog query task: {problem.name}")
        world = DatadogWorld.from_path(problem.world_path)
        try:
            execute = (
                world.execute_ddsql
                if problem.query_kind == "ddsql"
                else world.execute_metrics
            )
            result = execute(problem.solution)
        finally:
            world.close()
        path = Path(problem.file_path)
        content = refreshed_content(path, result)
        if content != path.read_text(encoding="utf-8"):
            changed.append(path)
            if not args.check:
                path.write_text(content, encoding="utf-8")

    if args.check and changed:
        print("Outdated expected result blocks:")
        for path in changed:
            print(path)
        raise SystemExit(1)

    action = "Checked" if args.check else "Updated"
    print(f"{action} {len(problems)} Datadog expected result block(s)")


if __name__ == "__main__":
    main()
