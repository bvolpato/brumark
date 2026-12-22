"""Coding evaluator for testing code generation and execution."""

import re
import multiprocessing
import threading
from typing import Tuple, Optional, Dict, Any, List
from ..problem_loader import Problem, TestCase

PROCESS_START_TIMEOUT = 30
MAX_ALL_TESTS_EVALUATIONS = 8
_ALL_TESTS_EXECUTION_SLOTS = threading.BoundedSemaphore(MAX_ALL_TESTS_EVALUATIONS)


def _get_process_context():
    """Avoid unsafe fork inheritance when benchmarks run in worker threads."""
    if (
        threading.current_thread() is not threading.main_thread()
        and "spawn" in multiprocessing.get_all_start_methods()
    ):
        return multiprocessing.get_context("spawn")
    if "fork" in multiprocessing.get_all_start_methods():
        return multiprocessing.get_context("fork")
    return multiprocessing.get_context()


def _cleanup_process(proc):
    """Stop a generated-code process before closing its handle."""
    proc.join(timeout=0)
    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=1)
    if proc.is_alive():
        proc.kill()
        proc.join()
    if proc.is_alive():
        return
    try:
        proc.close()
    except ValueError:
        # Cleanup must not turn an already scored test into a benchmark miss.
        pass


def _run_function_in_process(
    func_code,
    func_name,
    args_serialized,
    result_queue,
    required_defs_code,
    output_converters_info,
    forbid_input_mutation=False,
):
    """Run a function in a child process for timeout isolation.

    output_converters_info: list of (idx, converter_name) tuples, or empty list
    """
    import pickle

    result_queue.put(("started", None))
    try:
        namespace = {}
        for code_def in required_defs_code:
            exec(code_def, namespace)
        exec(func_code, namespace)
        function = None
        if func_name in namespace and callable(namespace[func_name]):
            function = namespace[func_name]
        elif "Solution" in namespace:
            sol = namespace["Solution"]()
            if hasattr(sol, func_name):
                function = getattr(sol, func_name)
        if function is None:
            result_queue.put(("error", f"Function '{func_name}' not found"))
            return
        args = pickle.loads(args_serialized)
        input_snapshot = pickle.dumps(args) if forbid_input_mutation else None
        result = function(*args)
        if forbid_input_mutation and pickle.dumps(args) != input_snapshot:
            raise ValueError("Input mutation is forbidden for this problem")

        # Apply output converters inside the subprocess so custom objects
        # (TreeNode, ListNode) are converted to picklable types before returning
        if output_converters_info:
            is_tuple = isinstance(result, tuple)
            result_list = list(result) if is_tuple else [result]
            for idx, converter_name in output_converters_info:
                if idx < len(result_list):
                    if converter_name == "linked_list_to_list":
                        result_list[idx] = _linked_list_to_list(result_list[idx])
                    elif converter_name == "binary_tree_to_list":
                        result_list[idx] = _binary_tree_to_list(result_list[idx])
                    elif converter_name == "linked_lists_to_lists":
                        result_list[idx] = [
                            _linked_list_to_list(h) for h in (result_list[idx] or [])
                        ]
            result = tuple(result_list) if is_tuple else result_list[0]

        result_queue.put(("ok", result))
    except Exception as e:
        result_queue.put(("error", str(e)))


def _linked_list_to_list(head):
    """Convert linked list to Python list (standalone version for subprocess)."""
    result = []
    current = head
    visited = set()
    while current:
        if id(current) in visited:
            result.append("Cycle detected")
            break
        visited.add(id(current))
        result.append(getattr(current, "val", None))
        current = getattr(current, "next", None)
    return result


def _binary_tree_to_list(root):
    """Convert binary tree to list via level-order traversal (standalone version for subprocess)."""
    if root is None:
        return []
    from collections import deque

    result = []
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            result.append(None)
        else:
            result.append(node.val)
            queue.append(node.left if hasattr(node, "left") else None)
            queue.append(node.right if hasattr(node, "right") else None)
    # Trim trailing Nones
    while result and result[-1] is None:
        result.pop()
    return result


