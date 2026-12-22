"""Backend database API extensions for benchmark results."""

import hashlib
import json
import re
from functools import cached_property
from statistics import mean
from typing import Any, Dict, List, Optional

from src.benchmark_completion import (
    OUTPUT_LIMIT_REASONS,
    benchmark_completion_status,
    is_output_limited,
)
from src.benchmark_policy import REASONING_EFFORT_BENCHMARK_MODELS
from src.benchmark_suite import suite_fields, validate_suite
from src.benchmark_version import (
    RETIRED_BENCHMARK_MODELS,
    benchmark_version_status,
    load_metadata,
)
from src.database import BenchmarkDatabase as CoreBenchmarkDatabase
from src.decisions.evaluation import aggregate_results, decision_score
from src.pricing import estimate_usage_cost, load_model_pricing_data
from src.problem_hash import problem_hash_from_metadata
from src.runner import BenchmarkRunner

# Derive display credit from saved metrics, including older probability-only runs.
DECISION_RESULT_SCORE_SQL = """
    CASE WHEN runs.benchmark_suite = 'decisions_v1' THEN
        CASE WHEN json_valid(r.metadata) THEN
            0.5 * (COALESCE(json_extract(r.metadata, '$.decision_metrics.correct'), 0)
                + COALESCE(json_extract(r.metadata, '$.decision_metrics.probability_score'), 0))
        ELSE 0 END
    ELSE r.score END
"""

# Historical runs retain their reasoning labels after execution is disabled.
REASONING_EFFORT_DISPLAY_MODELS = (
    REASONING_EFFORT_BENCHMARK_MODELS | RETIRED_BENCHMARK_MODELS
)


def _stable_slug(label: str, key: Optional[str] = None) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "item"
    digest = hashlib.sha1((key or label).encode("utf-8")).hexdigest()[:10]
    return f"{base[:72].strip('-')}-{digest}"


def run_slug(model_name: str, suite: str = "v1") -> str:
    return (
        _stable_slug(model_name)
        if suite == "v1"
        else _stable_slug(f"{suite}-{model_name}", f"{suite}\0{model_name}")
    )


def result_slug(model_name: str, problem_name: str, suite: str = "v1") -> str:
    key = f"{model_name}\0{problem_name}"
    return _stable_slug(problem_name, key if suite == "v1" else f"{suite}\0{key}")


def answer_passed_from_metadata(raw_metadata: Optional[str]) -> Optional[List[bool]]:
    if not raw_metadata:
        return None
    try:
        metadata = json.loads(raw_metadata)
    except (TypeError, json.JSONDecodeError):
        return None
    details = metadata.get("test_case_details_list")
    if not isinstance(details, list) or not details:
        return None
    passed = []
    for detail in details:
        if not isinstance(detail, dict) or not isinstance(detail.get("passed"), bool):
            return None
        passed.append(detail["passed"])
    return passed


def incomplete_reason_from_metadata(raw_metadata: Optional[str]) -> Optional[str]:
    if not raw_metadata:
        return None
    try:
        metadata = json.loads(raw_metadata)
    except (TypeError, json.JSONDecodeError):
        return None
    reason = metadata.get("incomplete_reason") if isinstance(metadata, dict) else None
    return reason if isinstance(reason, str) and reason else None


def _shared_comparison_coverage(
    results_by_run, suite: str
) -> tuple[list[str], dict[int, int]]:
    completed_by_problem = {}
    completed_count_by_run = {}
    for run_id, results in results_by_run.items():
        completed_count = 0
        for problem, result in results.items():
            completed = completed_by_problem.setdefault(problem, [])
            metadata = load_metadata(result["metadata"])
            if metadata.pop("retry_waived", None):
                result = {**dict(result), "metadata": json.dumps(metadata)}
            if (
                result["response"] is None
                or metadata.get("incomplete_reason")
                or is_output_limited(result["error_message"])
                or BenchmarkRunner._result_is_incomplete(result)
                or (suite == "decisions_v1" and not metadata.get("decision_metrics"))
            ):
                continue
            content_hash = problem_hash_from_metadata(metadata)
            weight = 0 if suite == "decisions_v1" else result["weight"] or 0
            completed.append((content_hash, weight))
            completed_count += 1
        completed_count_by_run[run_id] = completed_count

    shared = sorted(
        problem
        for problem, completed in completed_by_problem.items()
        if len(completed) == len(results_by_run)
        and len({content_hash for content_hash, _ in completed if content_hash}) <= 1
        and len({weight for _, weight in completed}) == 1
    )
    missed = {
        run_id: len(completed_by_problem) - count
        for run_id, count in completed_count_by_run.items()
    }
    return shared, missed


