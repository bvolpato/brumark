import inspect
import json
import re
from collections import defaultdict, deque
from typing import Callable, Dict, Tuple

from ..problem_loader import Problem


def _parse_docstring(doc: str) -> Tuple[str, Dict[str, str]]:
    if not doc:
        return "", {}

    lines = doc.strip().split("\n")
    main_desc = []
    params = {}
    in_args = False

    for line in lines:
        stripped = line.strip()
        if stripped.lower() in ("args:", "arguments:", "parameters:"):
            in_args = True
            continue
        if stripped.lower() in (
            "returns:",
            "raises:",
            "yields:",
            "example:",
            "examples:",
        ):
            in_args = False
            continue

        if not in_args:
            main_desc.append(stripped)
        elif ":" in stripped:
            name_part, desc_part = stripped.split(":", 1)
            name = name_part.split("(")[0].strip()
            params[name] = desc_part.strip()

    return " ".join(filter(None, main_desc)).strip(), params


def tool(description: str = ""):
    """Mark a function as a tool and generate its JSON schema."""

    def decorator(func: Callable):
        sig = inspect.signature(func)
        parsed_desc, parsed_params = _parse_docstring(inspect.getdoc(func) or "")
        schema = {
            "type": "function",
            "function": {
                "name": func.__name__,
                "description": description or parsed_desc or "No description provided.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        }

        for name, param in sig.parameters.items():
            param_type = "string"
            if param.annotation is int:
                param_type = "integer"
            elif param.annotation is float:
                param_type = "number"
            elif param.annotation is bool:
                param_type = "boolean"

            schema["function"]["parameters"]["properties"][name] = {
                "type": param_type,
                "description": parsed_params.get(name, f"The {name} parameter."),
            }
            if param.default == inspect.Parameter.empty:
                schema["function"]["parameters"]["required"].append(name)

        func.__tool_schema__ = schema
        return func

    return decorator


class ToolsEvaluator:
    """Evaluate explicit submissions and problem-defined successful tool results."""

    _CALL_RE = re.compile(r"^\[Call ([^(]+)\((.*)\)\]$")
    _RESULT_RE = re.compile(r"^Tool (\S+) returned: (.*)$")
    _CASE_RE = re.compile(r"(?:^|\n)--- Test Case \d+ ---\n")

    def get_system_prompt(self, problem: Problem = None) -> str:
        return (
            "You are an AI assistant that uses tools to solve problems. "
            "Use the provided tools to interact with the environment when necessary."
        )

    def confirmed_answer(
        self,
        problem: Problem,
        tool_name: str,
        arguments: dict,
        result: str,
    ) -> str | None:
        config = (problem.metadata or {}).get("tool_success")
        if not isinstance(config, dict):
            return None
        if tool_name != config.get("tool") or str(result) != str(config.get("result")):
            return None
        argument_name = config.get("argument")
        if not argument_name or argument_name not in arguments:
            return None
        return str(arguments[argument_name])

    def evaluate(self, problem: Problem, response: str):
        if "[Call " in response and "Tool " in response:
            return self.evaluate_transcript(problem, response)

        expected = problem.expected_output or problem.solution
        if not expected:
            return False, "No expected answer defined", 0.0

        actual = response.strip()
        expected = str(expected).strip()
        passed = actual.casefold() == expected.casefold()
        return (
            passed,
            "" if passed else f"Expected '{expected}', got '{actual}'",
            float(passed),
        )

    def evaluate_transcript(self, problem: Problem, transcript: str):
        cases = [part for part in self._CASE_RE.split(transcript) if part.strip()]
        test_cases = problem.test_cases or []
        if not cases:
            cases = [transcript]

        details = []
        passed_count = 0
        for index, test_case in enumerate(test_cases):
            case_transcript = cases[index] if index < len(cases) else ""
            actual = self._answer_from_transcript(problem, case_transcript)
            expected = str(test_case.expected_output)
            passed = actual is not None and actual.casefold() == expected.casefold()
            passed_count += int(passed)
            details.append(
                {
                    "name": test_case.name or f"Test {index + 1}",
                    "input": str(test_case.input),
                    "expected": expected,
                    "actual": actual or "",
                    "passed": passed,
                    "score": float(passed),
                }
            )

        if not test_cases:
            return False, "No test cases defined", 0.0, details

        passed = passed_count == len(test_cases)
        score = passed_count / len(test_cases)
        error = "" if passed else f"Passed {passed_count}/{len(test_cases)} test cases"
        return passed, error, score, details

    def _answer_from_transcript(self, problem: Problem, transcript: str) -> str | None:
        pending = defaultdict(deque)
        submitted_answer = None
        confirmed_answer = None

        for line in transcript.splitlines():
            call = self._CALL_RE.match(line.strip())
            if call:
                try:
                    arguments = json.loads(call.group(2))
                except (json.JSONDecodeError, TypeError):
                    arguments = {}
                pending[call.group(1)].append(arguments)
                continue

            result_match = self._RESULT_RE.match(line.strip())
            if not result_match:
                continue
            tool_name, result = result_match.groups()
            arguments = pending[tool_name].popleft() if pending[tool_name] else {}
            if tool_name == "submit_answer" and not result.lower().startswith("error"):
                if "answer" in arguments:
                    submitted_answer = str(arguments["answer"])
            verified = self.confirmed_answer(problem, tool_name, arguments, result)
            if verified is not None:
                confirmed_answer = verified

        return confirmed_answer if confirmed_answer is not None else submitted_answer
