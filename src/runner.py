"""Main benchmark runner."""

import re
import time
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Empty, Queue
from typing import Any, Callable, Dict, List, Optional
from tqdm import tqdm

from .benchmark_completion import is_output_limited
from .benchmark_policy import (
    DEFAULT_BENCHMARK_MODEL,
    DEFAULT_JUDGE_MODEL,
    build_run_metadata,
    fresh_run_count,
    load_metadata,
    validate_allowed_model,
)
from .benchmark_version import (
    BENCHMARK_VERSION_METADATA_KEY,
)
from .database import BenchmarkDatabase
from .benchmark_suite import SUITES, SUITE_METADATA_KEY, validate_execution_suite, validate_suite
from .problem_loader import ProblemLoader, Problem, TestCase
from .problem_hash import (
    metadata_with_problem_hash,
    problem_content_hash,
    problem_hash_from_metadata,
)
from .llm_client import (
    DEFAULT_OPENAI_RESPONSES_REASONING_EFFORT,
    GEMINI_THINKING_LEVELS,
    IncompleteResponseError,
    OpenRouterClient,
    ModelNotFoundError,
    OPENAI_RESPONSES_MODELS,
    ProviderQuotaError,
    is_code_interpreter_model,
    is_openrouter_free_model,
    is_programmatic_tool_calling_model,
    max_output_tokens_for_model,
    normalize_model_name,
    reasoning_effort_for_model,
    temperature_for_model,
)
from .evaluators import (
    QAEvaluator,
    CodingEvaluator,
    AnalysisEvaluator,
    WritingEvaluator,
    ToolsEvaluator,
    BugfixEvaluator,
    ExactEvaluator,
    DatadogQueryEvaluator,
)
from .evaluators.qa_evaluator import TemplateExpectedMatcher


def _usage_from_error(error: Exception) -> Dict[str, Any]:
    usage = getattr(error, "usage", None)
    return usage if isinstance(usage, dict) else {}


def _incomplete_error_message(reason: str) -> str:
    return f"Incomplete response: {reason}"


def _retry_waived(result) -> bool:
    try:
        metadata = result["metadata"]
    except (IndexError, KeyError):
        return False
    return bool(
        metadata
        and '"retry_waived"' in metadata
        and load_metadata(metadata).get("retry_waived") is True
    )


def _with_refusal_error(
    error_message: Optional[str], provider_response: Optional[Dict[str, Any]]
) -> Optional[str]:
    """Prefix provider refusals so empty refused answers do not read as wrong answers."""
    if not provider_response or provider_response.get("stop_reason") != "refusal":
        return error_message
    category = (provider_response.get("stop_details") or {}).get("category")
    refusal = f"Refusal (category: {category or 'unspecified'})"
    return f"{refusal}\n{error_message}" if error_message else refusal


def _metadata_with_provider_response(
    metadata_json: Optional[str], provider_response: Optional[Dict[str, Any]]
) -> Optional[str]:
    if not provider_response:
        return metadata_json
    metadata = json.loads(metadata_json) if metadata_json else {}
    if not isinstance(metadata, dict):
        return metadata_json
    return json.dumps({**metadata, "provider_response": provider_response})


def _parse_partial_json_answers(response: str) -> List[Any]:
    """Return fully emitted answers from a truncated structured-output array."""
    match = re.search(r'"answers"\s*:\s*\[', response)
    if not match:
        return []

    decoder = json.JSONDecoder()
    answers = []
    index = match.end()
    while index < len(response):
        while index < len(response) and response[index] in " \t\r\n,":
            index += 1
        if index >= len(response) or response[index] == "]":
            break
        try:
            answer, index = decoder.raw_decode(response, index)
        except json.JSONDecodeError:
            break
        answers.append(answer)
    return answers


def _usage_fields(usage: Dict[str, Any]) -> Dict[str, Any]:
    input_tokens = usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0
    output_tokens = usage.get("output_tokens", usage.get("completion_tokens", 0)) or 0
    return {
        "prompt_tokens": input_tokens,
        "completion_tokens": output_tokens,
        "total_tokens": usage.get("total_tokens", 0) or (input_tokens + output_tokens),
        "input_tokens": input_tokens,
        "cached_input_tokens": usage.get("cached_input_tokens", 0) or 0,
        "output_tokens": output_tokens,
        "reasoning_tokens": usage.get("reasoning_tokens", 0) or 0,
        "cost": usage.get("cost", 0.0) or 0.0,
        "token_details_available": bool(usage.get("token_details_available", False)),
    }


def _add_usage(total: Dict[str, Any], usage: Dict[str, Any]) -> None:
    fields = _usage_fields(usage)
    had_tokens = total["total_tokens"] > 0
    has_tokens = fields["total_tokens"] > 0
    for field, value in fields.items():
        if field == "token_details_available":
            continue
        total[field] += value
    if has_tokens:
        total["token_details_available"] = (
            fields["token_details_available"]
            if not had_tokens
            else total["token_details_available"] and fields["token_details_available"]
        )