class BenchmarkDatabase(CoreBenchmarkDatabase):
    """Adds web/API-specific queries on top of shared benchmark storage."""

    @cached_property
    def _display_pricing(self) -> dict[str, dict[str, Any]]:
        return load_model_pricing_data()

    def _display_cost(
        self, model_name: str, data: Dict[str, Any], *, total: bool
    ) -> Optional[float]:
        cost_key = "total_cost" if total else "cost"
        return data[cost_key]

    def _result_status_counts(
        self, suite: str, run_id: Optional[int] = None
    ) -> Dict[int, tuple[int, int, int]]:
        scope = (
            "run_id = ?"
            if run_id is not None
            else "run_id IN (SELECT id FROM runs WHERE benchmark_suite = ?)"
        )
        argument = run_id if run_id is not None else validate_suite(suite)
        cursor = self._get_connection().cursor()
        # Avoid touching the multi-hundred-MB metadata column during the table
        # scan. Only rows that would otherwise be incomplete or empty can ever
        # need metadata (for retry_waived or empty-reasoning max_tokens).
        cursor.execute(
            f"""
            SELECT r.id,
                   r.run_id,
                   CASE WHEN r.response IS NULL THEN NULL
                        WHEN r.response = '' THEN ''
                        ELSE 'nonempty' END AS response,
                   r.error_message, r.total_tokens, r.token_details_available,
                   r.completion_tokens, r.reasoning_tokens
            FROM results r
            JOIN (
                SELECT run_id, problem_name, MAX(id) AS id
                FROM results
                WHERE invalidated_at IS NULL AND {scope}
                GROUP BY run_id, problem_name
            ) latest ON latest.id = r.id
            WHERE r.response IS NULL OR r.response = '' OR r.error_message IS NOT NULL
            """,
            (argument,),
        )
        candidates = []
        for row in cursor:
            response = row["response"]
            error_message = row["error_message"] or ""
            if (
                response is None
                or response == ""
                or error_message.lower().startswith("incomplete response:")
                or BenchmarkRunner._is_retryable_termination(error_message)
            ):
                candidates.append(row)

        if not candidates:
            return {}

        metadata_by_id: Dict[int, Optional[str]] = {}
        candidate_ids = [row["id"] for row in candidates]
        for start in range(0, len(candidate_ids), 500):
            batch = candidate_ids[start : start + 500]
            placeholders = ",".join("?" for _ in batch)
            for meta_row in cursor.execute(
                f"SELECT id, metadata FROM results WHERE id IN ({placeholders})",
                batch,
            ):
                metadata_by_id[meta_row["id"]] = meta_row["metadata"]

        counts: Dict[int, tuple[int, int, int]] = {}
        for row in candidates:
            result = {
                "run_id": row["run_id"],
                "response": row["response"],
                "error_message": row["error_message"],
                "total_tokens": row["total_tokens"],
                "token_details_available": row["token_details_available"],
                "completion_tokens": row["completion_tokens"],
                "reasoning_tokens": row["reasoning_tokens"],
                "metadata": metadata_by_id.get(row["id"]),
            }
            retryable = BenchmarkRunner._result_needs_retry(result)
            if BenchmarkRunner._result_is_incomplete(result):
                retryable_count, incomplete_count, output_limited_count = counts.get(
                    result["run_id"], (0, 0, 0)
                )
                counts[result["run_id"]] = (
                    retryable_count + int(retryable),
                    incomplete_count + 1,
                    output_limited_count
                    + int(is_output_limited(result["error_message"])),
                )
        return counts

    def _active_run_summary(self, run_id: int) -> Dict[str, Any]:
        stats = self._run_stats_with_cursor(self._get_connection().cursor(), run_id)
        return {
            "total_problems": stats["total"] or 0,
            "total_passed": stats["passed"] or 0,
            "total_failed": stats["failed"] or 0,
            "score": stats["score"] or 0.0,
            "total_cost": stats["total_cost"] or 0.0,
            "total_input_tokens": stats["total_input_tokens"] or 0,
            "total_cached_input_tokens": stats["total_cached_input_tokens"] or 0,
            "total_output_tokens": stats["total_output_tokens"] or 0,
            "total_reasoning_tokens": stats["total_reasoning_tokens"] or 0,
            "total_tokens": stats["total_tokens"] or 0,
            "token_details_available": bool(stats["token_details_available"]),
            "token_details_complete": bool(stats["token_details_complete"]),
        }

    def _active_run_summaries(self, run_ids: List[int]) -> Dict[int, Dict[str, Any]]:
        if not run_ids:
            return {}
        cursor = self._get_connection().cursor()
        encoded_ids = json.dumps(run_ids)
        cursor.execute(
            """
            SELECT
                r.run_id,
                COUNT(*) as total,
                SUM(CASE WHEN passed THEN 1 ELSE 0 END) as passed,
                SUM(CASE WHEN NOT passed THEN 1 ELSE 0 END) as failed,
                CASE
                    WHEN SUM(weight) > 0 THEN SUM(score * weight) / SUM(weight) * 100
                    ELSE 0
                END as score,
                SUM(cost) as total_cost,
                SUM(input_tokens) as total_input_tokens,
                SUM(cached_input_tokens) as total_cached_input_tokens,
                SUM(output_tokens) as total_output_tokens,
                SUM(reasoning_tokens) as total_reasoning_tokens,
                SUM(total_tokens) as total_tokens,
                MAX(token_details_available) as token_details_available,
                MIN(token_details_available) as token_details_complete
            FROM results r
            JOIN (
                SELECT run_id, problem_name, MAX(id) AS id
                FROM results
                WHERE invalidated_at IS NULL
                  AND run_id IN (SELECT value FROM json_each(?))
                GROUP BY run_id, problem_name
            ) latest ON latest.id = r.id
            GROUP BY r.run_id
            """,
            (encoded_ids,),
        )
        summaries: Dict[int, Dict[str, Any]] = {}
        for stats in cursor:
            summaries[stats["run_id"]] = {
                "total_problems": stats["total"] or 0,
                "total_passed": stats["passed"] or 0,
                "total_failed": stats["failed"] or 0,
                "score": stats["score"] or 0.0,
                "total_cost": stats["total_cost"] or 0.0,
                "total_input_tokens": stats["total_input_tokens"] or 0,
                "total_cached_input_tokens": stats["total_cached_input_tokens"] or 0,
                "total_output_tokens": stats["total_output_tokens"] or 0,
                "total_reasoning_tokens": stats["total_reasoning_tokens"] or 0,
                "total_tokens": stats["total_tokens"] or 0,
                "token_details_available": bool(stats["token_details_available"]),
                "token_details_complete": bool(stats["token_details_complete"]),
            }
        empty_summary = {
            "total_problems": 0,
            "total_passed": 0,
            "total_failed": 0,
            "score": 0.0,
            "total_cost": 0.0,
            "total_input_tokens": 0,
            "total_cached_input_tokens": 0,
            "total_output_tokens": 0,
            "total_reasoning_tokens": 0,
            "total_tokens": 0,
            "token_details_available": False,
            "token_details_complete": False,
        }
        return {run_id: summaries.get(run_id, empty_summary) for run_id in run_ids}

    def _decision_summary(self, run_id):
        return aggregate_results(
            [
                {
                    "metrics": load_metadata(row["metadata"]).get("decision_metrics"),
                    "type": row["problem_type"],
                    "category": row["category"],
                    "elapsed": row["execution_time"],
                    "cost": row["cost"],
                }
                for row in super().get_active_run_results(run_id)
            ]
        )

    def _format_run(
        self,
        row,
        result_counts: Optional[tuple[int, int, int]] = None,
        active_summary: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        data = dict(row)
        suite = data.get("benchmark_suite", "v1")
        if result_counts is None:
            result_counts = self._result_status_counts(suite, data["id"]).get(
                data["id"], (0, 0, 0)
            )
        (
            retryable_problem_count,
            incomplete_problem_count,
            output_limited_problem_count,
        ) = result_counts
        data["retryable_problem_count"] = retryable_problem_count
        data["incomplete_problem_count"] = incomplete_problem_count
        data["output_limited_problem_count"] = output_limited_problem_count
        data.update(suite_fields(suite))
        version_status = benchmark_version_status(
            data.get("metadata"), data["model_name"]
        )
        if suite == "v1" and incomplete_problem_count and not version_status["is_stale"]:
            data.update(
                active_summary
                if active_summary is not None
                else self._active_run_summary(data["id"])
            )
        data["total_cost"] = self._display_cost(data["model_name"], data, total=True)
        if suite == "decisions_v1":
            summary = self._decision_summary(data["id"])
            data.update(
                score=100 * summary["decision_score"],
                probability_score=summary["probability_score"],
                brier=summary["brier"],
                accuracy=summary["accuracy"],
                primary_metric="decision_score",
            )
        data["slug"] = run_slug(data["model_name"], suite)
        data["token_details_available"] = bool(data["token_details_available"])
        data["token_details_complete"] = bool(data["token_details_complete"])
        data.update(version_status)
        data.update(
            benchmark_completion_status(
                data["total_problems"],
                data.get("completed_at"),
                is_stale=version_status["is_stale"],
                retryable_problem_count=retryable_problem_count,
                incomplete_problem_count=incomplete_problem_count,
                output_limited_problem_count=output_limited_problem_count,
                suite=suite,
            )
        )
        return data

    def _format_result(self, row, *, estimate_cost: bool = True) -> Dict[str, Any]:
        data = dict(row)
        data["token_details_available"] = bool(data["token_details_available"])
        model_name = data.get("model_name")
        suite = data.get("benchmark_suite", "v1")
        data.update(suite_fields(suite))
        if suite == "decisions_v1":
            metrics = load_metadata(data.get("metadata")).get("decision_metrics")
            data["score"] = decision_score(metrics)
        if model_name:
            if estimate_cost:
                data["cost"] = self._display_cost(model_name, data, total=False)
            data["run_slug"] = run_slug(model_name, suite)
            data["slug"] = result_slug(model_name, data["problem_name"], suite)
        return data

    def _resolve_run_id(self, run_key: str) -> Optional[int]:
        if run_key.isdigit():
            row = self.get_run(int(run_key))
            return row["id"] if row else None

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, model_name, benchmark_suite FROM runs")
        for row in cursor.fetchall():
            model_name = row["model_name"]
            suite = row["benchmark_suite"]
            if run_slug(model_name, suite) == run_key:
                return row["id"]
        return None

    def delete_run(self, run_id: int):
        """Delete a run and all its results."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        conn.commit()

    def delete_run_by_key(self, run_key: str):
        run_id = self._resolve_run_id(run_key)
        if run_id is not None:
            self.delete_run(run_id)

    def update_result(
        self,
        result_id: int,
        passed: bool,
        score: float,
        error_message: Optional[str] = None,
    ) -> Optional[int]:
        """Update a result's passed and score status.

        Args:
            result_id: ID of the result to update
            passed: New passed status
            score: New score (0-1)
            error_message: Optional error message update

        Returns:
            run_id of the updated result, or None if not found
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Get the run_id for this result
        cursor.execute("SELECT run_id FROM results WHERE id = ?", (result_id,))
        row = cursor.fetchone()
        if not row:
            return None
        run_id = row["run_id"]

        # Update the result
        if error_message is not None:
            cursor.execute(
                """
                UPDATE results 
                SET passed = ?, score = ?, error_message = ?
                WHERE id = ?
            """,
                (passed, score, error_message, result_id),
            )
        else:
            cursor.execute(
                """
                UPDATE results 
                SET passed = ?, score = ?
                WHERE id = ?
            """,
                (passed, score, result_id),
            )

        conn.commit()
        return run_id

    def update_result_by_key(
        self,
        run_key: str,
        result_key: str,
        passed: bool,
        score: float,
        error_message: Optional[str] = None,
    ) -> Optional[int]:
        result = self.get_result_by_key(run_key, result_key)
        if not result:
            return None
        return self.update_result(result["id"], passed, score, error_message)

    def recalculate_run_stats(self, run_id: int) -> Dict[str, Any]:
        """Recalculate and update run statistics from its results.

        Args:
            run_id: ID of the run to recalculate

        Returns:
            Updated run statistics
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        self._recompute_run_with_cursor(cursor, run_id)
        cursor.execute("SELECT * FROM runs WHERE id = ?", (run_id,))
        run = dict(cursor.fetchone())

        conn.commit()

        return {
            "run_id": run_id,
            "run_slug": run_slug(run["model_name"]),
            "total_problems": run["total_problems"],
            "total_passed": run["total_passed"],
            "total_failed": run["total_failed"],
            "score": run["score"] or 0,
            "total_cost": run["total_cost"] or 0,
            "total_input_tokens": run["total_input_tokens"] or 0,
            "total_cached_input_tokens": run["total_cached_input_tokens"] or 0,
            "total_output_tokens": run["total_output_tokens"] or 0,
            "total_reasoning_tokens": run["total_reasoning_tokens"] or 0,
            "total_tokens": run["total_tokens"] or 0,
            "token_details_available": bool(run["token_details_available"]),
            "token_details_complete": bool(run["token_details_complete"]),
        }

    # =========================================================================
    # READ OPERATIONS - RUNS
    # =========================================================================

    def get_run(self, run_id: int) -> Optional[Dict[str, Any]]:
        """Get a single run by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM runs WHERE id = ?", (run_id,))
        row = cursor.fetchone()
        return self._format_run(row) if row else None

    def get_run_by_key(self, run_key: str) -> Optional[Dict[str, Any]]:
        run_id = self._resolve_run_id(run_key)
        return self.get_run(run_id) if run_id is not None else None

    def get_all_runs(self, suite: str = "v1") -> List[Dict[str, Any]]:
        """Get all benchmark runs with average duration."""
        validated_suite = validate_suite(suite)
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            WITH active_results AS (
                SELECT r.run_id, r.execution_time
                FROM results r
                JOIN (
                    SELECT run_id, problem_name, MAX(id) AS id
                    FROM results
                    WHERE invalidated_at IS NULL
                      AND run_id IN (SELECT id FROM runs WHERE benchmark_suite = ?)
                    GROUP BY run_id, problem_name
                ) latest ON latest.id = r.id
            )
            SELECT 
                runs.*,
                AVG(active_results.execution_time) as avg_duration
            FROM runs 
            LEFT JOIN active_results ON runs.id = active_results.run_id
            WHERE runs.benchmark_suite = ?
            GROUP BY runs.id
            ORDER BY runs.started_at DESC
        """,
            (validated_suite, validated_suite),
        )
        rows = cursor.fetchall()
        result_counts = self._result_status_counts(validated_suite)
        incomplete_v1_ids = [
            row["id"]
            for row in rows
            if validated_suite == "v1"
            and result_counts.get(row["id"], (0, 0, 0))[1]
            and not benchmark_version_status(row["metadata"], row["model_name"])[
                "is_stale"
            ]
        ]
        active_summaries = self._active_run_summaries(incomplete_v1_ids)
        return [
            self._format_run(
                row,
                result_counts.get(row["id"], (0, 0, 0)),
                active_summary=active_summaries.get(row["id"]),
            )
            for row in rows
        ]

    def get_model_history(
        self, model_name: str, suite: str = "v1"
    ) -> List[Dict[str, Any]]:
        """Get all runs for a specific model."""
        suite = validate_suite(suite)
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM runs
            WHERE model_name = ?
              AND benchmark_suite = ?
            ORDER BY started_at DESC
        """,
            (model_name, suite),
        )
        return [self._format_run(row) for row in cursor.fetchall()]

    # =========================================================================
    # READ OPERATIONS - RESULTS
    # =========================================================================

    def get_active_run_results(
        self, run_id: int, *, estimate_cost: bool = False
    ) -> List[Dict[str, Any]]:
        """Get latest non-invalidated result per problem for a run."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT r.*, runs.model_name, runs.benchmark_suite
            FROM results r
            JOIN runs ON runs.id = r.run_id
            JOIN (
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
            ORDER BY r.problem_type, r.category, r.problem_name
        """,
            (run_id,),
        )
        return [
            self._format_result(row, estimate_cost=estimate_cost) for row in cursor.fetchall()
        ]

    def get_run_results(
        self, run_id: int, active_only: bool = True, *, summary: bool = False
    ) -> List[Dict[str, Any]]:
        """Get all results for a specific run."""
        if active_only:
            if summary:
                return self.get_active_run_results_summary(run_id)
            return self.get_active_run_results(run_id, estimate_cost=True)

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT results.*, runs.model_name, runs.benchmark_suite
            FROM results
            JOIN runs ON runs.id = results.run_id
            WHERE run_id = ?
            ORDER BY problem_type, category, problem_name
        """,
            (run_id,),
        )
        return [self._format_result(row) for row in cursor.fetchall()]

    def get_active_run_results_summary(self, run_id: int) -> List[Dict[str, Any]]:
        """Get lightweight active results for run detail listings without huge blobs."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT r.id, r.run_id, r.problem_name, r.problem_type, r.category,
                   '' AS prompt,
                   CASE WHEN r.response IS NULL THEN NULL
                        WHEN r.response = '' THEN ''
                        ELSE 'nonempty' END AS response,
                   '' AS expected,
                   r.passed, r.score, r.weight, r.error_message, r.execution_time,
                   r.prompt_tokens, r.completion_tokens, r.total_tokens,
                   r.input_tokens, r.cached_input_tokens, r.output_tokens,
                   r.reasoning_tokens, r.token_details_available, r.cost,
                   r.created_at,
                   CASE WHEN (NOT r.passed OR runs.benchmark_suite = 'decisions_v1')
                             AND json_valid(r.metadata)
                        THEN json_object(
                            'incomplete_reason', json_extract(r.metadata, '$.incomplete_reason'),
                            'provider_response', json_extract(r.metadata, '$.provider_response'),
                            'decision_metrics', json_extract(r.metadata, '$.decision_metrics')
                        )
                        ELSE NULL END AS metadata,
                   runs.model_name, runs.benchmark_suite
            FROM results r
            JOIN runs ON runs.id = r.run_id
            JOIN (
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
            ORDER BY r.problem_type, r.category, r.problem_name
        """,
            (run_id,),
        )
        return [self._format_result(row, estimate_cost=True) for row in cursor.fetchall()]

    def get_result(self, result_id: int) -> Optional[Dict[str, Any]]:
        """Get a single result by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT results.*, runs.model_name, runs.benchmark_suite
            FROM results
            JOIN runs ON runs.id = results.run_id
            WHERE results.id = ?
            """,
            (result_id,),
        )
        row = cursor.fetchone()
        return self._format_result(row) if row else None

    def get_result_by_key(
        self, run_key: str, result_key: str
    ) -> Optional[Dict[str, Any]]:
        run_id = self._resolve_run_id(run_key)
        if run_id is None:
            return None
        if result_key.isdigit():
            result = self.get_result(int(result_key))
            if result and result["run_id"] == run_id:
                return result
            return None
        for result in self.get_run_results(run_id):
            if result.get("slug") == result_key:
                return result
        return None

    def get_problem_history(
        self, problem_name: str, suite: str = "v1"
    ) -> List[Dict[str, Any]]:
        """Get all results for a specific problem across all runs."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT r.*, runs.model_name, runs.benchmark_suite, runs.started_at as run_date
            FROM results r
            JOIN runs ON r.run_id = runs.id
            WHERE r.problem_name = ?
              AND runs.benchmark_suite = ?
              AND r.invalidated_at IS NULL
            ORDER BY runs.started_at DESC
        """,
            (problem_name, validate_suite(suite)),
        )
        return [self._format_result(row) for row in cursor.fetchall()]

    # =========================================================================
    # READ OPERATIONS - STATISTICS
    # =========================================================================

    def get_run_stats(self, run_id: int) -> List[Dict[str, Any]]:
        """Get statistics for a specific run grouped by type."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT
                problem_type,
                runs.model_name,
                COUNT(*) as total,
                SUM(CASE WHEN passed THEN 1 ELSE 0 END) as passed,
                AVG(CASE WHEN passed THEN 1.0 ELSE 0.0 END) * 100 as pass_rate,
                CASE WHEN SUM(weight) > 0 THEN SUM(({DECISION_RESULT_SCORE_SQL}) * weight) / SUM(weight) * 100 ELSE 0 END as avg_score,
                AVG(execution_time) as avg_time,
                SUM(input_tokens) as total_input_tokens,
                SUM(cached_input_tokens) as total_cached_input_tokens,
                SUM(output_tokens) as total_output_tokens,
                SUM(reasoning_tokens) as total_reasoning_tokens,
                SUM(r.total_tokens) as total_tokens,
                AVG(r.total_tokens) as avg_tokens_per_problem,
                SUM(cost) as total_cost
            FROM results r
            JOIN (
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
            JOIN runs ON runs.id = r.run_id
            GROUP BY problem_type
        """,
            (run_id,),
        )
        stats = []
        for row in cursor:
            data = dict(row)
            model_name = data.pop("model_name")
            data["total_cost"] = self._display_cost(model_name, data, total=True)
            stats.append(data)
        return stats

    def get_model_ranking(self, suite: str = "v1") -> List[Dict[str, Any]]:
        """Get aggregated model ranking data with performance metrics."""
        validated_suite = validate_suite(suite)
        conn = self._get_connection()
        cursor = conn.cursor()
        output_limit_checks = []
        for reason in OUTPUT_LIMIT_REASONS:
            prefix = f"incomplete response: {reason}"
            output_limit_checks.append(
                f"(substr(lower(COALESCE(res.error_message, '')), 1, {len(prefix)}) = '{prefix}' "
                f"AND substr(res.error_message, {len(prefix) + 1}, 1) "
                "IN ('', ' ', ':', char(9), char(10), char(13)))"
            )
        output_limit_sql = " OR ".join(output_limit_checks)
        cursor.execute(
            f"""
            WITH active_results AS MATERIALIZED (
                SELECT res.run_id,
                       res.response IS NULL AS response_missing,
                       ({output_limit_sql}) AS output_limited,
                       res.error_message,
                       res.execution_time,
                       res.completion_tokens
                FROM results res
                JOIN (
                    SELECT run_id, problem_name, MAX(id) AS id
                    FROM results
                    WHERE invalidated_at IS NULL
                      AND run_id IN (SELECT id FROM runs WHERE benchmark_suite = ?)
                    GROUP BY run_id, problem_name
                ) latest ON latest.id = res.id
            ),
            perf AS (
                SELECT 
                    runs.model_name,
                    AVG(CASE WHEN (active_results.response_missing AND NOT active_results.output_limited)
                        OR active_results.error_message LIKE 'Timeout%'
                        OR active_results.error_message LIKE 'Unexpected%'
                        OR active_results.error_message LIKE 'Incomplete response: OpenAI %'
                        OR active_results.error_message LIKE 'Incomplete response: stream_interrupted:%'
                        OR active_results.error_message LIKE 'Incomplete response: stream_ended%'
                        OR active_results.error_message LIKE 'Incomplete response: invalid_stream%'
                        OR active_results.error_message LIKE 'Incomplete response: gateway_stream_error:%'
                        OR active_results.error_message LIKE 'Incomplete response: empty_response%'
                        THEN 1.0 ELSE 0.0 END) * 100 as error_rate,
                    AVG(CASE WHEN active_results.execution_time > 0 THEN active_results.execution_time END) as avg_execution_time,
                    CASE 
                        WHEN SUM(CASE WHEN active_results.execution_time > 0 THEN active_results.execution_time END) > 0
                        THEN SUM(CASE WHEN active_results.execution_time > 0 THEN active_results.completion_tokens ELSE 0 END) * 1.0 /
                             SUM(CASE WHEN active_results.execution_time > 0 THEN active_results.execution_time END)
                        ELSE 0
                    END as tokens_per_second,
                    SUM(CASE WHEN active_results.execution_time > 0
                        AND NOT active_results.response_missing AND active_results.error_message IS NULL
                        THEN 1.0 ELSE 0 END) /
                    NULLIF(SUM(CASE WHEN active_results.execution_time > 0
                        AND NOT active_results.response_missing AND active_results.error_message IS NULL
                        THEN active_results.execution_time ELSE 0 END), 0) as decisions_per_second,
                    MAX(runs.total_problems) as question_count
                FROM active_results
                JOIN runs ON active_results.run_id = runs.id
                WHERE runs.benchmark_suite = ?
                GROUP BY runs.model_name
            )
            SELECT
                r.model_name,
                r.benchmark_suite,
                r.metadata,
                r.total_passed as passed_count,
                r.total_problems as question_count,
                CASE WHEN r.score IS NOT NULL THEN r.score ELSE 0 END as avg_score,
                CASE WHEN r.score IS NOT NULL THEN r.score ELSE 0 END as max_score,
                CASE WHEN r.score IS NOT NULL THEN r.score ELSE 0 END as min_score,
                CASE WHEN r.total_cost IS NOT NULL THEN r.total_cost ELSE 0 END as avg_cost,
                CASE WHEN r.total_cost IS NOT NULL THEN r.total_cost ELSE 0 END as total_cost,
                COALESCE(r.total_input_tokens, 0) as total_input_tokens,
                COALESCE(r.total_cached_input_tokens, 0) as total_cached_input_tokens,
                COALESCE(r.total_output_tokens, 0) as total_output_tokens,
                COALESCE(r.total_reasoning_tokens, 0) as total_reasoning_tokens,
                COALESCE(r.total_tokens, 0) as total_tokens,
                COALESCE(r.token_details_available, 0) as token_details_available,
                COALESCE(r.token_details_complete, 0) as token_details_complete,
                r.completed_at as completed_at,
                COALESCE(r.completed_at, r.started_at) as latest_run,
                r.id as latest_run_id,
                COALESCE(perf.error_rate, 0) as error_rate,
                COALESCE(perf.avg_execution_time, 0) as avg_execution_time,
                COALESCE(perf.tokens_per_second, 0) as tokens_per_second,
                COALESCE(perf.decisions_per_second, 0) as decisions_per_second,
                COALESCE(perf.question_count, r.total_problems, 0) as avg_total_problems
            FROM runs r
            LEFT JOIN perf ON r.model_name = perf.model_name
            WHERE r.benchmark_suite = ?
            ORDER BY avg_score DESC
        """,
            (validated_suite, validated_suite, validated_suite),
        )
        rows = []
        ranking_rows = cursor.fetchall()
        result_counts = self._result_status_counts(validated_suite)
        incomplete_v1_ids = [
            row["latest_run_id"]
            for row in ranking_rows
            if row["benchmark_suite"] == "v1"
            and result_counts.get(row["latest_run_id"], (0, 0, 0))[1]
            and not benchmark_version_status(row["metadata"], row["model_name"])[
                "is_stale"
            ]
        ]
        active_summaries = self._active_run_summaries(incomplete_v1_ids)
        for row in ranking_rows:
            data = dict(row)
            (
                retryable_problem_count,
                incomplete_problem_count,
                output_limited_problem_count,
            ) = result_counts.get(data["latest_run_id"], (0, 0, 0))
            data["retryable_problem_count"] = retryable_problem_count
            data["incomplete_problem_count"] = incomplete_problem_count
            data["output_limited_problem_count"] = output_limited_problem_count
            data["token_details_available"] = bool(data["token_details_available"])
            data["token_details_complete"] = bool(data["token_details_complete"])
            data.update(suite_fields(data["benchmark_suite"]))
            data["latest_run_slug"] = run_slug(
                data["model_name"], data["benchmark_suite"]
            )
            raw_metadata = data.pop("metadata", None)
            metadata = load_metadata(raw_metadata)
            if data["benchmark_suite"] != "decisions_v1":
                data.pop("decisions_per_second")
            if data["benchmark_suite"] == "decisions_v1":
                summary = self._decision_summary(data["latest_run_id"])
                data["brier"] = summary.get("brier")
                data["accuracy"] = summary.get("accuracy")
                data["probability_score"] = summary["probability_score"]
                data["primary_metric"] = "decision_score"
                for key in ("avg_score", "max_score", "min_score"):
                    data[key] = 100 * summary["decision_score"]
            base_model = re.sub(r":code(?:-ptc)?$", "", data["model_name"])
            named_effort = re.search(
                r":(none|minimal|low|medium|high|xhigh|max)$", base_model
            )
            data["reasoning_effort"] = (
                named_effort.group(1)
                if named_effort
                else (
                    metadata.get("reasoning_effort")
                    if base_model in REASONING_EFFORT_DISPLAY_MODELS
                    and isinstance(metadata.get("reasoning_effort"), str)
                    and metadata.get("reasoning_effort")
                    in {"none", "minimal", "low", "medium", "high", "xhigh", "max"}
                    else None
                )
            )
            data["composition"] = None
            version_status = benchmark_version_status(raw_metadata, data["model_name"])
            if (
                data["benchmark_suite"] == "v1"
                and incomplete_problem_count
                and not version_status["is_stale"]
            ):
                summary = active_summaries[data["latest_run_id"]]
                data.update(
                    passed_count=summary["total_passed"],
                    question_count=summary["total_problems"],
                    avg_total_problems=summary["total_problems"],
                    avg_score=summary["score"],
                    min_score=summary["score"],
                    max_score=summary["score"],
                    avg_cost=summary["total_cost"],
                    **{
                        key: summary[key]
                        for key in (
                            "total_cost",
                            "total_input_tokens",
                            "total_cached_input_tokens",
                            "total_output_tokens",
                            "total_reasoning_tokens",
                            "total_tokens",
                            "token_details_available",
                            "token_details_complete",
                        )
                    },
                )
            data.update(version_status)
            data.update(
                benchmark_completion_status(
                    data["question_count"],
                    data.pop("completed_at", None),
                    is_stale=version_status["is_stale"],
                    retryable_problem_count=retryable_problem_count,
                    incomplete_problem_count=incomplete_problem_count,
                    output_limited_problem_count=output_limited_problem_count,
                    suite=data["benchmark_suite"],
                )
            )
            rows.append(data)
        return sorted(
            rows,
            key=lambda row: (
                row["is_stale"],
                not row["is_complete"],
                -row["avg_score"],
                row["model_name"],
            ),
        )

    def get_category_stats(self, run_id: int) -> List[Dict[str, Any]]:
        """Get statistics grouped by category for a run."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT 
                category,
                problem_type,
                COUNT(*) as total,
                SUM(CASE WHEN passed THEN 1 ELSE 0 END) as passed,
                CASE WHEN SUM(weight) > 0 THEN SUM(({DECISION_RESULT_SCORE_SQL}) * weight) / SUM(weight) * 100 ELSE 0 END as avg_score
            FROM results r
            JOIN (
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
            JOIN runs ON runs.id = r.run_id
            GROUP BY category, problem_type
            ORDER BY problem_type, category
        """,
            (run_id,),
        )
        return [dict(row) for row in cursor.fetchall()]

    # =========================================================================
    # COMPARISON OPERATIONS
    # =========================================================================

    def _shared_result_summary(
        self, run_id: int, model_name: str, suite: str, rows
    ) -> dict[str, Any]:
        timed = [row for row in rows if (row["execution_time"] or 0) > 0]
        elapsed = sum(row["execution_time"] for row in timed)
        output = sum(row["completion_tokens"] or 0 for row in timed)
        weight = sum(row["weight"] or 0 for row in rows)
        score = sum((row["score"] or 0) * (row["weight"] or 0) for row in rows)
        summary = {
            "latest_run_id": run_id,
            "avg_score": 100 * score / weight if weight > 0 else 0.0,
            "passed_count": sum(bool(row["passed"]) for row in rows),
            "total_cost": sum(row["cost"] or 0 for row in rows),
            "avg_execution_time": elapsed / len(timed) if timed else 0.0,
            "tokens_per_second": output / elapsed if timed else 0.0,
            "token_details_available": any(
                row["token_details_available"] for row in rows
            ),
            "token_details_complete": all(
                row["token_details_available"] for row in rows
            ),
            **{
                f"total_{column}": sum(row[column] or 0 for row in rows)
                for column in (
                    "input_tokens",
                    "cached_input_tokens",
                    "output_tokens",
                    "reasoning_tokens",
                )
            },
            "total_tokens": sum(row["total_tokens"] or 0 for row in rows),
        }
        summary["total_cost"] = self._display_cost(model_name, summary, total=True)
        if suite == "decisions_v1":
            metrics = [
                load_metadata(row["metadata"])["decision_metrics"] for row in rows
            ]
            summary.update(
                avg_score=100 * mean(decision_score(item) for item in metrics),
                decisions_per_second=len(timed) / elapsed if timed else 0.0,
                probability_score=mean(item["probability_score"] for item in metrics),
                accuracy=mean(item["correct"] for item in metrics),
                brier=mean(item["brier"] for item in metrics),
            )
        return summary

    def get_shared_comparison(
        self, run_ids: list[int], suite: str
    ) -> dict[str, Any] | None:
        """Summarize the completed questions shared by these runs."""
        conn = self._get_connection()
        encoded_ids = json.dumps(run_ids)
        runs = {
            row["id"]: row["model_name"]
            for row in conn.execute(
                """
                SELECT id, model_name FROM runs
                WHERE benchmark_suite = ? AND id IN (SELECT value FROM json_each(?))
                """,
                (validate_suite(suite), encoded_ids),
            )
        }
        if len(runs) != len(run_ids):
            return None
        results_by_run = {run_id: {} for run_id in run_ids}
        for row in conn.execute(
            """
            SELECT r.run_id, r.problem_name, r.score, r.weight, r.passed, r.cost,
                   r.execution_time, r.error_message, r.completion_tokens,
                   r.token_details_available, r.total_tokens, r.input_tokens,
                   r.cached_input_tokens, r.output_tokens, r.reasoning_tokens,
                   CASE WHEN r.response IS NULL THEN NULL
                        WHEN r.response = '' THEN '' ELSE 'nonempty' END AS response,
                   CASE WHEN json_valid(r.metadata) THEN json_object(
                       'problem_content_hash', json_extract(r.metadata, '$.problem_content_hash'),
                       'incomplete_reason', json_extract(r.metadata, '$.incomplete_reason'),
                       'max_tokens', json_extract(r.metadata, '$.max_tokens'),
                       'retry_waived', json(CASE
                           WHEN json_type(r.metadata, '$.retry_waived') = 'true'
                           THEN 'true' ELSE 'false' END),
                       'decision_metrics', json_extract(r.metadata, '$.decision_metrics')
                   ) END AS metadata
            FROM results r
            JOIN (
                SELECT MAX(id) AS id FROM results
                WHERE invalidated_at IS NULL AND run_id IN (SELECT value FROM json_each(?))
                GROUP BY run_id, problem_name
            ) latest ON latest.id = r.id
            """,
            (encoded_ids,),
        ):
            results_by_run[row["run_id"]][row["problem_name"]] = row
        shared, missed = _shared_comparison_coverage(results_by_run, suite)
        return {
            "question_count": len(shared),
            "missed_questions_by_run": missed,
            "models": [
                self._shared_result_summary(
                    run_id,
                    runs[run_id],
                    suite,
                    [results_by_run[run_id][problem] for problem in shared],
                )
                for run_id in run_ids
                if shared
            ],
        }

    def compare_runs(
        self, run_id_1: int, run_id_2: int, *, shared_completed: bool = False
    ) -> dict[str, Any]:
        """Compare two runs problem by problem."""
        results_1 = {r["problem_name"]: r for r in self.get_run_results(run_id_1)}
        results_2 = {r["problem_name"]: r for r in self.get_run_results(run_id_2)}

        # Get run info for model names
        run1_info = self.get_run(run_id_1)
        run2_info = self.get_run(run_id_2)

        suite = run1_info["benchmark_suite"] if run1_info else "v1"
        if shared_completed:
            problems, missed = _shared_comparison_coverage(
                {run_id_1: results_1, run_id_2: results_2}, suite
            )
        else:
            problems = sorted(set(results_1) | set(results_2))

        comparison = []
        for problem in problems:
            r1 = results_1.get(problem, {})
            r2 = results_2.get(problem, {})

            comparison.append(
                {
                    "problem_name": problem,
                    "prompt": r1.get("prompt") or r2.get("prompt"),
                    "run1_passed": r1.get("passed"),
                    "run1_score": r1.get("score"),
                    "run1_result_id": r1.get("id"),
                    "run1_result_slug": r1.get("slug"),
                    "run1_response": r1.get("response"),
                    "run1_error_message": r1.get("error_message"),
                    "run1_incomplete_reason": incomplete_reason_from_metadata(
                        r1.get("metadata")
                    ),
                    "run1_output_tokens": r1.get("output_tokens")
                    or r1.get("completion_tokens"),
                    "run1_execution_time": r1.get("execution_time"),
                    "run1_answer_passed": answer_passed_from_metadata(
                        r1.get("metadata")
                    ),
                    "run2_passed": r2.get("passed"),
                    "run2_score": r2.get("score"),
                    "run2_result_id": r2.get("id"),
                    "run2_result_slug": r2.get("slug"),
                    "run2_response": r2.get("response"),
                    "run2_error_message": r2.get("error_message"),
                    "run2_incomplete_reason": incomplete_reason_from_metadata(
                        r2.get("metadata")
                    ),
                    "run2_output_tokens": r2.get("output_tokens")
                    or r2.get("completion_tokens"),
                    "run2_execution_time": r2.get("execution_time"),
                    "run2_answer_passed": answer_passed_from_metadata(
                        r2.get("metadata")
                    ),
                    "delta": (r2.get("score", 0) or 0) - (r1.get("score", 0) or 0),
                    "status_changed": (
                        r1.get("passed") != r2.get("passed") if r1 and r2 else None
                    ),
                }
            )

        payload = {
            "run1": {
                "id": run_id_1,
                "slug": run1_info.get("slug") if run1_info else None,
                "model_name": run1_info.get("model_name") if run1_info else None,
                "benchmark_suite": (
                    run1_info.get("benchmark_suite") if run1_info else None
                ),
                "corpus_revision": (
                    run1_info.get("corpus_revision") if run1_info else None
                ),
            },
            "run2": {
                "id": run_id_2,
                "slug": run2_info.get("slug") if run2_info else None,
                "model_name": run2_info.get("model_name") if run2_info else None,
                "benchmark_suite": (
                    run2_info.get("benchmark_suite") if run2_info else None
                ),
                "corpus_revision": (
                    run2_info.get("corpus_revision") if run2_info else None
                ),
            },
            "problems": comparison,
            "improved": sum(1 for c in comparison if c["delta"] > 0),
            "regressed": sum(1 for c in comparison if c["delta"] < 0),
            "unchanged": sum(1 for c in comparison if c["delta"] == 0),
        }
        if shared_completed:
            payload["shared_question_count"] = len(problems)
            for key, run_id, run, results in (
                ("run1", run_id_1, run1_info, results_1),
                ("run2", run_id_2, run2_info, results_2),
            ):
                payload[key]["missed_question_count"] = missed[run_id]
                payload[key]["score"] = (
                    self._shared_result_summary(
                        run["id"],
                        run["model_name"],
                        suite,
                        [results[problem] for problem in problems],
                    )["avg_score"]
                    if problems
                    else None
                )
        return payload

    def compare_runs_by_key(
        self, run_key_1: str, run_key_2: str
    ) -> Optional[Dict[str, Any]]:
        run_id_1 = self._resolve_run_id(run_key_1)
        run_id_2 = self._resolve_run_id(run_key_2)
        if run_id_1 is None or run_id_2 is None:
            return None
        return self.compare_runs(run_id_1, run_id_2)

    def get_all_problems(self, suite: str = "v1") -> List[str]:
        """Get list of all unique problem names."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT DISTINCT problem_name 
            FROM results r
            JOIN runs ON r.run_id = runs.id
            WHERE r.invalidated_at IS NULL
              AND runs.benchmark_suite = ?
            ORDER BY problem_name
        """,
            (validate_suite(suite),),
        )
        return [row["problem_name"] for row in cursor.fetchall()]

    def get_problem_stats(
        self, suite: str = "v1", *, include_models_solved: bool = True
    ) -> List[Dict[str, Any]]:
        """Get aggregated statistics for all problems across all runs."""
        validated_suite = validate_suite(suite)
        conn = self._get_connection()
        cursor = conn.cursor()
        models_solved_sql = (
            "GROUP_CONCAT(DISTINCT CASE WHEN r.passed THEN runs.model_name ELSE NULL END) as models_solved"
            if include_models_solved
            else "NULL as models_solved"
        )
        metadata_select = (
            "r.metadata" if validated_suite == "decisions_v1" else "NULL AS metadata"
        )
        cursor.execute(
            f"""
            WITH active_results AS (
                SELECT r.run_id, r.problem_name, r.problem_type, r.category,
                       r.expected, r.passed, r.score, {metadata_select}
                FROM results r
                JOIN (
                    SELECT run_id, problem_name, MAX(id) AS id
                    FROM results
                    WHERE invalidated_at IS NULL
                      AND run_id IN (SELECT id FROM runs WHERE benchmark_suite = ?)
                    GROUP BY run_id, problem_name
                ) latest ON latest.id = r.id
            )
            SELECT 
                r.problem_name,
                r.problem_type,
                r.category,
                r.expected,
                runs.benchmark_suite,
                COUNT(DISTINCT runs.id) as total_attempts,
                COUNT(DISTINCT runs.model_name) as models_attempted,
                SUM(CASE WHEN r.passed THEN 1 ELSE 0 END) as total_passed,
                SUM(CASE WHEN r.passed THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as pass_rate,
                AVG({DECISION_RESULT_SCORE_SQL}) * 100 as avg_score,
                MAX({DECISION_RESULT_SCORE_SQL}) * 100 as best_score,
                MIN({DECISION_RESULT_SCORE_SQL}) * 100 as worst_score,
                {models_solved_sql},
                COUNT(DISTINCT CASE WHEN r.passed THEN runs.model_name ELSE NULL END) as solved_by_count
            FROM active_results r
            JOIN runs ON r.run_id = runs.id
            WHERE runs.benchmark_suite = ?
            GROUP BY r.problem_name, r.problem_type, r.category
            ORDER BY pass_rate ASC, r.problem_name
        """,
            (validated_suite, validated_suite),
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_all_models(self, suite: str = "v1") -> List[str]:
        """Get list of all unique model names."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT DISTINCT model_name
            FROM runs
            WHERE benchmark_suite = ?
            ORDER BY model_name
        """,
            (validate_suite(suite),),
        )
        return [row["model_name"] for row in cursor.fetchall()]