class CodingEvaluator:
    """Evaluates coding problems."""

    # Standard definitions for common data structures
    STANDARD_DEFINITIONS = {
        "ListNode": """class ListNode:
    def __init__(self, x):
        self.val = x
        self.next = None""",
        "TreeNode": """class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right""",
    }

    # Converter registry: maps converter name -> required definition name
    # This centralizes the mapping so we don't have to update multiple places
    CONVERTER_DEFINITIONS = {
        # Input converters
        "list_to_linked_list": "ListNode",
        "list_to_binary_tree": "TreeNode",
        "lists_to_linked_lists": "ListNode",  # List of lists -> List of linked lists
        # Output converters
        "linked_list_to_list": "ListNode",
        "binary_tree_to_list": "TreeNode",
        "linked_lists_to_lists": "ListNode",  # List of linked lists -> List of lists
    }

    def __init__(self, timeout: int = 5):
        """Initialize coding evaluator.

        Args:
            timeout: Maximum execution time per test case in seconds
        """
        self.timeout = timeout

    def get_system_prompt(self, problem: Problem) -> str:
        """Get the system prompt for coding problems.

        Args:
            problem: Problem object

        Returns:
            System prompt string
        """
        function_name = problem.function_name or "solution"

        # Build example test cases string (first 3)
        examples_str = ""
        if problem.test_cases:
            examples = problem.test_cases[:3]  # First 3 test cases
            example_lines = []
            for i, tc in enumerate(examples, 1):
                input_str = self._format_input(tc.input)
                expected_str = repr(tc.expected_output)
                example_lines.append(
                    f"  Example {i}: {function_name}({input_str}) -> {expected_str}"
                )
            examples_str = "\n".join(example_lines)

        base_prompt = f"""You are a helpful assistant that writes clean, working Python code.

IMPORTANT Instructions:
1. Output the code for a function called '{function_name}'
2. You MUST wrap your code in a markdown code block (e.g. ```python ... ```)
3. Do NOT include any explanations, comments about the problem, or test cases inside or outside the code block
4. Do NOT include example usage or print statements
5. You do NOT need to include comments or docstrings; they are optional and not required
6. The function must be properly defined and ready to execute

Your output should be the Python function definition wrapped in markdown tags."""

        if (problem.metadata or {}).get("forbid_input_mutation"):
            base_prompt += "\n\nLeave all supplied inputs unchanged when returning. Use local working copies if needed."

        if examples_str:
            base_prompt += f"""

Examples:
{examples_str}"""

        # Inject definition prompts (explicit + implicit)
        required_defs = self._get_required_definitions(problem)
        if required_defs:
            base_prompt += "\n\nUse the following definitions:\n"
            for name, code in required_defs.items():
                base_prompt += f"\n```python\n{code}\n```"

        # Add a strong instruction to start outputting immediately
        base_prompt += "\n\n**REQUIRED** Start your response with ```python and output the code immediately:"

        return base_prompt

    def _get_required_definitions(self, problem: Problem) -> Dict[str, str]:
        """Get all required definitions (explicit and standard/implicit).

        Args:
            problem: The problem object

        Returns:
            Dictionary of definition name -> code
        """
        defs = {}

        # 1. Add standard definitions based on converters (input and output)
        all_converters = []
        if problem.input_converters:
            all_converters.extend(problem.input_converters.values())
        if problem.output_converters:
            all_converters.extend(problem.output_converters.values())

        for converter in all_converters:
            if converter in self.CONVERTER_DEFINITIONS:
                def_name = self.CONVERTER_DEFINITIONS[converter]
                if def_name in self.STANDARD_DEFINITIONS:
                    defs[def_name] = self.STANDARD_DEFINITIONS[def_name]

        # 2. Add explicit definitions from problem (overrides standard if same name)
        if problem.definitions:
            for d in problem.definitions:
                defs[d["name"]] = d["code"]

        return defs

    def evaluate(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, Optional[List[Dict[str, Any]]]]:
        """Bound opt-in strict evaluations separately from API request workers."""
        if (problem.metadata or {}).get("coding_scoring") == "all_tests":
            with _ALL_TESTS_EXECUTION_SLOTS:
                return self._evaluate_code(problem, response)
        return self._evaluate_code(problem, response)

    def _evaluate_code(
        self, problem: Problem, response: str
    ) -> Tuple[bool, Optional[str], float, Optional[List[Dict[str, Any]]]]:
        """Evaluate a coding response by executing test cases.

        Args:
            problem: Problem object
            response: Model's response (should be Python code)

        Returns:
            Tuple of (passed, error_message, score, test_case_details)
            - passed: True if all test cases pass
            - error_message: Error description if any
            - score: Partial score from 0.0 to 1.0 based on test cases passed
            - test_case_details: List of test case results
        """
        # Extract code from response
        code = self._extract_code(response)

        if not code:
            return False, "No valid Python code found in response", 0.0, None

        # Get function name
        function_name = problem.function_name or "solution"

        # Check if function exists in code (either standalone or in Solution class)
        has_standalone = f"def {function_name}" in code
        has_in_solution = "class Solution" in code and f"def {function_name}" in code

        if not has_standalone and not has_in_solution:
            return False, f"Function '{function_name}' not found in code", 0.0, None

        # Execute test cases
        if not problem.test_cases:
            return False, "No test cases defined for this problem", 0.0, None

        try:
            # Create a namespace for execution
            namespace: Dict[str, Any] = {}

            # 1. Inject required definitions (ListNode, etc.) into namespace
            # This ensures they are available even if the user didn't define them
            required_defs = self._get_required_definitions(problem)
            for code_def in required_defs.values():
                exec(code_def, namespace)

            # 2. Execute the user's code
            # If user redefined ListNode, it will overwrite the one in namespace (desired behavior)
            exec(code, namespace)

            # Get the function - check both standalone and Solution class
            function = None

            # First try standalone function
            if function_name in namespace and callable(namespace[function_name]):
                function = namespace[function_name]
            # Then try Solution class method (LeetCode style)
            elif "Solution" in namespace:
                solution_class = namespace["Solution"]
                solution_instance = solution_class()
                if hasattr(solution_instance, function_name):
                    function = getattr(solution_instance, function_name)

            if function is None:
                return (
                    False,
                    f"Function '{function_name}' not found (checked both standalone and Solution class)",
                    0.0,
                    None,
                )

            # Run all test cases and track results
            total_cases = len(problem.test_cases)
            passed_cases = 0
            failed_cases = []
            test_case_details = []  # Store detailed results for each test case

            for i, test_case in enumerate(problem.test_cases):
                input_str = self._format_input(test_case.input)

                # Format expected output(s)
                if test_case.all_expected_outputs:
                    # Show all valid outputs separated by " or "
                    expected_strs = [
                        self._format_input((e,)) for e in test_case.all_expected_outputs
                    ]
                    expected_str = " or ".join(expected_strs)
                else:
                    expected_str = self._format_input((test_case.expected_output,))

                case_detail = {
                    "name": test_case.name,
                    "input": input_str,
                    "expected": expected_str,
                    "actual": None,
                    "passed": False,
                    "score": 0.0,
                    "error": None,
                }

                try:
                    # Prepare arguments with conversion if needed
                    args = self._prepare_args(
                        test_case.input, problem.input_converters, namespace
                    )

                    # Build output converter info for the subprocess
                    output_converters_info = []
                    if problem.output_converters:
                        for (
                            idx_str,
                            converter_name,
                        ) in problem.output_converters.items():
                            output_converters_info.append(
                                (int(idx_str), converter_name)
                            )

                    # Run test case with timeout using multiprocessing
                    import pickle

                    ran_in_subprocess = False
                    try:
                        args_serialized = pickle.dumps(args)
                    except Exception:
                        # Fallback: run in-process if args can't be pickled
                        if (problem.metadata or {}).get("forbid_input_mutation"):
                            raise ValueError("Input mutation check requires serializable arguments")
                        result = function(*args)
                        args_serialized = None

                    if args_serialized is not None:
                        process_context = _get_process_context()
                        result_queue = process_context.Queue()
                        required_defs_code = list(
                            self._get_required_definitions(problem).values()
                        )
                        proc = process_context.Process(
                            target=_run_function_in_process,
                            args=(
                                code,
                                function_name,
                                args_serialized,
                                result_queue,
                                required_defs_code,
                                output_converters_info,
                                bool((problem.metadata or {}).get("forbid_input_mutation")),
                            ),
                        )
                        process_started = False
                        try:
                            proc.start()
                            process_started = True

                            import queue

                            try:
                                status, value = result_queue.get(
                                    timeout=PROCESS_START_TIMEOUT
                                )
                            except queue.Empty:
                                raise TimeoutError(
                                    "Execution process failed to start"
                                )

                            if status != "started":
                                raise RuntimeError(
                                    f"Unexpected process startup status: {status}"
                                )

                            try:
                                status, value = result_queue.get(
                                    timeout=self.timeout
                                )
                            except queue.Empty:
                                if proc.is_alive():
                                    raise TimeoutError(
                                        f"Execution timed out after {self.timeout}s"
                                    )
                                raise RuntimeError(
                                    "Process died without returning a result"
                                )

                            if status == "error":
                                raise RuntimeError(value)
                            result = value
                            ran_in_subprocess = True
                        finally:
                            if process_started:
                                _cleanup_process(proc)
                            result_queue.close()
                            result_queue.join_thread()

                    # Apply output converters only if NOT already done in subprocess
                    if problem.output_converters and not ran_in_subprocess:
                        result = self._apply_output_converters(
                            result, problem.output_converters
                        )

                    # Compare result - check against all expected outputs if multiple are defined
                    matched = self._matches_problem_specific_output(
                        problem, test_case.input, result
                    )
                    matched_expected = result if matched else None
                    if not matched:
                        expected_outputs = test_case.all_expected_outputs or [
                            test_case.expected_output
                        ]
                        for expected in expected_outputs:
                            if self._compare_outputs(
                                result, expected, problem.compare_mode
                            ):
                                matched = True
                                matched_expected = expected
                                break

                    if matched:
                        passed_cases += 1
                        case_detail["passed"] = True
                        case_detail["score"] = 1.0
                        case_detail["actual"] = (
                            self._format_input((matched_expected,))
                            if matched_expected == result
                            else self._format_input((result,))
                        )
                    else:
                        # Show primary expected output in error message
                        failed_cases.append(
                            f"{test_case.name}: Expected {test_case.expected_output}, got {result}"
                        )
                        case_detail["actual"] = self._format_input((result,))

                except Exception as e:
                    failed_cases.append(f"{test_case.name}: {str(e)}")
                    case_detail["error"] = str(e)
                    case_detail["actual"] = f"Exception: {str(e)}"

                test_case_details.append(case_detail)

            # Calculate score
            score = passed_cases / total_cases if total_cases > 0 else 0.0

            # Determine overall pass/fail
            all_passed = passed_cases == total_cases
            if (problem.metadata or {}).get("coding_scoring") == "all_tests":
                score = 1.0 if all_passed else 0.0

            if all_passed:
                return True, None, 1.0, test_case_details
            else:
                # Format error message with better separation
                error_msg = f"Passed {passed_cases}/{total_cases} test cases.\n\nFailed test cases:\n"
                for i, failed_case in enumerate(failed_cases, 1):
                    error_msg += f"  {i}. {failed_case}\n"
                return False, error_msg.strip(), score, test_case_details

        except SyntaxError as e:
            return False, f"Syntax error in code: {str(e)}", 0.0, None
        except Exception as e:
            return False, f"Execution error: {str(e)}", 0.0, None

    def _prepare_args(
        self,
        input_val: Any,
        converters: Optional[Dict[int, str]],
        namespace: Dict[str, Any],
    ) -> tuple:
        """Prepare arguments for function call, applying conversions if needed.

        Args:
            input_val: Raw input value from test case
            converters: Dictionary mapping arg index to converter name
            namespace: Execution namespace (contains class definitions like ListNode)

        Returns:
            Tuple of arguments ready for function call
        """
        # Normalize input to tuple of args
        if isinstance(input_val, tuple):
            # Tuple = multiple arguments
            args = list(input_val)
        elif isinstance(input_val, list):
            # List = single argument (the list itself)
            # This allows test cases like: ["a","b","c"] --> "result"
            # for functions that take a single list parameter
            args = [input_val]
        else:
            # Single non-list value = single argument
            args = [input_val]

        # Input converter dispatch table
        input_converter_handlers = {
            "list_to_linked_list": lambda val: self._list_to_linked_list(
                val, namespace.get("ListNode")
            ),
            "list_to_binary_tree": lambda val: self._list_to_binary_tree(
                val, namespace.get("TreeNode")
            ),
            "lists_to_linked_lists": lambda val: self._lists_to_linked_lists(
                val, namespace.get("ListNode")
            ),
        }

        # Apply converters
        if converters:
            for idx_str, converter_name in converters.items():
                idx = int(idx_str)
                if idx < len(args) and converter_name in input_converter_handlers:
                    args[idx] = input_converter_handlers[converter_name](args[idx])

        return tuple(args)

    def _list_to_linked_list(self, arr: List[Any], ListNode: Any) -> Any:
        """Convert list to linked list.

        Args:
            arr: List of values
            ListNode: ListNode class

        Returns:
            Head of linked list
        """
        if not arr or not ListNode:
            return None

        head = ListNode(arr[0])
        current = head
        for val in arr[1:]:
            current.next = ListNode(val)
            current = current.next
        return head

    def _lists_to_linked_lists(
        self, lists: List[List[Any]], ListNode: Any
    ) -> List[Any]:
        """Convert list of lists to list of linked lists.

        Args:
            lists: List of lists of values
            ListNode: ListNode class

        Returns:
            List of linked list heads
        """
        if not lists or not ListNode:
            return []

        return [self._list_to_linked_list(lst, ListNode) for lst in lists]

    def _list_to_binary_tree(self, arr: List[Any], TreeNode: Any) -> Any:
        """Convert list (level-order) to binary tree.

        Args:
            arr: List of values in level-order (None for missing nodes)
            TreeNode: TreeNode class

        Returns:
            Root of binary tree
        """
        if not arr or not TreeNode or arr[0] is None:
            return None

        root = TreeNode(arr[0])
        queue = [root]
        i = 1

        while queue and i < len(arr):
            node = queue.pop(0)

            # Left child
            if i < len(arr):
                if arr[i] is not None:
                    node.left = TreeNode(arr[i])
                    queue.append(node.left)
                i += 1

            # Right child
            if i < len(arr):
                if arr[i] is not None:
                    node.right = TreeNode(arr[i])
                    queue.append(node.right)
                i += 1

        return root

    def _apply_output_converters(self, result: Any, converters: Dict[int, str]) -> Any:
        """Apply converters to function output.

        Args:
            result: Function output
            converters: Dictionary mapping index to converter name

        Returns:
            Converted result
        """
        # Handle single value result vs tuple result
        is_tuple = isinstance(result, tuple)

        if is_tuple:
            result_list = list(result)
        else:
            result_list = [result]

        for idx_str, converter_name in converters.items():
            idx = int(idx_str)
            if idx < len(result_list):
                if converter_name == "linked_list_to_list":
                    result_list[idx] = self._linked_list_to_list_output(
                        result_list[idx]
                    )
                elif converter_name == "binary_tree_to_list":
                    result_list[idx] = self._binary_tree_to_list(result_list[idx])
                elif converter_name == "linked_lists_to_lists":
                    result_list[idx] = self._linked_lists_to_lists(result_list[idx])

        if is_tuple:
            return tuple(result_list)
        else:
            return result_list[0]

    def _linked_list_to_list_output(self, head: Any) -> List[Any]:
        """Convert linked list to Python list.

        Args:
            head: Head of linked list

        Returns:
            List of values
        """
        result = []
        current = head
        visited = set()

        while current:
            # Check for cycles to avoid infinite loops
            if id(current) in visited:
                result.append("Cycle detected")
                break

            visited.add(id(current))

            # append value
            val = getattr(current, "val", None)
            result.append(val)

            # move to next
            current = getattr(current, "next", None)

        return result

    def _linked_lists_to_lists(self, heads: List[Any]) -> List[List[Any]]:
        """Convert list of linked lists to list of lists.

        Args:
            heads: List of linked list heads

        Returns:
            List of lists of values
        """
        if not heads:
            return []

        return [self._linked_list_to_list_output(head) for head in heads]

    def _binary_tree_to_list(self, root: Any) -> List[Any]:
        """Convert binary tree to list (level-order traversal).

        Args:
            root: Root of binary tree

        Returns:
            List representation (BFS with None for missing nodes)
        """
        if not root:
            return []

        result = []
        queue = [root]

        while queue:
            node = queue.pop(0)

            if node:
                result.append(node.val)
                queue.append(node.left)
                queue.append(node.right)
            else:
                result.append(None)

        # Remove trailing None values to match compact representation
        while result and result[-1] is None:
            result.pop()

        return result

    def get_last_test_case_details(self) -> List[Dict[str, Any]]:
        """Get detailed results from the last evaluation.

        Returns:
            List of test case detail dicts with keys: name, input, expected, actual, passed, score, error
        """
        return getattr(self, "_last_test_case_details", [])

    def _extract_code(self, response: str) -> str:
        """Extract Python code from response, stripping markdown markers.

        If multiple code blocks are found, picks the longest one (most complete).
        Handles garbled outputs where blocks may overlap.

        Args:
            response: Model's response

        Returns:
            Extracted Python code with all markdown markers removed
        """
        code = response.strip()

        def strip_language_label(value: str) -> str:
            lines = value.splitlines()
            while lines and lines[0].strip().lower() in {"python", "py"}:
                lines = lines[1:]
            return "\n".join(lines).strip()

        # Strategy: Split on ```python (or ```) markers and evaluate each segment
        # This handles garbled outputs like "answer```python\ndef..."

        # First try: proper code blocks with closing markers ON THEIR OWN LINE
        # The closing ``` must be at start of line or preceded by newline
        code_block_pattern = r"```[a-z]*\s*\n(.*?)\n\s*```"
        matches = re.findall(code_block_pattern, code, re.DOTALL | re.IGNORECASE)

        if matches:
            # Filter: remove empty matches, require 'def ', and exclude matches with EMBEDDED markers
            # (embedded markers like 'answer```python' indicate garbled concatenated output)
            valid_matches = []
            for m in matches:
                m_stripped = strip_language_label(m.strip())
                if not m_stripped or "def " not in m_stripped:
                    continue
                # Check for embedded markers (not at start/end of line)
                if re.search(r"[^\s]```", m_stripped):  # ``` not at start of line
                    continue
                valid_matches.append(m_stripped)

            if valid_matches:
                # Prefer matches with return statements
                with_return = [m for m in valid_matches if "return " in m]
                if with_return:
                    return max(with_return, key=len)
                return max(valid_matches, key=len)

        # Second try: Split on ```python and find blocks that look like complete code
        # This handles cases like "partial code```python\ncomplete code\n```"
        if "```python" in code.lower() or "```" in code:
            # Split on opening markers
            parts = re.split(r"```(?:python)?\s*\n?", code, flags=re.IGNORECASE)

            candidates = []
            for part in parts:
                # Clean up: remove closing markers at end of line (not embedded)
                part = re.sub(r"\n\s*```\s*$", "", part).strip()
                # Also remove any remaining ``` markers on their own lines
                lines = part.split("\n")
                clean_lines = [line for line in lines if not re.match(r"^\s*```", line)]
                part = strip_language_label("\n".join(clean_lines))

                # Only consider parts that have a function definition
                if part and "def " in part:
                    # Score by completeness: has return statement = more complete
                    has_return = "return " in part
                    candidates.append((part, len(part), has_return))

            if candidates:
                # Prefer blocks with return statements, then by length
                candidates.sort(key=lambda x: (x[2], x[1]), reverse=True)
                return candidates[0][0]

        # Fallback: just strip any markdown markers
        code = re.sub(r"^```[a-z]*\s*\n?", "", code, flags=re.IGNORECASE | re.MULTILINE)
        code = re.sub(r"\n?```\s*$", "", code, flags=re.IGNORECASE | re.MULTILINE)

        # Remove any remaining markdown markers on their own lines
        lines = code.split("\n")
        filtered_lines = [
            line
            for line in lines
            if not re.match(r"^\s*```[a-z]*\s*$", line, re.IGNORECASE)
        ]

        return strip_language_label("\n".join(filtered_lines))

    def _run_test_case(
        self, function, test_case: TestCase, compare_mode: Optional[str] = None
    ) -> Tuple[bool, Optional[str]]:
        """Run a single test case.

        Args:
            function: The function to test
            test_case: TestCase object
            compare_mode: 'ordered' uses exact values and positional sequences;
                'unordered' and the default retain legacy comparison behavior.

        Returns:
            Tuple of (passed, error_message)
        """
        # Prepare input
        if isinstance(test_case.input, tuple):
            args = test_case.input
        elif isinstance(test_case.input, list):
            args = tuple(test_case.input)
        else:
            args = (test_case.input,)

        # Execute function
        result = function(*args)

        # Compare result with expected output
        if self._compare_outputs(result, test_case.expected_output, compare_mode):
            return True, None
        else:
            # Format input for display
            input_str = self._format_input(test_case.input)
            return (
                False,
                f"Input: {input_str}, Expected {test_case.expected_output}, got {result}",
            )

    def _format_input(self, input_val: Any) -> str:
        """Format input value for display in error messages.

        Uses JSON formatting for double quotes (easier to copy-paste).
        Single parameters are shown directly without tuple wrapping.

        Args:
            input_val: Input value (can be tuple, list, or single value)

        Returns:
            Formatted string representation with double quotes
        """
        import json

        def to_json_style(val: Any) -> str:
            """Convert a value to JSON-style string with double quotes."""
            try:
                return json.dumps(val)
            except (TypeError, ValueError):
                # Fallback for non-JSON-serializable types
                return repr(val)

        if isinstance(input_val, tuple):
            if len(input_val) == 1:
                # Single parameter: show value directly without tuple wrapper
                return to_json_style(input_val[0])
            else:
                # Multiple parameters: show as comma-separated values
                parts = [to_json_style(v) for v in input_val]
                return ", ".join(parts)
        elif isinstance(input_val, list):
            return to_json_style(input_val)
        else:
            return to_json_style(input_val)

    def _compare_outputs(
        self, actual: Any, expected: Any, compare_mode: Optional[str] = None
    ) -> bool:
        """Compare actual and expected outputs.

        Args:
            actual: Actual output
            expected: Expected output
            compare_mode: Comparison mode (e.g., 'unordered' for any-order results)

        Returns:
            True if outputs match
        """
        if compare_mode == "ordered":
            return self._ordered_equal(actual, expected)

        # Direct equality
        if actual == expected:
            return True

        # Deep comparison with float tolerance for nested structures
        if self._deep_approx_equal(actual, expected):
            return True

        # For lists that might be in different order
        if isinstance(actual, list) and isinstance(expected, list):
            if len(actual) != len(expected):
                return False

            # If compare_mode is 'unordered', compare as sets/multisets
            if compare_mode == "unordered":
                # For simple lists of hashable items, use Counter for multiset comparison
                try:
                    from collections import Counter

                    if Counter(actual) == Counter(expected):
                        return True
                except TypeError:
                    # Elements are not hashable, fall back to sorted comparison
                    pass

                # Try sorted comparison for comparable items
                try:
                    if sorted(actual) == sorted(expected):
                        return True
                except TypeError:
                    pass

                # For nested lists/tuples, compare as sets of sorted tuples
                if all(isinstance(x, (list, tuple)) for x in actual) and all(
                    isinstance(x, (list, tuple)) for x in expected
                ):
                    try:
                        actual_set = {tuple(sorted(x)) for x in actual}
                        expected_set = {tuple(sorted(x)) for x in expected}
                        if actual_set == expected_set:
                            return True
                    except TypeError:
                        pass
            else:
                # Default behavior: still try to match nested list sets (legacy behavior)
                if all(isinstance(x, (list, tuple)) for x in actual) and all(
                    isinstance(x, (list, tuple)) for x in expected
                ):
                    actual_set = {tuple(sorted(x)) for x in actual}
                    expected_set = {tuple(sorted(x)) for x in expected}
                    if actual_set == expected_set:
                        return True

        # For floating point numbers, use approximate equality
        if isinstance(actual, float) and isinstance(expected, float):
            return abs(actual - expected) < 1e-6

        # For strings, try case-insensitive comparison
        if isinstance(actual, str) and isinstance(expected, str):
            if actual.lower() == expected.lower():
                return True

        return False

    def _ordered_equal(self, actual: Any, expected: Any) -> bool:
        """Compare positional outputs without coercing IDs, integers, or booleans."""
        if isinstance(actual, bool) or isinstance(expected, bool):
            return type(actual) is type(expected) and actual == expected
        if isinstance(actual, (list, tuple)) and isinstance(expected, (list, tuple)):
            return len(actual) == len(expected) and all(
                self._ordered_equal(a, e) for a, e in zip(actual, expected)
            )
        if isinstance(actual, dict) and isinstance(expected, dict):
            return actual.keys() == expected.keys() and all(
                self._ordered_equal(actual[key], expected[key]) for key in expected
            )
        return actual == expected

    def _matches_problem_specific_output(
        self, problem: Problem, input_val: Any, actual: Any
    ) -> bool:
        if problem.function_name == "alien_order":
            return self._is_valid_alien_order(input_val, actual)
        if problem.function_name == "compute_diff":
            return self._is_valid_minimal_diff(input_val, actual)
        if problem.function_name == "compute_text_diff":
            return self._is_valid_minimal_text_diff(input_val, actual)
        return False

    def _is_valid_minimal_text_diff(self, input_val: Any, actual: Any) -> bool:
        if (
            not isinstance(input_val, tuple)
            or len(input_val) != 2
            or not all(isinstance(text, str) for text in input_val)
            or not isinstance(actual, str)
        ):
            return False

        old_text, new_text = input_val
        old = old_text.split("\n") if old_text else []
        new = new_text.split("\n") if new_text else []
        diff_lines = actual.split("\n") if actual else []

        if any(not line or line[0] not in {" ", "+", "-"} for line in diff_lines):
            return False

        return self._is_valid_minimal_diff(
            (old, new),
            [(line[0], line[1:]) for line in diff_lines],
        )

    def _is_valid_minimal_diff(self, input_val: Any, actual: Any) -> bool:
        if (
            not isinstance(input_val, tuple)
            or len(input_val) != 2
            or not all(isinstance(lines, list) for lines in input_val)
            or not isinstance(actual, list)
        ):
            return False

        old, new = input_val
        old_index = 0
        new_index = 0
        edit_count = 0

        for item in actual:
            if (
                not isinstance(item, (list, tuple))
                or len(item) != 2
                or item[0] not in {" ", "+", "-"}
            ):
                return False

            operation, line = item
            if operation == " ":
                if (
                    old_index >= len(old)
                    or new_index >= len(new)
                    or old[old_index] != line
                    or new[new_index] != line
                ):
                    return False
                old_index += 1
                new_index += 1
            elif operation == "-":
                if old_index >= len(old) or old[old_index] != line:
                    return False
                old_index += 1
                edit_count += 1
            else:
                if new_index >= len(new) or new[new_index] != line:
                    return False
                new_index += 1
                edit_count += 1

        if old_index != len(old) or new_index != len(new):
            return False

        lcs = [[0] * (len(new) + 1) for _ in range(len(old) + 1)]
        for i in range(len(old) - 1, -1, -1):
            for j in range(len(new) - 1, -1, -1):
                if old[i] == new[j]:
                    lcs[i][j] = 1 + lcs[i + 1][j + 1]
                else:
                    lcs[i][j] = max(lcs[i + 1][j], lcs[i][j + 1])

        minimum_edit_count = len(old) + len(new) - (2 * lcs[0][0])
        return edit_count == minimum_edit_count

    def _is_valid_alien_order(self, words: Any, actual: Any) -> bool:
        if not isinstance(words, list) or not all(
            isinstance(word, str) for word in words
        ):
            return False
        if not isinstance(actual, str):
            return False

        chars = set("".join(words))
        if len(actual) != len(chars) or set(actual) != chars:
            return False

        edges = set()
        for first, second in zip(words, words[1:]):
            if len(first) > len(second) and first.startswith(second):
                return False
            for left, right in zip(first, second):
                if left != right:
                    edges.add((left, right))
                    break

        positions = {char: index for index, char in enumerate(actual)}
        return all(positions[left] < positions[right] for left, right in edges)

    def _deep_approx_equal(self, actual: Any, expected: Any, tol: float = 1e-6) -> bool:
        """Recursively compare nested structures with float tolerance.

        Args:
            actual: Actual value
            expected: Expected value
            tol: Float comparison tolerance

        Returns:
            True if structures are approximately equal
        """
        if isinstance(actual, float) and isinstance(expected, (float, int)):
            return abs(actual - float(expected)) < tol
        if isinstance(actual, (float, int)) and isinstance(expected, float):
            return abs(float(actual) - expected) < tol
        if isinstance(actual, (list, tuple)) and isinstance(expected, (list, tuple)):
            if len(actual) != len(expected):
                return False
            return all(
                self._deep_approx_equal(a, e, tol) for a, e in zip(actual, expected)
            )
        if isinstance(actual, dict) and isinstance(expected, dict):
            if set(actual.keys()) != set(expected.keys()):
                return False
            return all(
                self._deep_approx_equal(actual[k], expected[k], tol) for k in actual
            )
        return actual == expected
