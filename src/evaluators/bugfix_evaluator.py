"""Bugfix evaluator for file-tree repair problems."""

import os
import re
import shlex
import subprocess
import sys
import tempfile
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..problem_loader import Problem, ProblemLoader


class BugfixEvaluator:
    """Evaluates bugfix responses by applying rewritten files and running tests."""

    def __init__(self, timeout: int = 20):
        self.timeout = timeout

    def get_system_prompt(self, problem: Optional[Problem] = None) -> str:
        language = ((problem.metadata or {}).get("language") if problem else None) or ""
        language_hint = f" for {language}" if language else ""
        return f"""You are fixing a small repository{language_hint}.

Output only rewritten files that need to change.
Use one markdown code block per changed file.
Include the path in each code block when possible, like:

```path=src/example.py
...
```

When exactly one changed file is returned, a plain fenced code block without
path metadata is also accepted and mapped to the best matching non-test source
file.

Do not include explanations, test logs, or unchanged files."""

    def evaluate(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, Optional[List[Dict[str, Any]]]]:
        original_files = problem.bugfix_files or {}
        if not original_files:
            return False, "Bugfix problem has no files", 0.0, None

        replacements = ProblemLoader.parse_file_blocks(response)
        if not replacements:
            fallback = self._single_unlabeled_file(response, original_files)
            if fallback is not None:
                rel_path, content = fallback
                replacements = {rel_path: content}
        if not replacements:
            return False, "No rewritten file blocks found in response", 0.0, None

        timeout = int((problem.metadata or {}).get("timeout", self.timeout))
        command = problem.bugfix_test_command or "{python} -m pytest -q"
        command = command.replace("{python}", shlex.quote(sys.executable))

        with tempfile.TemporaryDirectory(prefix="brumark-bugfix-") as tmp:
            root = Path(tmp)
            try:
                for rel_path, content in original_files.items():
                    self._write_safe(root, rel_path, content)
                changed_files = []
                for rel_path, content in replacements.items():
                    self._write_safe(root, rel_path, content)
                    changed_files.append(rel_path)
            except ValueError as exc:
                return False, str(exc), 0.0, None

            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["PYTHONPATH"] = str(root)

            try:
                completed = subprocess.run(
                    command,
                    cwd=root,
                    shell=True,
                    text=True,
                    capture_output=True,
                    timeout=timeout,
                    env=env,
                )
            except subprocess.TimeoutExpired as exc:
                details = self._details(
                    command=command,
                    changed_files=changed_files,
                    returncode=None,
                    stdout=exc.stdout,
                    stderr=exc.stderr,
                )
                return False, f"Bugfix tests timed out after {timeout}s", 0.0, details

        passed = completed.returncode == 0
        details = self._details(
            command=command,
            changed_files=changed_files,
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
        error = None if passed else self._failure_message(completed)
        return passed, error, 1.0 if passed else 0.0, details

    def _write_safe(self, root: Path, rel_path: str, content: str) -> None:
        path = Path(rel_path)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Unsafe file path in bugfix response: {rel_path}")

        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def _single_unlabeled_file(
        self, response: str, original_files: Dict[str, str]
    ) -> Optional[Tuple[str, str]]:
        """Infer the target path for one plain fenced code block.

        Models frequently return the complete replacement for the only source
        file without copying the path metadata from the prompt.  Accept that
        form, but only when there is exactly one unlabeled fence.  Test files
        are excluded from path inference, and multiple source files are
        disambiguated by their code overlap with the returned replacement.
        """
        blocks = list(
            re.finditer(r"```([^\n`]*)\n(.*?)\n?```", response or "", re.DOTALL)
        )
        if len(blocks) != 1:
            return None

        match = blocks[0]
        info = match.group(1).strip()
        if ProblemLoader._path_from_fence_info(info):
            return None

        content = match.group(2).rstrip("\n") + "\n"
        source_paths = [
            path for path in original_files if not self._looks_like_test_file(path)
        ]
        candidates = source_paths or list(original_files)
        if not candidates:
            return None

        target = max(
            enumerate(candidates),
            key=lambda item: (
                self._file_similarity(content, original_files[item[1]]),
                -item[0],
            ),
        )[1]
        return target, content

    @staticmethod
    def _looks_like_test_file(rel_path: str) -> bool:
        path = Path(rel_path)
        return (
            "tests" in path.parts
            or "test" in path.parts
            or path.name.startswith("test_")
            or path.name.endswith("_test.py")
        )

    @staticmethod
    def _file_similarity(candidate: str, original: str) -> float:
        """Score code overlap while tolerating a model's edits."""
        candidate_tokens = set(re.findall(r"[A-Za-z_]\w*", candidate))
        original_tokens = set(re.findall(r"[A-Za-z_]\w*", original))
        if not candidate_tokens:
            token_overlap = 0.0
        else:
            token_overlap = len(candidate_tokens & original_tokens) / len(
                candidate_tokens
            )
        return token_overlap + SequenceMatcher(None, candidate, original).ratio()

    def _details(
        self,
        *,
        command: str,
        changed_files: List[str],
        returncode: Optional[int],
        stdout: Optional[str],
        stderr: Optional[str],
    ) -> List[Dict[str, Any]]:
        return [
            {
                "name": "bugfix test command",
                "input": command,
                "expected": "exit code 0",
                "actual": (
                    f"exit code {returncode}" if returncode is not None else "timeout"
                ),
                "passed": returncode == 0,
                "score": 1.0 if returncode == 0 else 0.0,
                "error": (stderr or "").strip()[-4000:],
                "stdout": (stdout or "").strip()[-4000:],
                "changed_files": changed_files,
            }
        ]

    def _failure_message(self, completed: subprocess.CompletedProcess[str]) -> str:
        stderr = (completed.stderr or "").strip()
        stdout = (completed.stdout or "").strip()
        output = stderr or stdout or f"exit code {completed.returncode}"
        return output[-4000:]