class BenchmarkRunner:
    """Runs benchmarks and manages evaluation."""

    # Default timeout and retry settings
    DEFAULT_MAX_TOKENS = 131072
    DEFAULT_MAX_WORKERS = 64
    DEFAULT_PROBLEM_TIMEOUT = 1800  # fallback for non-OpenAI providers
    DEFAULT_PROBLEM_RETRIES = 2  # number of retries on timeout
    DEFAULT_RETRY_DELAY = 10  # seconds to wait between retries
    DEFAULT_REQUEST_DELAY = 0.0  # minimum seconds between problem starts
    DEFAULT_REASONING_EFFORT = DEFAULT_OPENAI_RESPONSES_REASONING_EFFORT
    CONSECUTIVE_ERROR_ABORT_THRESHOLD = 10  # abort if this many errors in a row
    CODING_ASSISTANT_PREFILL = "```python\n"
    CEREBRAS_MAX_WORKERS = 1
    REASONING_ONLY_REPAIR_TOKEN_CEILING = 65536
    REASONING_ONLY_MAX_OVERHEAD_TOKENS = 16

    def __init__(
        self,
        model: str = DEFAULT_BENCHMARK_MODEL,
        api_key: Optional[str] = None,
        problems_dir: str = "problems",
        extra_problems_dirs: Optional[List[str]] = None,
        db_path: str = ":memory:",
        temperature: float = 0.0,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        max_workers: Optional[int] = DEFAULT_MAX_WORKERS,
        problem_timeout: Optional[int] = None,
        problem_retries: int = DEFAULT_PROBLEM_RETRIES,
        retry_delay: int = DEFAULT_RETRY_DELAY,
        request_delay: float = DEFAULT_REQUEST_DELAY,
        judge_model: Optional[str] = None,
        reasoning_effort: Optional[str] = DEFAULT_REASONING_EFFORT,
        anthropic_task_budget: Optional[int] = None,
        openai_background: Optional[bool] = None,
        enforce_execution_policy: bool = True,
        suite: str = "v1",
    ):
        """Initialize benchmark runner.

        Args:
            model: Allowed benchmark model identifier
            api_key: Optional provider API key override
            problems_dir: Directory containing problem files
            db_path: SQLite database path or :memory:
            temperature: Sampling temperature for model
            max_tokens: Maximum tokens for model responses
            max_workers: Maximum number of parallel workers
            problem_timeout: Seconds per problem; 0 disables the deadline. None
                defaults to unlimited for direct OpenAI and 1800s otherwise.
            problem_retries: Number of retries on timeout
            retry_delay: Seconds to wait between retries (default: 5)
            request_delay: Minimum seconds between problem starts
            judge_model: Model to use as LLM judge for writing evaluation
                         (default: openai/gpt-6-luna:low)
            reasoning_effort: OpenAI Responses reasoning effort, or None to omit it
            anthropic_task_budget: Model-visible advisory token budget
            openai_background: Override automatic background execution for
                uncapped direct OpenAI requests.
            enforce_execution_policy: Enforce allowed models and fresh-run budget
        """
        if enforce_execution_policy:
            validate_allowed_model(model)
        effective_judge_model = judge_model or DEFAULT_JUDGE_MODEL
        if enforce_execution_policy:
            validate_allowed_model(effective_judge_model, role="judge")

        self.model = model
        self.suite = validate_suite(suite)
        if enforce_execution_policy:
            validate_execution_suite(self.suite)
        self.temperature = temperature_for_model(model, temperature)
        self.max_tokens = max_output_tokens_for_model(model, max_tokens)
        self.max_workers = max_workers
        if model.startswith("cerebras/") and self.max_workers is not None:
            self.max_workers = min(self.max_workers, self.CEREBRAS_MAX_WORKERS)
        if problem_timeout is None:
            problem_timeout = (
                0 if model in OPENAI_RESPONSES_MODELS else self.DEFAULT_PROBLEM_TIMEOUT
            )
        if problem_timeout < 0:
            raise ValueError("problem_timeout must be non-negative (0 disables it)")
        self.problem_timeout = problem_timeout
        if openai_background and problem_timeout:
            raise ValueError("OpenAI background execution requires --timeout 0")
        self.problem_retries = problem_retries
        self.retry_delay = retry_delay
        self.request_delay = request_delay
        self.judge_model = effective_judge_model
        self.reasoning_effort = reasoning_effort_for_model(model, reasoning_effort)
        self.anthropic_task_budget = anthropic_task_budget
        self.enforce_execution_policy = enforce_execution_policy
        self.supports_structured_outputs = True

        # Let provider timeout return before the outer per-problem timeout. The
        # runner owns retries; retrying inside both layers leaves timed-out
        # request threads running while duplicate attempts start.
        self.client = OpenRouterClient(
            api_key=api_key,
            model=model,
            timeout=max(1, problem_timeout - 5) if problem_timeout else None,
            max_retries=1,
            initial_backoff=2.0,
            max_backoff=120.0,
            reasoning_effort=self.reasoning_effort,
            anthropic_task_budget=self.anthropic_task_budget,
            **(
                {"openai_background": openai_background}
                if openai_background is not None
                else {}
            ),
        )
        self.openai_background = getattr(self.client, "openai_background", False)
        self.code_interpreter = self.client.code_interpreter
        self.programmatic_tool_calling = self.client.programmatic_tool_calling
        self.loader = ProblemLoader(
            problems_dir=problems_dir,
            suite=self.suite,
            extra_problems_dirs=extra_problems_dirs,
        )
        self.db = BenchmarkDatabase(db_path=db_path)

        # Thread lock for database writes (SQLite is thread-safe but we want ordered writes)
        self.db_lock = threading.Lock()
        self._request_slot_lock = threading.Lock()
        self._last_request_started_at = 0.0

        # Initialize evaluators
        self.evaluators = {
            "qa": QAEvaluator(judge_model=effective_judge_model),
            "coding": CodingEvaluator(),
            "analysis": AnalysisEvaluator(),
            "writing": WritingEvaluator(judge_model=effective_judge_model),
            "tools": ToolsEvaluator(),
            "bugfix": BugfixEvaluator(),
            "exact": ExactEvaluator(),
            "datadog_query": DatadogQueryEvaluator(),
        }

    def _assistant_prefill_for_problem(self, problem: Problem) -> Optional[str]:
        if problem.type == "coding" and self.client.provider not in {
            "anthropic",
            "xai_responses",
        }:
            return self.CODING_ASSISTANT_PREFILL
        return None

    def run_benchmark(
        self,
        problem_types: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        problem_names: Optional[List[str]] = None,
        limit: Optional[int] = None,
        continue_run: bool = False,
        missing_only: bool = False,
        run_id: Optional[int] = None,
        verbose: bool = True,
        on_fresh_run_reserved: Optional[Callable[[int], None]] = None,
        on_result_recorded: Optional[Callable[[int, int], None]] = None,
        keep_output_limited: bool = False,
        output_limited_only: bool = False,
    ) -> int:
        """Run the benchmark.

        Args:
            problem_types: List of problem types to run (None = all)
            categories: List of categories to run (None = all)
            problem_names: Exact problem names to run (None = all)
            limit: Maximum number of problems to run (None = all)
            continue_run: Resume/repair an existing run for this model
            missing_only: Retry only missing or invalidated results during repair
            keep_output_limited: Keep scored output limits when repairing provider failures
            output_limited_only: Retry only active results that reached the output limit
            run_id: Specific run ID to resume/repair
            verbose: Print detailed results
            on_fresh_run_reserved: Persist fresh-run reservation before API requests
            on_result_recorded: Persist progress after each finalized result

        Returns:
            Run ID
        """
        if getattr(self, "enforce_execution_policy", False):
            validate_execution_suite(getattr(self, "suite", "v1"))
        # Load problems
        print(f"Loading problems from {self.loader.problems_dir}...")
        all_problems = self.loader.load_all_problems()
        problem_hashes = {
            problem.name: problem_content_hash(problem) for problem in all_problems
        }

        if not all_problems:
            print("No problems found!")
            return -1
        if missing_only and not continue_run:
            raise ValueError("missing_only requires continue_run")
        if output_limited_only and (
            not continue_run or missing_only or keep_output_limited
        ):
            raise ValueError(
                "output_limited_only requires continue_run without other retry filters"
            )

        # Filter problems
        problems = self._filter_problems(
            all_problems, problem_types, categories, problem_names
        )

        if limit:
            problems = problems[:limit]

        print(f"Running benchmark with {len(problems)} problems on model: {self.model}")

        # Determine number of workers
        if self.max_workers is None:
            max_workers = min(self.DEFAULT_MAX_WORKERS, len(problems))
        else:
            max_workers = self.max_workers

        if not 1 <= max_workers <= self.DEFAULT_MAX_WORKERS:
            raise ValueError(
                f"max_workers must be between 1 and {self.DEFAULT_MAX_WORKERS}"
            )
        request_delay = getattr(self, "request_delay", self.DEFAULT_REQUEST_DELAY)
        if request_delay < 0:
            raise ValueError("request_delay must be non-negative")

        if max_workers > 1:
            print(f"Running in parallel with {max_workers} workers")

        requested_run_id = run_id
        run_row = (
            self.db.get_run(run_id)
            if continue_run and run_id is not None
            else self.db.get_latest_run_for_model(
                self.model, getattr(self, "suite", "v1")
            )
        )
        if (
            continue_run
            and run_row is not None
            and run_row["benchmark_suite"] != getattr(self, "suite", "v1")
        ):
            raise ValueError(
                f"Run {run_row['id']} belongs to suite {run_row['benchmark_suite']}, not {getattr(self, 'suite', 'v1')}"
            )
        if (
            continue_run
            and run_row is not None
            and run_row["model_name"] != normalize_model_name(self.model)
        ):
            raise ValueError(
                f"Run {run_row['id']} is for model {run_row['model_name']}, not {self.model}"
            )

        settings = {
            BENCHMARK_VERSION_METADATA_KEY: SUITES[getattr(self, "suite", "v1")][
                "corpus_revision"
            ],
            SUITE_METADATA_KEY: getattr(self, "suite", "v1"),
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "problem_types": problem_types,
            "categories": categories,
            "max_workers": max_workers,
            "problem_timeout": self.problem_timeout,
            "problem_retries": self.problem_retries,
            "retry_delay": self.retry_delay,
            "request_delay": request_delay,
            "missing_only": missing_only,
            "judge_model": getattr(self, "judge_model", None),
            "reasoning_effort": getattr(
                self, "reasoning_effort", self.DEFAULT_REASONING_EFFORT
            ),
            "anthropic_task_budget": getattr(self, "anthropic_task_budget", None),
            "openai_background": getattr(self, "openai_background", False),
            "code_interpreter": getattr(
                self, "code_interpreter", is_code_interpreter_model(self.model)
            ),
            "programmatic_tool_calling": getattr(
                self,
                "programmatic_tool_calling",
                is_programmatic_tool_calling_model(self.model),
            ),
        }
        raw_metadata = run_row["metadata"] if run_row is not None else None
        if getattr(self.client, "provider", None) == "vertex":
            settings["provider"] = "vertex"
        if self.model in GEMINI_THINKING_LEVELS:
            level = GEMINI_THINKING_LEVELS[self.model]
            if (
                continue_run
                and run_row is not None
                and load_metadata(raw_metadata).get("gemini_thinking_level") != level
            ):
                raise ValueError(
                    f"{self.model} run has no verified thinking level. "
                    "Start a fresh execution instead of --continue."
                )
            settings["gemini_thinking_level"] = level
        consume_fresh_run = not continue_run or run_row is None
        if getattr(self, "enforce_execution_policy", False):
            validate_allowed_model(self.model)
            validate_allowed_model(
                getattr(self, "judge_model", DEFAULT_JUDGE_MODEL),
                role="judge",
            )
            metadata = build_run_metadata(
                raw_metadata,
                settings,
                consume_fresh_run=consume_fresh_run,
                fresh_run_count_floor=max(
                    (fresh_run_count(row["metadata"])
                     for suite in SUITES
                     for row in self.db.get_model_history(self.model, suite=suite)),
                    default=0,
                ),
            )
        else:
            merged_metadata = load_metadata(raw_metadata)
            merged_metadata.update(settings)
            metadata = json.dumps(merged_metadata)

        if output_limited_only:
            if run_row is None:
                raise ValueError("Output limit repair requires an existing run")
            run_id = run_row["id"]
            active_results = self.db.get_active_result_map(run_id)
            problems = [
                problem
                for problem in problems
                if problem.name in active_results
                and is_output_limited(active_results[problem.name]["error_message"])
            ]
            if not problems:
                print(f"Run {run_id} has no matching results at the output limit")
                return run_id
            for problem in problems:
                if (
                    problem_hash_from_metadata(active_results[problem.name]["metadata"])
                    != problem_hashes[problem.name]
                ):
                    raise ValueError(f"Cannot repair changed problem '{problem.name}'")
            print(f"Retrying {len(problems)} output-limited results in run {run_id}")

        # Pre-flight: validate model exists after policy checks, before consuming slot.
        print("Validating model availability...")
        try:
            if is_openrouter_free_model(getattr(self.client, "api_model", self.model)):
                self.client.validate_model(skip_free_fallback=True)
            else:
                self.client.validate_model()
            print(f"✓ Model '{self.model}' is available")
        except ModelNotFoundError as e:
            print(f"\n✗ ABORTED: {e}")
            print("Skipping benchmark for this model.")
            return -1

        if continue_run and not output_limited_only:
            if run_row is None:
                run_id = self.db.create_run(self.model, metadata)
                print(
                    f"Created run {run_id} for --continue because no existing run was found"
                )
            else:
                run_id = run_row["id"]
                self.db.update_run_metadata(run_id, metadata)
                if requested_run_id is None:
                    print(f"Continuing latest run {run_id} for model {self.model}")
                dropped_count = self.db.invalidate_results_not_in_problem_names(
                    run_id,
                    {problem.name for problem in all_problems},
                    "Problem removed from benchmark corpus",
                )
                if dropped_count:
                    print(
                        f"Dropped {dropped_count} obsolete active result(s) removed from corpus"
                    )
                updated_weights = self.db.update_active_result_weights(
                    run_id,
                    {problem.name: problem.weight for problem in all_problems},
                )
                if updated_weights:
                    print(
                        f"Updated {updated_weights} active result weight(s) from current problem corpus"
                    )
                active_results_by_problem = self.db.get_active_result_map(run_id)
                adopted_hashes = 0
                for problem_name, result in active_results_by_problem.items():
                    if (
                        problem_name in problem_hashes
                        and problem_hash_from_metadata(result["metadata"]) is None
                    ):
                        self.db.update_result_metadata(
                            result["id"],
                            metadata_with_problem_hash(
                                result["metadata"], problem_hashes[problem_name]
                            ),
                        )
                        adopted_hashes += 1
                if adopted_hashes:
                    print(
                        f"Adopted current content hash for {adopted_hashes} legacy active result(s)"
                    )
                    active_results_by_problem = self.db.get_active_result_map(run_id)

                changed_problem_names = {
                    problem.name
                    for problem in problems
                    if (
                        (result := active_results_by_problem.get(problem.name))
                        is not None
                        and problem_hash_from_metadata(result["metadata"])
                        != problem_hashes[problem.name]
                    )
                }
                original_count = len(problems)
                if missing_only:
                    problems = [
                        problem
                        for problem in problems
                        if active_results_by_problem.get(problem.name) is None
                        or problem.name in changed_problem_names
                    ]
                    retry_scope = "missing, invalidated, or content-changed"
                else:
                    problems = [
                        problem
                        for problem in problems
                        if (
                            problem.name in changed_problem_names
                            or self._result_needs_retry(
                                active_results_by_problem.get(problem.name),
                                keep_output_limited=keep_output_limited,
                            )
                        )
                    ]
                    retry_scope = (
                        "missing, invalidated, content-changed, or bad "
                        "terminations/timeouts"
                    )
                print(
                    f"Continuing run {run_id}: {len(problems)}/{original_count} problems need retry "
                    f"({retry_scope})"
                )
        elif not continue_run:
            run_id = self.db.create_run(self.model, metadata)
            invalidated = self.db.reset_run_for_fresh_execution(
                run_id,
                metadata,
                "Superseded by fresh benchmark run",
            )
            print(f"Using canonical run {run_id} for model {self.model}")
            if invalidated:
                print(f"Reset {invalidated} prior active result(s) for fresh run")

        if consume_fresh_run and on_fresh_run_reserved is not None:
            on_fresh_run_reserved(run_id)

        if continue_run and not problems:
            stats = self.db.recompute_run(run_id)
            self._print_run_summary(run_id, [dict(row) for row in stats["rows"]])
            return run_id

        # Track consecutive errors for early abort
        consecutive_errors = 0
        consecutive_errors_lock = threading.Lock()
        recorded_count = 0
        preserved_count = 0

        # Run problems in parallel with progress bar
        results = []
        results_lock = threading.Lock()

        def run_problem_attempt(problem: Problem) -> Dict[str, Any]:
            """Run one problem attempt without recording it."""
            self._wait_for_request_slot()
            result = self._run_problem(problem, verbose=False)

            # Track consecutive errors for early abort
            with consecutive_errors_lock:
                nonlocal consecutive_errors
                if result.get("error_message") and "API error" in result.get(
                    "error_message", ""
                ):
                    consecutive_errors += 1
                    if consecutive_errors >= self.CONSECUTIVE_ERROR_ABORT_THRESHOLD:
                        raise ModelNotFoundError(
                            f"Aborting: {consecutive_errors} consecutive API errors. "
                            f"Last error: {result['error_message']}"
                        )
                else:
                    consecutive_errors = 0  # Reset on success

            return result

        def record_result(result: Dict[str, Any]) -> None:
            """Save a finalized result exactly once."""
            nonlocal recorded_count, preserved_count
            result_metadata = result.get("metadata")
            if output_limited_only:
                error_message = result.get("error_message") or ""
                if not is_output_limited(error_message) and self._result_is_incomplete(
                    result
                ):
                    with results_lock:
                        preserved_count += 1
                        results.append(result)
                    reason = (
                        error_message.splitlines()[0]
                        if error_message
                        else "incomplete response"
                    )
                    print(f"Kept prior result for {result['problem_name']} after {reason}")
                    return
                result_metadata = load_metadata(result_metadata)
                result_metadata["max_tokens"] = self.max_tokens
            if getattr(self.client, "provider", None) == "openai_responses":
                result_metadata = load_metadata(result_metadata)
                result_metadata["openai_background"] = (
                    self.openai_background
                    and result["problem_type"] != "tools"
                    and not self.client.code_interpreter
                    and not self.client.programmatic_tool_calling
                )
            if getattr(self, "anthropic_task_budget", None) is not None:
                # Continue passes overwrite run settings, so keep per-row provenance.
                result_metadata = load_metadata(result_metadata)
                result_metadata["anthropic_task_budget"] = self.anthropic_task_budget
            # Save result to database (thread-safe)
            with self.db_lock:
                self.db.invalidate_results(
                    run_id,
                    result["problem_name"],
                    (
                        "Superseded by benchmark retry"
                        if not continue_run
                        else "Superseded by --continue retry"
                    ),
                )
                self.db.save_result(
                    run_id=run_id,
                    problem_name=result["problem_name"],
                    problem_type=result["problem_type"],
                    category=result["category"],
                    prompt=result["prompt"],
                    response=result["response"],
                    expected=result["expected"],
                    passed=result["passed"],
                    score=result["score"],
                    weight=result["weight"],
                    error_message=result["error_message"],
                    execution_time=result["execution_time"],
                    prompt_tokens=result["prompt_tokens"],
                    completion_tokens=result["completion_tokens"],
                    total_tokens=result["total_tokens"],
                    input_tokens=result.get("input_tokens"),
                    cached_input_tokens=result.get("cached_input_tokens", 0),
                    output_tokens=result.get("output_tokens"),
                    reasoning_tokens=result.get("reasoning_tokens", 0),
                    token_details_available=result.get(
                        "token_details_available", False
                    ),
                    cost=result.get("cost", 0.0),
                    metadata=metadata_with_problem_hash(
                        result_metadata,
                        problem_hashes[result["problem_name"]],
                    ),
                )
                recorded_count += 1
                if on_result_recorded is not None:
                    try:
                        on_result_recorded(run_id, recorded_count)
                    except Exception as error:
                        print(f"⚠ Progress checkpoint failed: {error}")

            # Thread-safe append to results
            with results_lock:
                results.append(result)

        def run_with_retry(problem: Problem, attempt: int = 0) -> Dict[str, Any]:
            """Run a problem with timeout and retry logic."""
            effective_timeout = self._effective_problem_timeout(problem)

            def retry_problem() -> Dict[str, Any]:
                if self.retry_delay > 0:
                    time.sleep(self.retry_delay)
                return run_with_retry(problem, attempt + 1)

            task_key = (problem.name, attempt)
            with active_attempts_lock:
                active_attempts[task_key] = (problem, time.time(), attempt)

            outcome: Queue[tuple[bool, Any]] = Queue(maxsize=1)

            def invoke_problem() -> None:
                try:
                    outcome.put((True, run_problem_attempt(problem)))
                except Exception as error:
                    outcome.put((False, error))

            attempt_thread = threading.Thread(
                target=invoke_problem,
                name=f"brumark-attempt-{problem.name}-{attempt}",
                daemon=True,
            )
            attempt_started = time.monotonic()
            attempt_thread.start()
            try:
                try:
                    succeeded, value = outcome.get(timeout=effective_timeout)
                    if not succeeded:
                        raise value
                    result = value
                    if (
                        attempt < self.problem_retries
                        and self._is_retryable_termination(
                            result.get("error_message") or ""
                        )
                    ):
                        return retry_problem()
                    record_result(result)
                    return result
                except Empty:
                    if attempt < self.problem_retries:
                        return retry_problem()
                    else:
                        # All retries exhausted, return timeout error
                        error_result = {
                            "problem_name": problem.name,
                            "problem_type": problem.type,
                            "category": problem.category,
                            "prompt": problem.problem_text,
                            "response": None,
                            "expected": self._build_expected(problem),
                            "passed": False,
                            "score": 0.0,
                            "weight": problem.weight,
                            "error_message": f"Timeout after {self.problem_retries + 1} attempts ({effective_timeout}s each)",
                            "execution_time": effective_timeout
                            * (self.problem_retries + 1),
                            **_usage_fields({}),
                        }
                        record_result(error_result)
                        return error_result
                except BaseException as error:
                    error.execution_time = time.monotonic() - attempt_started
                    if (
                        attempt < self.problem_retries
                        and self._is_retryable_termination(f"Unexpected error: {error}")
                    ):
                        return retry_problem()
                    raise
            finally:
                with active_attempts_lock:
                    active_attempts.pop(task_key, None)

        # Print verbose failures after parallel execution
        failed_problems = []

        # Track actively executing attempts for status reporting.
        active_attempts = {}  # (problem_name, attempt) -> (problem, start_time, attempt)
        active_attempts_lock = threading.Lock()
        status_stop_event = threading.Event()

        def status_reporter():
            """Background thread to report actively executing attempts periodically."""
            while not status_stop_event.wait(30):  # Check every 30 seconds
                with active_attempts_lock:
                    if active_attempts:
                        now = time.time()
                        task_info = []
                        for prob, start, attempt in active_attempts.values():
                            elapsed = now - start
                            retry_label = f", retry {attempt}" if attempt > 0 else ""
                            task_info.append(
                                f"{prob.name} ({elapsed:.0f}s{retry_label})"
                            )
                        if task_info:
                            visible_tasks = task_info[:12]
                            if len(task_info) > len(visible_tasks):
                                visible_tasks.append(
                                    f"... {len(task_info) - len(visible_tasks)} more"
                                )
                            tqdm.write(
                                f"\n⏳ Active attempts ({len(task_info)}): {', '.join(visible_tasks)}"
                            )

        # Start status reporter thread
        status_thread = threading.Thread(target=status_reporter, daemon=True)
        status_thread.start()

        executor = ThreadPoolExecutor(max_workers=max_workers)
        quota_abort: ProviderQuotaError | None = None
        try:
            # Submit all problems using run_with_retry for timeout handling
            future_to_problem = {}
            for problem in problems:
                future = executor.submit(run_with_retry, problem)
                future_to_problem[future] = problem

            # Process completed futures with progress bar
            with tqdm(
                total=len(problems), desc="Running benchmark", unit="problem"
            ) as pbar:
                for future in as_completed(future_to_problem):
                    problem = future_to_problem[future]

                    try:
                        result = future.result()
                        if not result["passed"]:
                            failed_problems.append((problem, result))
                    except ProviderQuotaError as e:
                        tqdm.write(f"\n✗ EARLY ABORT: {e}")
                        quota_abort = e
                        break
                    except Exception as e:
                        # Handle unexpected errors
                        usage = _usage_from_error(e)
                        error_result = {
                            "problem_name": problem.name,
                            "problem_type": problem.type,
                            "category": problem.category,
                            "prompt": problem.problem_text,
                            "response": None,
                            "expected": self._build_expected(problem),
                            "passed": False,
                            "score": 0.0,
                            "weight": problem.weight,
                            "error_message": f"Unexpected error: {str(e)}",
                            "execution_time": getattr(e, "execution_time", 0),
                            **_usage_fields(usage),
                        }
                        record_result(error_result)
                        failed_problems.append((problem, error_result))

                    # Update progress bar
                    with results_lock:
                        passed_count = sum(1 for r in results if r["passed"])
                        failed_count = len(results) - passed_count
                    pbar.update(1)
                    pbar.set_postfix({"passed": passed_count, "failed": failed_count})
        except (ModelNotFoundError, ProviderQuotaError) as e:
            tqdm.write(f"\n✗ EARLY ABORT: {e}")
            if isinstance(e, ProviderQuotaError):
                quota_abort = e
        finally:
            executor.shutdown(wait=output_limited_only, cancel_futures=True)
            # Stop the status reporter thread
            status_stop_event.set()
            status_thread.join(timeout=1)

        # Always finalize the run, even if we aborted early
        if quota_abort is not None:
            if output_limited_only:
                if recorded_count:
                    self.db.recompute_run(run_id)
                return -1
            self.db.recompute_run(run_id, completed=False)
            if not results:
                print(
                    "\n✗ Benchmark aborted before recording results; run preserved as incomplete"
                )
                return -1 if consume_fresh_run else run_id
            print(
                "\n✗ Benchmark aborted due to provider quota; partial run left incomplete"
            )
            return run_id

        if not results:
            if continue_run:
                stats = self.db.recompute_run(run_id)
                self._print_run_summary(run_id, [dict(row) for row in stats["rows"]])
                return run_id
            # No results at all — mark as failed
            self.db.complete_run(run_id, 0, 0, 0, 0.0, 0.0)
            print(f"\n✗ Benchmark produced no results for {self.model}")
            return run_id

        # Print verbose failures if requested
        if verbose and failed_problems:
            print("\n" + "=" * 60)
            print("FAILED PROBLEMS:")
            print("=" * 60)
            for problem, result in failed_problems:
                print(f"\n✗ FAILED: {problem.name} ({problem.type}/{problem.category})")
                if result.get("error_message"):
                    # Print error message with proper indentation for multi-line messages
                    error_lines = result["error_message"].split("\n")
                    for line in error_lines:
                        print(f"  {line}")
                if result.get("score", 0) > 0:
                    print(f"  Partial credit: {result['score'] * 100:.1f}%")

        if preserved_count:
            print(f"Kept {preserved_count} prior results after incomplete retries.")
            if not recorded_count:
                return -1

        stats = self.db.recompute_run(run_id)
        self._print_run_summary(run_id, [dict(row) for row in stats["rows"]])
        return -1 if preserved_count else run_id

    def _wait_for_request_slot(self) -> None:
        """Pace problem starts for providers with strict request limits."""
        request_delay = getattr(self, "request_delay", self.DEFAULT_REQUEST_DELAY)
        if request_delay <= 0:
            return

        with self._request_slot_lock:
            elapsed = time.monotonic() - self._last_request_started_at
            if elapsed < request_delay:
                time.sleep(request_delay - elapsed)
            self._last_request_started_at = time.monotonic()

    @staticmethod
    def _result_needs_retry(result, *, keep_output_limited: bool = False) -> bool:
        """Return true when a result should be repaired."""
        if result is None:
            return True
        if _retry_waived(result):
            return False

        error_message = (result["error_message"] or "").lower()
        if keep_output_limited and is_output_limited(error_message):
            return False
        response = result["response"]

        if response is None:
            return True

        if (
            response == ""
            and not result["total_tokens"]
            and not result["token_details_available"]
        ):
            return True

        if response == "" and BenchmarkRunner._empty_reasoning_exhausted_output_cap(
            result
        ):
            return True

        completion_tokens = int(result["completion_tokens"] or 0)
        reasoning_tokens = int(result["reasoning_tokens"] or 0)
        if (
            response == ""
            and "max_output_tokens" in error_message
            and reasoning_tokens
            >= completion_tokens - BenchmarkRunner.REASONING_ONLY_MAX_OVERHEAD_TOKENS
            and completion_tokens >= BenchmarkRunner.REASONING_ONLY_REPAIR_TOKEN_CEILING
        ):
            return False

        if BenchmarkRunner._is_retryable_termination(error_message):
            return True

        return False

    @staticmethod
    def _result_is_incomplete(result) -> bool:
        if result is not None and (result["error_message"] or "").lower().startswith(
            "incomplete response:"
        ):
            return not _retry_waived(result)
        return BenchmarkRunner._result_needs_retry(result)

    @staticmethod
    def _empty_reasoning_exhausted_output_cap(result) -> bool:
        completion_tokens = int(result["completion_tokens"] or 0)
        reasoning_tokens = int(result["reasoning_tokens"] or 0)
        if (
            completion_tokens <= 0
            or reasoning_tokens
            < completion_tokens - BenchmarkRunner.REASONING_ONLY_MAX_OVERHEAD_TOKENS
        ):
            return False
        if completion_tokens >= BenchmarkRunner.REASONING_ONLY_REPAIR_TOKEN_CEILING:
            return False

        max_tokens = None
        try:
            metadata = json.loads(result["metadata"] or "{}")
            max_tokens = int(metadata.get("max_tokens") or 0) or None
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            max_tokens = None

        if max_tokens is not None:
            return completion_tokens >= max_tokens

        return completion_tokens >= 8192

    @staticmethod
    def _is_retryable_termination(error_message: str) -> bool:
        """Return true when a failure looks like timeout/provider/internal noise."""
        error_message = error_message.lower()
        retryable_prefixes = (
            "api error:",
            "cancelled",
            "incomplete response:",
            "timeout after",
            "unexpected error:",
            "tool environment error:",
        )
        if error_message.startswith(retryable_prefixes):
            return True

        if error_message.startswith("passed "):
            # Expected and actual answers are quoted in grading diagnostics.
            # Their text must not turn a scored mismatch into a provider retry.
            error_message = re.sub(
                r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"",
                "",
                error_message,
            )

        retryable_fragments = (
            "api error:",
            "incomplete response:",
            "max_output_tokens",
            "tool environment error:",
            "rate limited",
            "upstream error",
            "deadline_exceeded",
            "deadline exceeded",
            "deadline expired",
            "unavailable",
            "high demand",
            "http 499",
            "http 429",
            "http 500",
            "http 502",
            "http 503",
            "http 504",
            "internal error",
            "could not decode header",
            "execution process failed to start",
            "connection error",
            "connection refused",
        )
        return any(fragment in error_message for fragment in retryable_fragments)

    def _effective_problem_timeout(self, problem: Problem) -> Optional[int]:
        """Return outer benchmark timeout without consuming evaluator-local settings."""
        if self.problem_timeout == 0:
            return None
        effective_timeout = self.problem_timeout
        if problem.metadata and "problem_timeout" in problem.metadata:
            try:
                effective_timeout = int(problem.metadata["problem_timeout"])
            except (ValueError, TypeError):
                pass
        return effective_timeout or None

    def _print_run_summary(self, run_id: int, results: List[Dict[str, Any]]) -> None:
        """Print and score a run from active result rows."""
        if not results:
            print("\n✗ Benchmark produced no active results")
            return

        total_problems = len(results)
        total_passed = sum(1 for r in results if r["passed"])
        total_failed = total_problems - total_passed

        total_weighted_score = sum(
            (r["score"] or 0.0) * (r["weight"] or 0.0) for r in results
        )
        total_weight = sum(r["weight"] or 0.0 for r in results)
        score = (total_weighted_score / total_weight * 100) if total_weight > 0 else 0.0
        total_points_earned = total_weighted_score
        total_points_possible = total_weight

        total_time = sum(r["execution_time"] or 0.0 for r in results)
        avg_time = total_time / total_problems if total_problems > 0 else 0.0
        total_tokens_used = sum(r["total_tokens"] or 0 for r in results)
        avg_tokens = total_tokens_used / total_problems if total_problems > 0 else 0.0
        total_cost = sum(r.get("cost") or 0.0 for r in results)

        print("\n" + "=" * 60)
        print(f"BENCHMARK RESULTS - Run ID: {run_id}")
        print("=" * 60)
        print(f"Model: {self.model}")
        print(f"Total Problems: {total_problems}")
        print(f"Passed: {total_passed} ({total_passed / total_problems * 100:.1f}%)")
        print(f"Failed: {total_failed} ({total_failed / total_problems * 100:.1f}%)")
        print(f"Overall Score: {score:.2f}%")
        if total_weight != total_problems:
            print(
                f"Points: {total_points_earned:.1f}/{total_points_possible:.1f} ({score:.2f}%)"
            )
        print("\nPerformance:")
        print(f"  Total Time: {total_time:.2f}s")
        print(f"  Avg Time/Problem: {avg_time:.2f}s")
        print(f"  Total Tokens: {total_tokens_used:,}")
        print(f"  Avg Tokens/Problem: {avg_tokens:.0f}")
        if total_cost > 0:
            print(f"  Total Cost: ${total_cost:.6f}")
            print(f"  Avg Cost/Problem: ${total_cost / total_problems:.6f}")

        print("\nBreakdown by Type:")
        stats_by_type = {}
        for result in results:
            ptype = result["problem_type"]
            if ptype not in stats_by_type:
                stats_by_type[ptype] = {"total": 0, "passed": 0}
            stats_by_type[ptype]["total"] += 1
            if result["passed"]:
                stats_by_type[ptype]["passed"] += 1

        for ptype, stats in stats_by_type.items():
            rate = stats["passed"] / stats["total"] * 100
            print(
                f"  {ptype.upper()}: {stats['passed']}/{stats['total']} ({rate:.1f}%)"
            )

        print("=" * 60)

    def _filter_problems(
        self,
        problems: List[Problem],
        problem_types: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        problem_names: Optional[List[str]] = None,
    ) -> List[Problem]:
        """Filter problems by type, category, and exact name.

        Args:
            problems: List of all problems
            problem_types: Problem types to include
            categories: Categories to include
            problem_names: Exact problem names to include

        Returns:
            Filtered list of problems
        """
        filtered = problems

        if problem_types:
            filtered = [p for p in filtered if p.type in problem_types]

        if categories:
            filtered = [p for p in filtered if p.category in categories]

        if problem_names:
            selected = set(problem_names)
            filtered = [p for p in filtered if p.name in selected]

        return filtered

    def _run_tools_problem(
        self,
        problem: Problem,
        evaluator,
        system_prompt: str,
        start_time: float,
        verbose: bool,
    ) -> Dict[str, Any]:
        """Run a problem that supports multi-turn tool callbacks using embedded python code."""
        test_cases = problem.test_cases or [None]

        all_passed = True
        total_score = 0.0

        usage_totals = _usage_fields({})

        all_responses = []
        global_error_message = None

        for tc_idx, test_case in enumerate(test_cases):
            tools = []
            tool_callables = {}
            error_message = None

            if problem.tools_code:
                code = problem.tools_code
                if "```" in code:
                    code_match = re.search(
                        r"```(?:python)?\s*\n(.*?)\n```", code, re.DOTALL
                    )
                    if code_match:
                        code = code_match.group(1).strip()

                namespace = {}
                try:
                    # Provide common evaluators/imports automatically for the eval code
                    namespace["Problem"] = Problem
                    namespace["problem"] = problem
                    namespace["test_case"] = test_case
                    exec(code, namespace)
                    for name, item in namespace.items():
                        if callable(item) and hasattr(item, "__tool_schema__"):
                            tools.append(item.__tool_schema__)
                            tool_callables[name] = item
                except Exception as e:
                    error_message = f"Tool environment error: {e}"

            if "submit_answer" not in tool_callables:
                tools.append(
                    {
                        "type": "function",
                        "function": {
                            "name": "submit_answer",
                            "description": "Submit your final confirmed answer once you deduced it.",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "answer": {
                                        "type": "string",
                                        "description": "The final correct answer (number, string, etc).",
                                    }
                                },
                                "required": ["answer"],
                            },
                        },
                    }
                )

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": problem.problem_text},
            ]

            final_answer = None
            verified_answer = None
            turn_count = 0
            max_turns = (
                int(problem.metadata.get("max_turns", 30)) if problem.metadata else 30
            )

            # Stop early if environment failed to build
            if error_message:
                max_turns = 0

            while turn_count < max_turns:
                try:
                    result = self.client.complete_messages(
                        messages=messages,
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        return_usage=True,
                        tools=tools,
                    )

                    content = result.get("content", "")
                    usage = result.get("usage", {})
                    _add_usage(usage_totals, usage)

                    tool_calls = result.get("tool_calls", [])

                    msg_to_append = {"role": "assistant"}
                    if content:
                        msg_to_append["content"] = content
                    if tool_calls:
                        msg_to_append["tool_calls"] = tool_calls
                    messages.append(msg_to_append)

                    if not tool_calls:
                        break

                    for tc in tool_calls:
                        tc_id = tc["id"]
                        fn_name = tc["function"]["name"]
                        try:
                            args = json.loads(tc["function"]["arguments"])
                        except (json.JSONDecodeError, TypeError):
                            args = {}

                        tool_res = ""
                        if fn_name == "submit_answer":
                            ans = args.get("answer")

                            if "submit_answer" in tool_callables:
                                try:
                                    tool_res = str(
                                        tool_callables["submit_answer"](**args)
                                    )
                                    if (
                                        "Error" not in tool_res
                                        and verified_answer is None
                                    ):
                                        final_answer = str(ans)
                                except Exception as e:
                                    tool_res = f"Error calling {fn_name}: {e}"
                            else:
                                if verified_answer is None:
                                    final_answer = str(ans)
                                tool_res = "Answer submitted successfully."
                        elif fn_name in tool_callables:
                            try:
                                # Invoke the dynamically registered tool
                                res = tool_callables[fn_name](**args)
                                tool_res = str(res)
                            except Exception as e:
                                tool_res = f"Error calling {fn_name}: {e}"
                        else:
                            tool_res = f"Error: unknown tool '{fn_name}'"

                        confirmed_answer = evaluator.confirmed_answer(
                            problem,
                            fn_name,
                            args,
                            tool_res,
                        )
                        if confirmed_answer is not None:
                            verified_answer = confirmed_answer
                            final_answer = confirmed_answer

                        tool_message = {
                            "role": "tool",
                            "tool_call_id": tc_id,
                            "name": fn_name,
                            "content": str(tool_res),
                        }
                        if tc.get("_responses_caller") is not None:
                            tool_message["_responses_caller"] = tc["_responses_caller"]
                        messages.append(tool_message)

                    if final_answer is not None:
                        break

                    turn_count += 1

                except ProviderQuotaError:
                    raise
                except Exception as e:
                    error_message = f"API Error: {str(e)}"
                    break

            if final_answer is None and not error_message:
                error_message = (
                    "Model exhausted maximum turns without submitting an answer."
                )

            passed = False
            score = 0.0
            if final_answer:
                # use evaluator logic or hardcoded
                if test_case is not None and hasattr(test_case, "expected_output"):
                    expected = test_case.expected_output
                else:
                    expected = (
                        problem.expected_output
                        if hasattr(problem, "expected_output")
                        else problem.solution
                    )
                    if expected is None and problem.metadata:
                        expected = problem.metadata.get("target_number")
                expected = str(expected)

                if final_answer == expected:
                    passed = True
                    score = 1.0
                else:
                    error_message = f"Expected '{expected}', got '{final_answer}'"

            if not passed:
                all_passed = False
                if not global_error_message:
                    global_error_message = f"Case {tc_idx + 1}: {error_message}"
            total_score += score

            history_str = []
            if len(test_cases) > 1:
                history_str.append(f"\n--- Test Case {tc_idx + 1} ---")
            for m in messages:
                if m["role"] == "system":
                    continue
                if m["role"] == "user":
                    history_str.append(f"User: {m['content']}")
                elif m["role"] == "assistant":
                    s = "Assistant: " + (m.get("content") or "")
                    if "tool_calls" in m:
                        for tc in m["tool_calls"]:
                            s += f"\n[Call {tc['function']['name']}({tc['function']['arguments']})]"
                    history_str.append(s)
                elif m["role"] == "tool":
                    history_str.append(f"Tool {m['name']} returned: {m['content']}")
            all_responses.append("\n".join(history_str))

        execution_time = time.time() - start_time
        final_score = total_score / len(test_cases) if len(test_cases) > 0 else 0.0

        # Output verbosely
        if verbose and not all_passed:
            print(f"\n✗ FAILED: {problem.name} ({problem.type}/{problem.category})")
            if global_error_message:
                print(f"  {global_error_message}")

        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "response": "\n".join(all_responses),
            "expected": "See test cases",
            "passed": all_passed,
            "score": final_score,
            "weight": problem.weight,
            "error_message": global_error_message,
            "execution_time": execution_time,
            **usage_totals,
            "metadata": json.dumps({"test_cases_run": len(test_cases)}),
        }

    def _build_expected(self, problem: Problem) -> str:
        """Build expected value string for a problem.

        For QA/writing problems with test cases, compiles expected outputs.
        For coding problems, returns the solution code.
        For other problems, returns the solution.

        Args:
            problem: Problem object

        Returns:
            Expected value string
        """
        if problem.test_cases and len(problem.test_cases) > 0:
            if problem.type in ("qa", "writing"):
                # For QA/writing, join expected outputs from test cases
                expected_parts = []
                for tc in problem.test_cases:
                    exp = tc.expected_output
                    if isinstance(exp, str):
                        # Take first line of each expected output (primary answer)
                        first_line = exp.strip().split("\n")[0].strip()
                        expected_parts.append(first_line)
                    else:
                        expected_parts.append(str(exp))
                return "\n".join(expected_parts)
        return problem.solution or ""

    def _run_problem(self, problem: Problem, verbose: bool = True) -> Dict[str, Any]:
        """Run a single problem.

        Args:
            problem: Problem to run
            verbose: Print detailed output

        Returns:
            Result dictionary
        """
        start_time = time.time()

        # Get evaluator
        evaluator = self.evaluators.get(problem.type)
        if not evaluator:
            return {
                "problem_name": problem.name,
                "problem_type": problem.type,
                "category": problem.category,
                "prompt": problem.problem_text,
                "response": None,
                "expected": self._build_expected(problem),
                "passed": False,
                "score": 0.0,
                "weight": problem.weight,
                "error_message": f"No evaluator found for type: {problem.type}",
                "execution_time": 0,
                **_usage_fields({}),
            }

        # Get system prompt
        if problem.type == "coding":
            system_prompt = evaluator.get_system_prompt(problem)
        elif problem.type == "qa":
            # Pass problem for potential customization (e.g., spell-checking)
            system_prompt = evaluator.get_system_prompt(problem)
        elif problem.type == "writing":
            # Pass problem for task-specific prompts
            system_prompt = evaluator.get_system_prompt(problem)
        elif problem.type == "bugfix":
            system_prompt = evaluator.get_system_prompt(problem)
        elif problem.type in ("datadog_query", "structured"):
            system_prompt = evaluator.get_system_prompt(problem)
        else:
            system_prompt = evaluator.get_system_prompt()

        # For Q&A and writing problems with test cases, batch them into a single request
        # with clear numbering for easier parsing of responses
        if (
            problem.type in ("qa", "writing")
            and problem.test_cases
            and len(problem.test_cases) > 0
        ):
            return self._run_problem_with_batched_test_cases(
                problem, evaluator, system_prompt, start_time, verbose
            )

        if problem.type == "tools":
            return self._run_tools_problem(
                problem, evaluator, system_prompt, start_time, verbose
            )

        # For other problem types (coding, analysis, etc.), run as before
        prompt = problem.problem_text

        # For coding problems, build a combined prompt that shows what was sent to the model
        if problem.type == "coding":
            full_prompt = f"{system_prompt}\n\n---\n\n{problem.problem_text}"
        elif problem.type == "bugfix":
            full_prompt = f"{system_prompt}\n\n---\n\n{problem.problem_text}"
        elif problem.type == "writing":
            # For writing, show system prompt clearly
            full_prompt = f"=== SYSTEM PROMPT ===\n{system_prompt}\n\n=== USER PROMPT ===\n{problem.problem_text}"
        else:
            full_prompt = prompt

        # Get response from model (with token usage)
        incomplete_reason = None
        provider_response = None
        try:
            assistant_prefill = self._assistant_prefill_for_problem(problem)
            result = self.client.complete(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                return_usage=True,
                assistant_prefill=assistant_prefill,
            )
            response = result["content"]
            usage = result["usage"]
            usage_fields = _usage_fields(usage)
            provider_response = result.get("provider_response")
        except IncompleteResponseError as error:
            response = error.content
            usage_fields = _usage_fields(error.usage)
            incomplete_reason = error.reason
            if not response:
                execution_time = time.time() - start_time
                return {
                    "problem_name": problem.name,
                    "problem_type": problem.type,
                    "category": problem.category,
                    "prompt": prompt,
                    "response": None,
                    "expected": self._build_expected(problem),
                    "passed": False,
                    "score": 0.0,
                    "weight": problem.weight,
                    "error_message": _incomplete_error_message(error.reason),
                    "execution_time": execution_time,
                    **usage_fields,
                }
        except ProviderQuotaError:
            raise
        except Exception as e:
            execution_time = time.time() - start_time
            usage = _usage_from_error(e)
            return {
                "problem_name": problem.name,
                "problem_type": problem.type,
                "category": problem.category,
                "prompt": prompt,
                "response": None,
                "expected": self._build_expected(problem),
                "passed": False,
                "score": 0.0,
                "weight": problem.weight,
                "error_message": f"API error: {str(e)}",
                "execution_time": execution_time,
                **_usage_fields(usage),
            }

        # Evaluate response (now returns score and test case details)
        eval_result = evaluator.evaluate(problem, response)
        if len(eval_result) == 4:
            passed, error_message, score, test_case_details_list = eval_result
        elif len(eval_result) == 3:
            passed, error_message, score = eval_result
            test_case_details_list = None
        else:
            # Backward compatibility if evaluator doesn't return score
            passed, error_message = eval_result
            score = 1.0 if passed else 0.0
            test_case_details_list = None

        if incomplete_reason:
            passed = False
            incomplete_message = _incomplete_error_message(incomplete_reason)
            error_message = (
                f"{incomplete_message}\n{error_message}"
                if error_message
                else incomplete_message
            )

        execution_time = time.time() - start_time

        # Serialize test case details to JSON if present
        # For coding problems, also include the raw prompt in metadata
        if problem.type in ("coding", "bugfix"):
            metadata_obj = {
                "test_case_details_list": test_case_details_list,
                "raw_prompt": full_prompt,
            }
            if assistant_prefill:
                metadata_obj["assistant_prefill"] = assistant_prefill
            metadata_json = json.dumps(metadata_obj)
        elif problem.type == "writing":
            metadata_obj = {
                "test_case_details_list": test_case_details_list,
                "raw_prompt": full_prompt,
                "raw_response": response,
            }
            metadata_json = json.dumps(metadata_obj)
        elif problem.type == "datadog_query":
            metadata_json = json.dumps(
                {"datadog_query_execution": test_case_details_list}
            )
        elif problem.type == "structured":
            metadata_json = json.dumps({
                "test_case_details_list": test_case_details_list,
                "structured_grading": evaluator.provenance(problem),
                "system_prompt": system_prompt,
            })
        elif test_case_details_list:
            metadata_json = json.dumps(
                {"test_case_details_list": test_case_details_list}
            )
        else:
            metadata_json = None

        # Verbose output
        if verbose and not passed:
            print(f"\n✗ FAILED: {problem.name} ({problem.type}/{problem.category})")
            if error_message:
                # Print error message with proper indentation for multi-line messages
                error_lines = error_message.split("\n")
                for line in error_lines:
                    print(f"  {line}")
            if score > 0:
                print(f"  Partial credit: {score * 100:.1f}%")

        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": prompt,  # Store simple problem text for default display
            "response": response,
            "expected": self._build_expected(problem),
            "passed": passed,
            "score": score,
            "weight": problem.weight,
            "error_message": _with_refusal_error(error_message, provider_response),
            "execution_time": execution_time,
            **usage_fields,
            "metadata": _metadata_with_provider_response(
                metadata_json, provider_response
            ),
        }

    def _run_problem_with_separate_test_cases(
        self,
        problem: Problem,
        evaluator,
        system_prompt: str,
        start_time: float,
        verbose: bool,
    ) -> Dict[str, Any]:
        """Run each test case as a separate LLM request to avoid garbled responses.

        Args:
            problem: Problem with test cases
            evaluator: The evaluator instance
            system_prompt: System prompt to use
            start_time: When execution started
            verbose: Print detailed output

        Returns:
            Result dictionary with aggregated results
        """
        all_responses = []
        test_case_details_list = []
        usage_totals = _usage_fields({})
        all_passed = True
        failed_cases = []

        for i, test_case in enumerate(problem.test_cases):
            # Build prompt for this specific test case
            test_input = (
                test_case.input
                if isinstance(test_case.input, str)
                else str(test_case.input)
            )
            prompt_parts = []
            if problem.problem_text:
                prompt_parts.append(problem.problem_text)
            prompt_parts.append(test_input)
            prompt = "\n".join(prompt_parts)

            # Get response from model for this test case
            try:
                result = self.client.complete(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    return_usage=True,
                )
                response = result["content"]
                usage = result["usage"]
                _add_usage(usage_totals, usage)

                all_responses.append(response)

                # Evaluate this single test case
                expected = test_case.expected_output
                if isinstance(expected, str):
                    expected_lines = [
                        line.strip()
                        for line in expected.strip().split("\n")
                        if line.strip()
                    ]
                else:
                    expected_lines = [str(expected)]

                # Check if response matches any of the expected lines (alternatives)
                response_normalized = response.strip().lower()
                case_passed = False
                for exp_line in expected_lines:
                    exp_normalized = exp_line.strip().lower()
                    if self._response_matches_expected(
                        response_normalized, exp_normalized
                    ):
                        case_passed = True
                        break

                test_case_details_list.append(
                    {
                        "case_name": test_case.name or f"case_{i + 1}",
                        "input": test_input,
                        "expected": expected_lines[0] if expected_lines else "",
                        "all_expected": "\n".join(
                            expected_lines
                        ),  # All acceptable answers
                        "actual": response.strip(),
                        "passed": case_passed,
                    }
                )

                if not case_passed:
                    all_passed = False
                    failed_cases.append(
                        (
                            test_case.name or f"case_{i + 1}",
                            expected_lines[0] if expected_lines else "",
                            response.strip(),
                        )
                    )

            except ProviderQuotaError:
                raise
            except Exception as e:
                usage = _usage_from_error(e)
                _add_usage(usage_totals, usage)
                all_responses.append(f"[ERROR: {str(e)}]")
                exp_output = (
                    test_case.expected_output
                    if isinstance(test_case.expected_output, str)
                    else str(test_case.expected_output)
                )
                test_case_details_list.append(
                    {
                        "case_name": test_case.name or f"case_{i + 1}",
                        "input": test_input,
                        "expected": (
                            exp_output.split("\n")[0].strip() if exp_output else ""
                        ),
                        "all_expected": exp_output,  # All acceptable answers
                        "actual": f"[ERROR: {str(e)}]",
                        "passed": False,
                    }
                )
                all_passed = False
                failed_cases.append(
                    (test_case.name or f"case_{i + 1}", "N/A", f"API error: {str(e)}")
                )

        execution_time = time.time() - start_time

        # Calculate score based on passed/total test cases
        passed_count = sum(1 for tc in test_case_details_list if tc["passed"])
        total_count = len(test_case_details_list)
        score = passed_count / total_count if total_count > 0 else 0.0

        # Build error message for failed cases
        error_message = None
        if failed_cases:
            error_parts = []
            for case_name, expected, actual in failed_cases:
                error_parts.append(
                    f"{case_name}: expected '{expected}', got '{actual}'"
                )
            error_message = "\n".join(error_parts)

        # Combine all responses
        combined_response = "\n---\n".join(all_responses)

        # Serialize test case details to JSON
        test_case_details = json.dumps(
            {"test_case_details_list": test_case_details_list}
        )

        # Verbose output
        if verbose and not all_passed:
            print(f"\n✗ FAILED: {problem.name} ({problem.type}/{problem.category})")
            if error_message:
                error_lines = error_message.split("\n")
                for line in error_lines:
                    print(f"  {line}")
            if score > 0:
                print(f"  Partial credit: {score * 100:.1f}%")

        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": problem.problem_text,
            "response": combined_response,
            "expected": self._build_expected(problem),
            "passed": all_passed,
            "score": score,
            "weight": problem.weight,
            "error_message": error_message,
            "execution_time": execution_time,
            **usage_totals,
            "metadata": test_case_details,
        }

    def _run_problem_with_batched_test_cases(
        self,
        problem: Problem,
        evaluator,
        system_prompt: str,
        start_time: float,
        verbose: bool,
    ) -> Dict[str, Any]:
        """Run all test cases in a SINGLE batched LLM request (cost-efficient).

        Builds a numbered prompt with all test cases, then parses numbered responses.

        Args:
            problem: Problem with test cases
            evaluator: The evaluator instance
            system_prompt: System prompt to use
            start_time: When execution started
            verbose: Print detailed output

        Returns:
            Result dictionary with per-test-case details
        """
        # Build a single prompt with all test cases numbered, separated by ---
        prompt_parts = []
        if problem.problem_text:
            prompt_parts.append(problem.problem_text)
        prompt_parts.append("\n")

        question_parts = []
        for i, test_case in enumerate(problem.test_cases):
            test_input = (
                test_case.input
                if isinstance(test_case.input, str)
                else str(test_case.input)
            )
            question_parts.append(f"{i + 1}. {test_input}")

        # Join questions with --- separator for clarity
        prompt_parts.append("\n---\n".join(question_parts))

        prompt = "\n".join(prompt_parts)

        # Try using structured outputs first if supported
        json_schema_format = {
            "type": "json_schema",
            "json_schema": {
                "name": "answers",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "answers": {
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": len(problem.test_cases),
                            "maxItems": len(problem.test_cases),
                            "description": "An array of your final answers, matching EXACTLY the order of the numbered questions.",
                        }
                    },
                    "required": ["answers"],
                    "additionalProperties": False,
                },
            },
        }

        partial_result = None
        partial_response = None
        partial_system_prompt = None
        if self.supports_structured_outputs:
            structured_system_prompt = system_prompt + f"""

IMPORTANT: You will be given {len(problem.test_cases)} numbered questions/items.
Return a JSON object containing an array of exactly {len(problem.test_cases)} answers matching the order of the questions.
Each array entry is the complete answer for one numbered question/item.
If one numbered question has multiple extracted values, keep those values together in the same string, separated by commas.
Do NOT flatten multiple values from one question into separate array entries.
Do NOT include explanations or reasoning. Just provide the final answer strings.
"""
            try:
                result = self.client.complete(
                    prompt=prompt,
                    system_prompt=structured_system_prompt,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    return_usage=True,
                    response_format=json_schema_format,
                )

                # Check if it was valid JSON
                response_text = result["content"]
                try:
                    json_data = json.loads(response_text)
                    if "answers" in json_data and isinstance(
                        json_data["answers"], list
                    ):
                        # Successful structured output parsing!
                        answers = self._normalize_batched_answer_list(
                            problem, json_data["answers"]
                        )
                        parsed_responses = {}
                        for i, ans in enumerate(answers):
                            parsed_responses[str(i + 1)] = str(ans)
                            parsed_responses[i + 1] = str(ans)

                        return self._evaluate_parsed_batched_responses(
                            problem,
                            evaluator,
                            prompt,
                            structured_system_prompt,
                            response_text,
                            result,
                            parsed_responses,
                            start_time,
                            verbose,
                        )
                except json.JSONDecodeError:
                    pass  # Fall back to numbering text below

            except IncompleteResponseError as error:
                partial_result = {
                    "content": error.content,
                    "usage": error.usage,
                    "incomplete_reason": error.reason,
                }
                partial_response = error.content
                partial_system_prompt = structured_system_prompt
            except ProviderQuotaError:
                raise
            except Exception as e:
                # If the error is about structured outputs not being supported, disable the flag and fall through
                error_str = str(e).lower()
                if (
                    "structured" in error_str
                    or "json_schema" in error_str
                    or "unsupported" in error_str
                    or "response_format" in error_str
                ):
                    if verbose:
                        print(
                            "  [Model does not support JSON Schema structured outputs, disabling flag and falling back to text]"
                        )
                    self.supports_structured_outputs = False
                else:
                    # Reraise other API errors
                    raise

        # Modifying system prompt to request numbered answers with clear separators (Fallback path)
        numbered_system_prompt = system_prompt + f"""

IMPORTANT: You will be given {len(problem.test_cases)} numbered questions/items.
Each numbered answer must contain the complete answer for that numbered question/item.
If one numbered question has multiple extracted values, keep those values together in one answer, separated by commas.
Do NOT flatten multiple values from one question into separate numbered answers.
Respond with {len(problem.test_cases)} numbered answers in EXACTLY this format:

1. [your answer here]
---
2. [your answer here]
---
...and so on

CRITICAL FORMAT RULES:
- Put '---' on its own line AFTER each answer (not on the same line)
- Do NOT include explanations or reasoning
- Just the answer followed by --- on the next line"""

        response_system_prompt = numbered_system_prompt
        if partial_result is not None:
            result = partial_result
            response = partial_response or ""
            response_system_prompt = partial_system_prompt or numbered_system_prompt
        else:
            # Get response from model (single API call)
            try:
                result = self.client.complete(
                    prompt=prompt,
                    system_prompt=numbered_system_prompt,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    return_usage=True,
                )
                response = result["content"]
            except IncompleteResponseError as error:
                result = {
                    "content": error.content,
                    "usage": error.usage,
                    "incomplete_reason": error.reason,
                }
                response = error.content
            except ProviderQuotaError:
                raise
            except Exception as e:
                execution_time = time.time() - start_time
                usage = _usage_from_error(e)
                # Build error result with all test cases failed
                test_case_details_list = []
                for i, tc in enumerate(problem.test_cases):
                    test_input = (
                        tc.input if isinstance(tc.input, str) else str(tc.input)
                    )
                    exp_output = (
                        tc.expected_output
                        if isinstance(tc.expected_output, str)
                        else str(tc.expected_output)
                    )
                    test_case_details_list.append(
                        {
                            "case_name": tc.name or f"case_{i + 1}",
                            "input": test_input,
                            "expected": (
                                exp_output.split("\n")[0].strip() if exp_output else ""
                            ),
                            "all_expected": exp_output,
                            "actual": "[API ERROR]",
                            "passed": False,
                        }
                    )
                return {
                    "problem_name": problem.name,
                    "problem_type": problem.type,
                    "category": problem.category,
                    "prompt": prompt,
                    "response": None,
                    "expected": self._build_expected(problem),
                    "passed": False,
                    "score": 0.0,
                    "weight": problem.weight,
                    "error_message": f"API error: {str(e)}",
                    "execution_time": execution_time,
                    **_usage_fields(usage),
                    "metadata": json.dumps(
                        {"test_case_details_list": test_case_details_list}
                    ),
                }

        # Strategy: Try multiple parsing approaches in order of reliability
        num_expected = len(problem.test_cases)
        parsed_responses = {}

        # Approach 1: Check if the response is valid JSON (model may output JSON even without structured outputs)
        try:
            json_data = json.loads(response.strip())
            if (
                isinstance(json_data, dict)
                and "answers" in json_data
                and isinstance(json_data["answers"], list)
            ):
                answers = self._normalize_batched_answer_list(
                    problem, json_data["answers"]
                )
                for i, ans in enumerate(answers):
                    parsed_responses[i + 1] = str(ans).strip()
            elif isinstance(json_data, list):
                answers = self._normalize_batched_answer_list(problem, json_data)
                for i, ans in enumerate(answers):
                    parsed_responses[i + 1] = str(ans).strip()
        except (json.JSONDecodeError, ValueError):
            partial_answers = _parse_partial_json_answers(response)
            answers = self._normalize_batched_answer_list(problem, partial_answers)
            for i, ans in enumerate(answers):
                parsed_responses[i + 1] = str(ans).strip()

        preserve_partial_json = bool(
            result.get("incomplete_reason") and parsed_responses
        )

        # Approach 2: Parse numbered responses with --- separators
        if len(parsed_responses) < num_expected and not preserve_partial_json:
            parsed_responses = {}
            normalized_response = re.sub(r"\s+---\s+", "\n---\n", response.strip())
            normalized_response = re.sub(
                r"\s+---\s*$", "\n---", normalized_response, flags=re.MULTILINE
            )
            normalized_response = re.sub(r"\s+---\s*\n", "\n---\n", normalized_response)

            response_blocks = re.split(r"\n---+\n?", normalized_response.strip())

            for block in response_blocks:
                block = block.strip()
                if not block:
                    continue

                lines = block.split("\n")
                first_line = lines[0].strip() if lines else ""

                # Match patterns like "1. answer", "1) answer", "1: answer".
                # Require whitespace after the marker so decimal answers like
                # "17.10" and numeric answers like "6 hours" stay intact.
                match = re.match(r"^(\d+)[.\):]\s+(.+)$", first_line)
                if match and 1 <= int(match.group(1)) <= num_expected:
                    num = int(match.group(1))
                    if len(lines) > 1:
                        remaining = "\n".join(
                            line.strip() for line in lines[1:] if line.strip()
                        )
                        answer = match.group(2).strip()
                        if remaining:
                            answer = answer + "\n" + remaining if answer else remaining
                    else:
                        answer = match.group(2).strip()

                    answer = re.sub(r"\s*---+\s*$", "", answer).strip()
                    parsed_responses[num] = answer
                else:
                    for i in range(1, num_expected + 1):
                        if i not in parsed_responses:
                            parsed_responses[i] = block
                            break

        # Approach 3: If still not enough, try parsing numbered lines WITHOUT --- separators
        if len(parsed_responses) < num_expected and not preserve_partial_json:
            parsed_responses = {}
            for line in response.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue
                match = re.match(r"^(\d+)[.\):]\s+(.+)$", line)
                if match and 1 <= int(match.group(1)) <= num_expected:
                    num = int(match.group(1))
                    parsed_responses[num] = match.group(2).strip()

        # Approach 4: Last resort — split by lines and assign sequentially
        if len(parsed_responses) < num_expected and not preserve_partial_json:
            lines = [
                line.strip() for line in response.strip().split("\n") if line.strip()
            ]
            # Only use line-by-line if the line count is close to expected
            if len(lines) >= num_expected:
                cleaned_lines = [
                    re.sub(r"^\d+[.\):]\s+", "", line).strip() for line in lines
                ]
                normalized_answers = self._normalize_batched_answer_list(
                    problem, cleaned_lines
                )
                if not (
                    problem.category == "extraction"
                    and len(normalized_answers) == num_expected
                ):
                    normalized_answers = cleaned_lines
                parsed_responses = {}
                for i, answer in enumerate(normalized_answers[:num_expected]):
                    parsed_responses[i + 1] = answer

        return self._evaluate_parsed_batched_responses(
            problem,
            evaluator,
            prompt,
            response_system_prompt,
            response,
            result,
            parsed_responses,
            start_time,
            verbose,
        )

    def _normalize_batched_answer_list(
        self, problem: Problem, answers: List[Any]
    ) -> List[str]:
        """Normalize JSON answer arrays before per-case evaluation."""
        normalized = [str(answer).strip() for answer in answers]
        expected_count = len(problem.test_cases)
        if len(normalized) == expected_count:
            return normalized

        regrouped = self._regroup_flattened_extraction_answers(problem, normalized)
        if regrouped is not None:
            return regrouped

        return normalized

    def _regroup_flattened_extraction_answers(
        self, problem: Problem, answers: List[str]
    ) -> Optional[List[str]]:
        """Repair extraction responses that flattened values across batched cases."""
        if problem.category != "extraction" or len(answers) <= len(problem.test_cases):
            return None

        input_grouped = self._regroup_flattened_extraction_answers_by_input(
            problem, answers
        )
        if input_grouped is not None:
            return input_grouped

        group_sizes = []
        for test_case in problem.test_cases:
            expected = str(test_case.expected_output or "").strip()
            first_expected = expected.splitlines()[0] if expected else ""
            parts = [
                part.strip()
                for part in re.split(r"\s*,\s*", first_expected)
                if part.strip()
            ]
            group_sizes.append(max(1, len(parts)))

        if not any(size > 1 for size in group_sizes):
            return None

        regrouped = []
        index = 0
        for size in group_sizes:
            chunk = answers[index : index + size]
            regrouped.append(", ".join(chunk))
            index += size

        return regrouped

    def _regroup_flattened_extraction_answers_by_input(
        self, problem: Problem, answers: List[str]
    ) -> Optional[List[str]]:
        """Assign flattened extracted values back to the numbered source inputs."""
        regrouped = []
        index = 0

        for test_case in problem.test_cases:
            test_input = str(test_case.input or "").lower()
            chunk = []

            while index < len(answers):
                answer = answers[index].strip()
                if answer and answer.lower() in test_input:
                    chunk.append(answer)
                    index += 1
                else:
                    break

            regrouped.append(", ".join(chunk))

        if index == 0 or index < len(answers):
            return None

        return regrouped

    def _evaluate_parsed_batched_responses(
        self,
        problem,
        evaluator,
        prompt,
        system_prompt,
        response,
        result,
        parsed_responses,
        start_time,
        verbose,
    ) -> Dict[str, Any]:
        execution_time = time.time() - start_time
        usage = result.get("usage", {})
        usage_fields = _usage_fields(usage)
        incomplete_reason = result.get("incomplete_reason")

        # Check for metadata options that affect matching
        optional_period = (
            problem.metadata.get("optional_period", False)
            if problem.metadata
            else False
        )
        scoring_method = problem.metadata.get("scoring") if problem.metadata else None
        use_judge = bool((problem.metadata or {}).get("use_judge"))
        uses_case_scores = (
            scoring_method in {"levenshtein", "judge", "key_value"}
            or use_judge
            or problem.type == "writing"
        )

        # Import levenshtein_distance if we need it
        if scoring_method == "levenshtein":
            from .evaluators.qa_evaluator import levenshtein_distance

        # Evaluate each test case
        test_case_details_list = []
        all_passed = True
        failed_cases = []

        for i, test_case in enumerate(problem.test_cases):
            test_input = (
                test_case.input
                if isinstance(test_case.input, str)
                else str(test_case.input)
            )
            expected = test_case.expected_output

            if test_case.all_expected_outputs:
                expected_lines = [
                    str(value).strip()
                    for value in test_case.all_expected_outputs
                    if str(value).strip()
                ]
            elif isinstance(expected, str):
                expected_lines = [
                    line.strip()
                    for line in expected.strip().split("\n")
                    if line.strip()
                ]
            else:
                expected_lines = [str(expected)]

            # Get the response for this test case
            actual = parsed_responses.get(i + 1, "")
            actual_for_match = (
                evaluator._strip_matching_answer_number(
                    actual,
                    i + 1,
                    scoring_method,
                    expected_lines,
                )
                if hasattr(evaluator, "_strip_matching_answer_number")
                else actual
            )

            # Check if response matches any expected value
            response_normalized = actual_for_match.lower().strip()
            case_passed = False
            best_score = 0.0
            best_expected = expected_lines[0] if expected_lines else ""
            judge_details = None

            if problem.type == "qa" and (
                scoring_method == "judge"
                or (test_case.metadata or {}).get("semantic_equivalence")
            ):
                verdict = evaluator.evaluate_judged_case(
                    problem, test_case, actual_for_match, expected_lines
                )
                case_passed, best_score = verdict.passed, verdict.score
                best_expected, judge_details = verdict.expected, verdict.details
            elif scoring_method == "judge":
                response_cmp = (
                    response_normalized.rstrip(".")
                    if optional_period
                    else response_normalized
                )
                for ref in expected_lines:
                    ref_cmp = (
                        ref.lower().rstrip(".") if optional_period else ref.lower()
                    )
                    if response_cmp == ref_cmp:
                        case_passed = True
                        best_score = 1.0
                        best_expected = ref
                        judge_details = {
                            "reasoning": "Exact match bypassing judge.",
                            "skipped": True,
                        }
                        break
                if not case_passed:
                    if not response_normalized:
                        judge_details = {
                            "reasoning": "Empty response bypassing judge.",
                            "skipped": True,
                        }
                    else:
                        if len(expected_lines) > 1:
                            exp_value = (
                                "THE FOLLOWING ARE EXAMPLES OF ACCEPTABLE ANSWERS. OTHER ANSWERS THAT FULFILL THE SAME CRITERIA ARE ALSO ACCEPTABLE:\n"
                                + "\n".join(f"- {line}" for line in expected_lines)
                            )
                        else:
                            exp_value = expected_lines[0] if expected_lines else ""

                        judge_result = evaluator._judge_response_direct(
                            actual_for_match, exp_value, problem, question=test_input
                        )
                        if judge_result is not None:
                            judge_passed, judge_score, judge_error, j_details = (
                                judge_result
                            )
                            best_score = judge_score
                            judge_threshold = (problem.metadata or {}).get(
                                "judge_threshold", 0.6
                            )
                            case_passed = best_score >= judge_threshold
                            judge_details = j_details
                        else:
                            best_score = 0.0
                            case_passed = False
            else:
                if problem.type == "writing" and hasattr(evaluator, "evaluate"):
                    single_case_problem = Problem(
                        name=problem.name,
                        description=problem.description,
                        type=problem.type,
                        category=problem.category,
                        problem_text=str(test_case.input or problem.problem_text),
                        test_cases=[
                            TestCase(
                                name=test_case.name,
                                input=test_case.input,
                                expected_output=expected,
                                metadata=test_case.metadata,
                                all_expected_outputs=test_case.all_expected_outputs,
                            )
                        ],
                        metadata=problem.metadata,
                        file_path=problem.file_path,
                        weight=problem.weight,
                    )
                    case_passed, _, case_score, case_details = evaluator.evaluate(
                        single_case_problem, actual
                    )
                    case_passed = bool(case_passed)
                    best_score = case_score
                    if case_details:
                        detail = case_details[0]
                        best_score = detail.get("score", best_score)
                        best_expected = detail.get("expected", best_expected)
                        judge_details = detail.get("judge_details")
                    if case_passed:
                        best_score = max(best_score, 1.0)
                    # Writing verifiers already evaluated this case.
                    expected_lines = [best_expected]
                else:
                    for exp_line in expected_lines:
                        exp_normalized = exp_line.strip().lower()

                        # Apply optional_period - strip trailing periods before comparison
                        if optional_period:
                            response_cmp = response_normalized.rstrip(".")
                            exp_cmp = exp_normalized.rstrip(".")
                        else:
                            response_cmp = response_normalized
                            exp_cmp = exp_normalized

                        matches_expected = False
                        if hasattr(evaluator, "_matches_scoring_method"):
                            matches_expected = evaluator._matches_scoring_method(
                                actual_for_match, exp_line, scoring_method
                            )
                        elif hasattr(evaluator, "_matches"):
                            matches_expected = evaluator._matches(
                                actual_for_match, exp_line
                            )
                        else:
                            matches_expected = self._response_matches_expected(
                                response_cmp, exp_cmp
                            )

                        if matches_expected:
                            case_passed = True
                            best_score = 1.0
                            best_expected = exp_line
                            if use_judge:
                                judge_details = {
                                    "reasoning": "Local match bypassing judge.",
                                    "skipped": True,
                                }
                            break

                        # Use Levenshtein scoring if specified
                        if scoring_method == "levenshtein":
                            # Calculate Levenshtein-based similarity score
                            distance = levenshtein_distance(response_cmp, exp_cmp)
                            max_length = max(len(response_cmp), len(exp_cmp))
                            if max_length == 0:
                                score = 1.0
                            else:
                                score = 1.0 - (distance / max_length)

                            if score > best_score:
                                best_score = score
                                best_expected = exp_line
                        elif scoring_method == "key_value" and hasattr(
                            evaluator, "_score_key_value_fields"
                        ):
                            score = evaluator._score_key_value_fields(
                                actual_for_match, exp_line
                            )
                            if score > best_score:
                                best_score = score
                                best_expected = exp_line

                    # Check every acceptable answer for an exact match before
                    # accepting a fuzzy match to an earlier alternative.
                    if (
                        not case_passed
                        and scoring_method == "levenshtein"
                        and best_score >= 0.9
                    ):
                        case_passed = True

                    if (
                        not case_passed
                        and use_judge
                        and response_normalized
                        and hasattr(evaluator, "_judge_response")
                    ):
                        judge_expected = (
                            expected
                            if isinstance(expected, str)
                            else "\n".join(expected_lines)
                        )
                        judge_result = evaluator._judge_response(
                            actual_for_match,
                            judge_expected,
                            problem,
                            question=test_input,
                        )
                        if judge_result is not None:
                            judge_passed, _, _, judge_details = judge_result
                            if judge_passed:
                                # QA judges decide correctness, not confidence-weighted credit.
                                best_score = 1.0
                                case_passed = True
                    elif not case_passed and use_judge and not response_normalized:
                        judge_details = {
                            "reasoning": "Empty response bypassing judge.",
                            "skipped": True,
                        }

            test_case_details_list.append(
                {
                    "case_name": test_case.name or f"case_{i + 1}",
                    "input": test_input,
                    "expected": best_expected,
                    "all_expected": "\n".join(expected_lines),  # All acceptable answers
                    "actual": actual,
                    "passed": case_passed,
                    "score": (
                        best_score
                        if uses_case_scores
                        else (1.0 if case_passed else 0.0)
                    ),
                    "judge_details": judge_details,
                }
            )

            if not case_passed:
                all_passed = False
                if uses_case_scores:
                    failed_cases.append(
                        (
                            test_case.name or f"case_{i + 1}",
                            best_expected,
                            actual,
                            best_score,
                        )
                    )
                else:
                    failed_cases.append(
                        (
                            test_case.name or f"case_{i + 1}",
                            expected_lines[0] if expected_lines else "",
                            actual,
                            0.0,
                        )
                    )

        execution_time = time.time() - start_time

        # Calculate score - use individual test case scores when Levenshtein is used
        passed_count = sum(1 for tc in test_case_details_list if tc["passed"])
        total_count = len(test_case_details_list)

        if uses_case_scores:
            # Use average of individual test case scores for partial credit
            total_score = sum(tc.get("score", 0.0) for tc in test_case_details_list)
            score = total_score / total_count if total_count > 0 else 0.0
        else:
            score = passed_count / total_count if total_count > 0 else 0.0

        # Build error message
        error_message = None
        if failed_cases:
            error_parts = [f"Passed {passed_count}/{total_count} test cases."]
            for case_name, expected, actual, case_score in failed_cases:
                if uses_case_scores:
                    error_parts.append(
                        f"{case_name}: expected '{expected}', got '{actual}' (score: {case_score * 100:.1f}%)"
                    )
                else:
                    error_parts.append(
                        f"{case_name}: expected '{expected}', got '{actual}'"
                    )
            error_message = "\n".join(error_parts)
        if incomplete_reason:
            all_passed = False
            incomplete_message = _incomplete_error_message(incomplete_reason)
            error_message = (
                f"{incomplete_message}\n{error_message}"
                if error_message
                else incomplete_message
            )
        provider_response = result.get("provider_response")
        error_message = _with_refusal_error(error_message, provider_response)

        # Build the full raw prompt (system + user) for debugging
        full_raw_prompt = (
            f"=== SYSTEM PROMPT ===\n{system_prompt}\n\n=== USER PROMPT ===\n{prompt}"
        )

        # Serialize test case details to JSON with raw I/O for debugging
        test_case_details_obj = {
            "test_case_details_list": test_case_details_list,
            "raw_prompt": full_raw_prompt,
            "raw_response": response,
            "incomplete_reason": incomplete_reason,
        }
        if provider_response:
            test_case_details_obj["provider_response"] = provider_response
        test_case_details = json.dumps(test_case_details_obj)

        # Verbose output
        if verbose and not all_passed:
            print(f"\n✗ FAILED: {problem.name} ({problem.type}/{problem.category})")
            if error_message:
                error_lines = error_message.split("\n")
                for line in error_lines:
                    print(f"  {line}")
            if score > 0:
                print(f"  Partial credit: {score * 100:.1f}%")

        return {
            "problem_name": problem.name,
            "problem_type": problem.type,
            "category": problem.category,
            "prompt": prompt,
            "response": response,
            "expected": self._build_expected(problem),
            "passed": all_passed,
            "score": score,
            "weight": problem.weight,
            "error_message": error_message,
            "execution_time": execution_time,
            **usage_fields,
            "metadata": test_case_details,
        }

    def _response_matches_expected(self, response: str, expected: str) -> bool:
        """Check if a response matches an expected value.

        Handles common variations like comma-separated vs newline-separated,
        different orderings of items, template patterns with numeric tolerance, etc.

        Args:
            response: Normalized (lowercase, stripped) response
            expected: Expected value (may contain template patterns like {{num:...}})

        Returns:
            True if response matches expected
        """
        # Check if expected is a template pattern (e.g., {{num:0.264 | round:2}} (gallons|gal)?)
        # Use original expected (not lowercased) for template matching
        if TemplateExpectedMatcher.is_template(expected):
            return TemplateExpectedMatcher.match(response, expected)

        # Direct match
        if response == expected:
            return True

        # Check if all expected items are present in response
        # Split by common delimiters
        expected_items = set()
        for delimiter in [",", "\n"]:
            for item in expected.split(delimiter):
                item = item.strip()
                if item:
                    expected_items.add(item)

        response_items = set()
        for delimiter in [",", "\n"]:
            for item in response.split(delimiter):
                item = item.strip()
                if item:
                    response_items.add(item)

        # Check if expected items are subset of response items
        if expected_items and expected_items <= response_items:
            return True

        # Check if response items are subset of expected items (in case of extra formatting)
        if response_items and response_items <= expected_items:
            return True

        return False

    def get_run_stats(self, run_id: int):
        """Get detailed statistics for a run.

        Args:
            run_id: Run ID
        """
        stats = self.db.get_run_stats(run_id)

        print(f"\nDetailed Statistics for Run {run_id}:")
        print("-" * 60)

        for row in stats:
            print(f"\n{row['problem_type'].upper()}:")
            print(f"  Total: {row['total']}")
            print(f"  Passed: {row['passed']}")
            print(f"  Pass Rate: {row['pass_rate']:.2f}%")
            print(f"  Avg Score: {row['avg_score']:.2f}%")
            print(f"  Avg Time: {row['avg_time']:.2f}s")
            print(f"  Total Tokens: {row['total_tokens']:,}")
            print(f"  Avg Tokens: {row['avg_tokens_per_problem']:.0f}")

    def close(self):
        """Close resources."""
        self.db.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
