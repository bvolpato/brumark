"""Problem loader for parsing markdown problem files."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
import ast
import shlex
from .benchmark_suite import suite_problems_dir, validate_suite


@dataclass
class TestCase:
    """Represents a test case for a problem."""

    name: str
    input: Any
    expected_output: Any  # Primary expected output (first one)
    metadata: Optional[Dict[str, Any]] = None
    all_expected_outputs: Optional[List[Any]] = (
        None  # All acceptable outputs (for problems with multiple valid answers)
    )


@dataclass
class Problem:
    """Represents a benchmark problem."""

    name: str
    description: str
    type: str  # qa, coding, analysis
    category: str
    problem_text: str
    solution: Optional[str] = None
    test_cases: Optional[List[TestCase]] = None
    function_name: Optional[str] = None  # For coding problems
    metadata: Optional[Dict[str, Any]] = None
    file_path: Optional[str] = None
    weight: float = 1.0  # Weight/points for this problem (default: 1.0)
    compare_mode: Optional[str] = (
        None  # Comparison mode: 'unordered' for any-order results
    )
    definitions: Optional[List[Dict[str, str]]] = (
        None  # Code definitions (e.g., class ListNode)
    )
    input_converters: Optional[Dict[int, str]] = (
        None  # Argument index -> converter function name
    )
    output_converters: Optional[Dict[int, str]] = (
        None  # Return value index -> converter function name
    )
    tools_code: Optional[str] = None  # Python code representing the tools environment
    bugfix_files: Optional[Dict[str, str]] = None
    bugfix_test_command: Optional[str] = None
    query_kind: Optional[str] = None
    world_path: Optional[str] = None
    expected_result: Optional[Any] = None


class ProblemLoader:
    """Loads and parses problem files from markdown."""

    FOLDER_INSTRUCTIONS_FILE = "_instructions.md"

    def __init__(
        self,
        problems_dir: str = "problems",
        suite: str = "v1",
        extra_problems_dirs: Optional[List[str | Path]] = None,
    ):
        """Initialize the problem loader.

        Args:
            problems_dir: Primary directory containing problem files
            suite: Benchmark suite (v1 or decisions_v1)
            extra_problems_dirs: Additional drop-in problem directories; later entries override by problem name
        """
        self.suite = validate_suite(suite)
        self.problems_dir = suite_problems_dir(problems_dir, suite)
        self.extra_problems_dirs = [
            Path(path).expanduser().resolve()
            for path in (extra_problems_dirs or [])
            if path
        ]

    def _scan_markdown_dir(self, directory: Path) -> List[Problem]:
        loaded: List[Problem] = []
        if not directory.exists():
            return loaded
        original_root = self.problems_dir
        self.problems_dir = directory
        try:
            for md_file in sorted(directory.rglob("*.md")):
                if self.suite == "v1" and any(
                    part in {"v2", "decisions_v1"}
                    for part in md_file.relative_to(directory).parts
                ):
                    continue
                if md_file.name == self.FOLDER_INSTRUCTIONS_FILE:
                    continue
                try:
                    loaded.append(self.load_problem(md_file))
                except Exception as e:
                    print(f"Warning: Failed to load {md_file}: {e}")
        finally:
            self.problems_dir = original_root
        return loaded

    def load_all_problems(self) -> List[Problem]:
        """Load all problems from the primary and any drop-in problem directories.

        Returns:
            List of Problem objects
        """
        if self.suite == "decisions_v1":
            from .decisions.corpus import load_decision_cases

            return [case.as_problem() for case in load_decision_cases(self.problems_dir)]

        if not self.problems_dir.exists() and not any(
            d.exists() for d in self.extra_problems_dirs
        ):
            raise FileNotFoundError(
                f"Problems directory not found: {self.problems_dir}"
            )

        by_name: Dict[str, Problem] = {}
        ordered_names: List[str] = []
        for directory in (self.problems_dir, *self.extra_problems_dirs):
            for problem in self._scan_markdown_dir(directory):
                if problem.name not in by_name:
                    ordered_names.append(problem.name)
                by_name[problem.name] = problem

        return [by_name[name] for name in ordered_names]

    def load_problem(self, file_path: Path) -> Problem:
        """Load a single problem from a markdown file.

        Args:
            file_path: Path to the markdown file

        Returns:
            Problem object
        """
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Parse front matter and content
        front_matter, body = self._parse_markdown(content)

        # Extract category from directory structure
        category = file_path.parent.name

        # Parse sections from body
        sections = self._parse_sections(body)

        test_cases = None
        function_name = None
        bugfix_files = None
        bugfix_test_command = None
        problem_text = sections.get("Problem", "")
        problem_type = front_matter.get("type")
        if problem_type in ("coding", "qa", "writing", "tools"):
            test_cases_text = sections.get("Test Cases", "")
            if test_cases_text:
                test_cases = self._parse_test_cases(
                    test_cases_text,
                    parse_values=problem_type in ("coding", "tools"),
                )
            if problem_type == "coding":
                function_name = front_matter.get("function_name")
        elif problem_type == "bugfix":
            bugfix_files = self.parse_file_blocks(sections.get("Files", ""))
            bugfix_test_command = self._parse_test_command(sections.get("Tests", ""))
            problem_text = self._build_bugfix_prompt(
                sections.get("Problem", ""), bugfix_files, bugfix_test_command
            )

        problem_text = self._prepend_folder_instructions(file_path, problem_text)
        world_path = front_matter.get("world")
        if world_path:
            world_path = str((file_path.parent / world_path).resolve())

        return Problem(
            name=front_matter.get("name", file_path.stem),
            description=front_matter.get("description", ""),
            type=front_matter["type"],
            category=category,
            problem_text=problem_text,
            solution=sections.get("Solution"),
            test_cases=test_cases,
            function_name=function_name,
            metadata=front_matter.get("metadata"),
            file_path=str(file_path),
            weight=float(front_matter.get("weight", 1.0)),  # Default weight is 1.0
            compare_mode=front_matter.get(
                "compare_mode"
            ),  # e.g., 'unordered' for any-order results
            definitions=front_matter.get("definitions"),
            input_converters=front_matter.get("input_converters"),
            output_converters=front_matter.get("output_converters"),
            tools_code=sections.get("Tools"),
            bugfix_files=bugfix_files,
            bugfix_test_command=bugfix_test_command,
            query_kind=front_matter.get("query_kind"),
            world_path=world_path,
            expected_result=self._parse_structured_section(
                sections.get("Expected Result")
            ),
        )

    @staticmethod
    def _parse_structured_section(section: Optional[str]) -> Optional[Any]:
        """Parse optional fenced JSON/YAML result data from a Markdown section."""
        if not section:
            return None
        text = section.strip()
        fenced = re.fullmatch(
            r"```(?:json|yaml|yml)?\s*\n(?P<body>.*)\n```",
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if fenced:
            text = fenced.group("body")
        return yaml.safe_load(text)

    def _prepend_folder_instructions(self, file_path: Path, prompt: str) -> str:
        """Prepend inherited folder instructions from root to closest parent."""
        try:
            relative_parent = file_path.parent.relative_to(self.problems_dir)
        except ValueError:
            return prompt

        directories = [self.problems_dir]
        current = self.problems_dir
        for part in relative_parent.parts:
            current = current / part
            directories.append(current)

        instructions = []
        for directory in directories:
            instructions_file = directory / self.FOLDER_INSTRUCTIONS_FILE
            if instructions_file.exists():
                text = instructions_file.read_text(encoding="utf-8").strip()
                if text:
                    instructions.append(text)

        if not instructions:
            return prompt

        return "\n\n".join([*instructions, "---", prompt.strip()])

    def _parse_markdown(self, content: str) -> tuple[Dict[str, Any], str]:
        """Parse YAML front matter and markdown body.

        Args:
            content: Full markdown content

        Returns:
            Tuple of (front_matter dict, body string)
        """
        # Match YAML front matter between --- markers
        pattern = r"^---\s*\n(.*?)\n---\s*\n(.*)$"
        match = re.match(pattern, content, re.DOTALL)

        if match:
            front_matter_str = match.group(1)
            body = match.group(2)
            front_matter = yaml.safe_load(front_matter_str)
            return front_matter, body
        else:
            # No front matter found
            return {}, content

    def _parse_sections(self, body: str) -> Dict[str, str]:
        """Parse markdown sections by headers.

        Args:
            body: Markdown body text

        Returns:
            Dictionary mapping section names to content
        """
        sections = {}

        # Split by # headers, but be aware of fenced code blocks
        lines = body.split("\n")
        current_section = None
        current_content = []
        in_code_block = False

        for line in lines:
            stripped = line.strip()
            # Track fenced code blocks (``` or ~~~)
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_code_block = not in_code_block

            # Check if it's a main header (# Header) — only outside code blocks
            if (
                not in_code_block
                and line.startswith("# ")
                and not stripped.lower().startswith("# metadata:")
            ):
                # Save previous section
                if current_section:
                    sections[current_section] = "\n".join(current_content).strip()

                # Start new section
                current_section = line[2:].strip()
                current_content = []
            else:
                current_content.append(line)

        # Save last section
        if current_section:
            sections[current_section] = "\n".join(current_content).strip()

        return sections

    @staticmethod
    def parse_file_blocks(text: str) -> Dict[str, str]:
        """Parse fenced code blocks tagged with path/file metadata."""
        files: Dict[str, str] = {}
        pattern = re.compile(r"```([^\n`]*)\n(.*?)\n?```", re.DOTALL)

        for match in pattern.finditer(text or ""):
            info = match.group(1).strip()
            content = match.group(2)
            path = ProblemLoader._path_from_fence_info(info)
            if path:
                files[path] = content.rstrip("\n") + "\n"

        return files

    @staticmethod
    def _path_from_fence_info(info: str) -> Optional[str]:
        if not info:
            return None

        try:
            parts = shlex.split(info)
        except ValueError:
            parts = info.split()

        for part in parts:
            if part.startswith(("path=", "file=")):
                return part.split("=", 1)[1].strip()

        if len(parts) == 1 and (
            "/" in parts[0] or "." in Path(parts[0]).name or parts[0] == "Makefile"
        ):
            return parts[0]

        return None

    @staticmethod
    def _parse_test_command(text: str) -> Optional[str]:
        text = (text or "").strip()
        if not text:
            return None

        match = re.search(r"```(?:bash|sh|shell)?\s*\n(.*?)\n?```", text, re.DOTALL)
        command = match.group(1).strip() if match else text
        return command or None

    @staticmethod
    def _build_bugfix_prompt(
        problem_text: str, files: Optional[Dict[str, str]], test_command: Optional[str]
    ) -> str:
        parts = [problem_text.strip()]

        if files:
            file_blocks = []
            for path, content in files.items():
                file_blocks.append(f"```path={path}\n{content.rstrip()}\n```")
            parts.append("# Files\n\n" + "\n\n".join(file_blocks))

        if test_command:
            parts.append(f"# Tests\n\n```bash\n{test_command}\n```")

        return "\n\n".join(part for part in parts if part)

    def _parse_test_cases(
        self, test_cases_text: str, parse_values: bool = True
    ) -> List[TestCase]:
        """Parse test cases from markdown text.

        Supports two formats:
        1. Compact: `input --> output` or `input\n-->\noutput`
        2. Legacy: ## sections with ### Input and ### Expected Output

        Args:
            test_cases_text: Markdown text containing test cases
            parse_values: Whether inputs/outputs should be parsed as Python literals

        Returns:
            List of TestCase objects
        """
        test_cases = []

        # Try parsing as compact format first (lines with -->)
        lines = test_cases_text.strip().split("\n")
        current_case = []
        case_number = 1
        in_code_block = False

        for line_index, line in enumerate(lines):
            line_stripped = line.strip()

            # Track code block boundaries
            if line_stripped.startswith("```"):
                if in_code_block:
                    # End of code block - process accumulated case if it has -->
                    if current_case and "-->" in "\n".join(current_case):
                        self._parse_compact_test_case(
                            current_case, case_number, test_cases, parse_values
                        )
                        current_case = []
                        case_number += 1
                else:
                    # Start of code block - reset current_case to only include code
                    current_case = []
                in_code_block = not in_code_block
                continue

            # When inside code block, accumulate lines and parse test cases on empty lines
            if in_code_block:
                if not line_stripped:
                    # Empty line - if we have a complete test case, parse it
                    if current_case and "-->" in "\n".join(current_case):
                        self._parse_compact_test_case(
                            current_case, case_number, test_cases, parse_values
                        )
                        current_case = []
                        case_number += 1
                    else:
                        current_case.append(line)
                    continue

                current_text = "\n".join(current_case)
                if current_case and "-->" in current_text and "-->" in line_stripped:
                    _, current_output = current_text.split("-->", 1)
                    if current_output.strip():
                        self._parse_compact_test_case(
                            current_case, case_number, test_cases, parse_values
                        )
                        current_case = []
                        case_number += 1

                current_case.append(line)
                continue

            # When outside code block, check for section headers
            if line_stripped.startswith("##"):
                # Process previous case if it exists
                if current_case and "-->" in "\n".join(current_case):
                    self._parse_compact_test_case(
                        current_case, case_number, test_cases, parse_values
                    )
                    current_case = []
                    case_number += 1

                # Check if this is legacy format (has ### subsections) or new format (has -->)
                # Look ahead to see if we find ### Input or --> pattern
                remaining_text = "\n".join(lines[line_index:])
                if (
                    "### Input" in remaining_text
                    or "### Expected Output" in remaining_text
                ):
                    # Legacy format - switch to legacy parser
                    return self._parse_legacy_test_cases(test_cases_text, parse_values)
                else:
                    # New format with ## case_X headers - start fresh case
                    continue

            # Skip empty lines outside code blocks
            if not line_stripped:
                continue

            # Accumulate all non-empty, non-header lines into current_case
            current_case.append(line)

        # Process last case if exists
        if current_case and "-->" in "\n".join(current_case):
            self._parse_compact_test_case(
                current_case, case_number, test_cases, parse_values
            )

        # If no compact cases found, try legacy format
        if not test_cases:
            return self._parse_legacy_test_cases(test_cases_text, parse_values)

        return test_cases

    def _parse_compact_test_case(
        self,
        lines: List[str],
        case_number: int,
        test_cases: List[TestCase],
        parse_values: bool = True,
    ):
        """Parse a compact format test case (input --> output).

        Supports multiple expected outputs separated by |:
            ["ab","adc"] --> "abcd" | "acbd"

        Args:
            lines: Lines of the test case
            case_number: Case number for naming
            test_cases: List to append parsed case to
            parse_values: Whether inputs/outputs should be parsed as Python literals
        """
        text = "\n".join(lines)

        # Split by -->
        if "-->" not in text:
            return

        input_text, output_section = text.split("-->", 1)
        input_text = input_text.strip("\n")
        output_section = output_section.strip()

        # Parse metadata from comments (lines starting with #)
        metadata = {}
        output_lines = []
        for line in output_section.split("\n"):
            line = line.strip()
            if line.startswith("# metadata:"):
                meta_str = line.replace("# metadata:", "").strip()
                if meta_str.startswith("{"):
                    parsed_metadata = yaml.safe_load(meta_str)
                    if not isinstance(parsed_metadata, dict):
                        raise ValueError("Test case metadata must be a mapping")
                    metadata.update(parsed_metadata)
                else:
                    meta_keys = [k.strip() for k in meta_str.split(",")]
                    for key in meta_keys:
                        if key:
                            metadata[key] = True
            elif line and not line.startswith("#"):
                output_lines.append(line)

        output_text = "\n".join(output_lines).strip()

        try:
            input_val = self._parse_value(input_text) if parse_values else input_text

            # Check for multiple expected outputs separated by |
            # Be careful not to split on | inside strings or data structures
            all_expected_outputs = None
            if " | " in output_text:
                # Split by | but only at top level (not inside brackets/quotes)
                output_parts = self._split_by_pipe(output_text)
                if len(output_parts) > 1:
                    all_expected_outputs = [
                        self._parse_value(p.strip()) if parse_values else p.strip()
                        for p in output_parts
                    ]
                    output_val = all_expected_outputs[
                        0
                    ]  # Primary output is the first one
                else:
                    output_val = (
                        self._parse_value(output_text) if parse_values else output_text
                    )
            else:
                output_val = (
                    self._parse_value(output_text) if parse_values else output_text
                )

            test_cases.append(
                TestCase(
                    name=f"Test {case_number}",
                    input=input_val,
                    expected_output=output_val,
                    metadata=metadata if metadata else None,
                    all_expected_outputs=all_expected_outputs,
                )
            )
        except Exception as e:
            print(f"Warning: Failed to parse compact test case {case_number}: {e}")

    def _split_by_pipe(self, text: str) -> List[str]:
        """Split text by | at the top level only (not inside brackets/quotes).

        Args:
            text: Text to split

        Returns:
            List of parts
        """
        parts = []
        current = []
        depth = 0
        in_string = False
        string_char = None

        i = 0
        while i < len(text):
            char = text[i]

            # Track string state
            if char in "\"'":
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char and (i == 0 or text[i - 1] != "\\"):
                    in_string = False
                    string_char = None

            # Track bracket depth (only when not in string)
            if not in_string:
                if char in "([{":
                    depth += 1
                elif char in ")]}":
                    depth -= 1
                elif char == "|" and depth == 0:
                    # Check if this is ' | ' (with spaces)
                    if (
                        i > 0
                        and i < len(text) - 1
                        and text[i - 1] == " "
                        and text[i + 1] == " "
                    ):
                        parts.append("".join(current).rstrip())
                        current = []
                        i += 2  # Skip the space after |
                        continue

            current.append(char)
            i += 1

        if current:
            parts.append("".join(current).strip())

        return parts

    def _parse_legacy_test_cases(
        self, test_cases_text: str, parse_values: bool = True
    ) -> List[TestCase]:
        """Parse test cases from legacy markdown format.

        Args:
            test_cases_text: Markdown text containing test cases
            parse_values: Whether inputs/outputs should be parsed as Python literals

        Returns:
            List of TestCase objects
        """
        test_cases = []

        # Split by ## headers (test case names)
        sections = test_cases_text.split("\n## ")

        for section in sections[1:]:  # Skip first empty section
            lines = section.split("\n")
            name = lines[0].strip()

            # Find Input and Expected Output sections
            input_text = ""
            output_text = ""
            current_subsection = None
            content_lines = []

            for line in lines[1:]:
                if line.startswith("### Input"):
                    if current_subsection == "output":
                        output_text = "\n".join(content_lines).strip()
                    current_subsection = "input"
                    content_lines = []
                elif line.startswith("### Expected Output"):
                    if current_subsection == "input":
                        input_text = "\n".join(content_lines).strip()
                    current_subsection = "output"
                    content_lines = []
                else:
                    content_lines.append(line)

            # Save last subsection
            if current_subsection == "output":
                output_text = "\n".join(content_lines).strip()
            elif current_subsection == "input":
                input_text = "\n".join(content_lines).strip()

            # Parse input and output (try to eval as Python)
            try:
                input_val = (
                    self._parse_value(input_text) if parse_values else input_text
                )
                output_val = (
                    self._parse_value(output_text) if parse_values else output_text
                )

                test_cases.append(
                    TestCase(name=name, input=input_val, expected_output=output_val)
                )
            except Exception as e:
                print(f"Warning: Failed to parse test case '{name}': {e}")

        return test_cases

    def _parse_value(self, text: str) -> Any:
        """Parse a value from text (tries Python eval).

        Args:
            text: Text to parse

        Returns:
            Parsed value
        """
        text = text.strip("\n")
        if "\n" not in text:
            text = text.strip()

        # Try to extract from code block
        if "```" in text:
            code_match = re.search(r"```[a-zA-Z0-9_-]*\s*\n(.*?)\n```", text, re.DOTALL)
            if code_match:
                text = code_match.group(1).strip("\n")

        # Try to evaluate as Python literal
        try:
            return ast.literal_eval(text)
        except Exception:
            # Return as string if eval fails
            return text

    def get_problems_by_type(
        self, problems: List[Problem], problem_type: str
    ) -> List[Problem]:
        """Filter problems by type.

        Args:
            problems: List of problems
            problem_type: Type to filter by (qa, coding, analysis)

        Returns:
            Filtered list of problems
        """
        return [p for p in problems if p.type == problem_type]

    def get_problems_by_category(
        self, problems: List[Problem], category: str
    ) -> List[Problem]:
        """Filter problems by category.

        Args:
            problems: List of problems
            category: Category to filter by

        Returns:
            Filtered list of problems
        """
        return [p for p in problems if p.category == category]
