"""Database manager for storing benchmark results."""

import sqlite3
import json
import threading
import uuid
from datetime import datetime
from typing import Optional

from src.llm_client import normalize_model_name
from src.benchmark_suite import suite_from_metadata, validate_suite


class BenchmarkDatabase:
    """Manages SQLite database for benchmark results."""

    RECENT_MODEL_WINDOW = "-3 months"

    def __init__(self, db_path: str = ":memory:", readonly: bool = False):
        """Initialize database connection and create tables if needed.

        Args:
            db_path: SQLite database path or :memory:
            readonly: Support opening the database connection in read-only mode
        """
        self.db_path = db_path
        self.readonly = readonly
        if db_path == ":memory:":
            if readonly:
                raise ValueError("In-memory database cannot be opened read-only")
            self._connection_target = (
                f"file:brumark-{uuid.uuid4().hex}?mode=memory&cache=shared"
            )
            self._connection_kwargs = {"uri": True}
        else:
            import os

            self._connection_target = (
                f"file:{os.path.abspath(db_path)}?mode=ro" if readonly else db_path
            )
            self._connection_kwargs = {"uri": True} if readonly else {}
        # Use thread-local storage for connections
        self.local = threading.local()
        # Create initial connection in main thread
        self.conn = self._connect()
        if not readonly:
            self._create_tables()

    def _connect(self):
        conn = sqlite3.connect(
            self._connection_target,
            check_same_thread=False,
            **self._connection_kwargs,
        )
        conn.row_factory = sqlite3.Row
        # Keep sorts and subquery temp tables in memory instead of spilling to disk.
        conn.execute("PRAGMA temp_store = MEMORY")
        if self.db_path != ":memory:":
            conn.execute("PRAGMA cache_size = -64000")
            conn.execute("PRAGMA mmap_size = 268435456")
        return conn

    def _get_connection(self):
        """Get thread-local database connection."""
        if not hasattr(self.local, "conn"):
            self.local.conn = self._connect()
        return self.local.conn

    def _create_tables(self):
        """Create database tables if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Runs table - tracks each benchmark run
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                benchmark_suite TEXT NOT NULL DEFAULT 'v1',
                started_at TIMESTAMP NOT NULL,
                completed_at TIMESTAMP,
                total_problems INTEGER,
                total_passed INTEGER,
                total_failed INTEGER,
                score REAL,
                metadata TEXT,
                total_cost REAL DEFAULT 0.0,
                total_input_tokens INTEGER DEFAULT 0,
                total_cached_input_tokens INTEGER DEFAULT 0,
                total_output_tokens INTEGER DEFAULT 0,
                total_reasoning_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                token_details_available INTEGER DEFAULT 0,
                token_details_complete INTEGER DEFAULT 0
            )
        """)

        # Results table - individual problem results
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                problem_name TEXT NOT NULL,
                problem_type TEXT NOT NULL,
                category TEXT NOT NULL,
                prompt TEXT NOT NULL,
                response TEXT,
                expected TEXT,
                passed BOOLEAN NOT NULL,
                score REAL DEFAULT 0.0,
                weight REAL DEFAULT 1.0,
                error_message TEXT,
                execution_time REAL,
                prompt_tokens INTEGER DEFAULT 0,
                completion_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                input_tokens INTEGER DEFAULT 0,
                cached_input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                reasoning_tokens INTEGER DEFAULT 0,
                token_details_available INTEGER DEFAULT 0,
                cost REAL DEFAULT 0.0,
                created_at TIMESTAMP NOT NULL,
                metadata TEXT,
                FOREIGN KEY (run_id) REFERENCES runs(id)
            )
        """)

        # Create indexes for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_results_run_id 
            ON results(run_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_results_problem_type 
            ON results(problem_type)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_runs_model_name 
            ON runs(model_name)
        """)

        # Migrate: Add weight column if it doesn't exist (for existing databases)
        try:
            cursor.execute("SELECT weight FROM results LIMIT 1")
        except sqlite3.OperationalError:
            # Column doesn't exist, add it
            cursor.execute("ALTER TABLE results ADD COLUMN weight REAL DEFAULT 1.0")

        # Migrate: Add cost column if it doesn't exist (for existing databases)
        try:
            cursor.execute("SELECT cost FROM results LIMIT 1")
        except sqlite3.OperationalError:
            # Column doesn't exist, add it
            cursor.execute("ALTER TABLE results ADD COLUMN cost REAL DEFAULT 0.0")

        # Migrate: Add total_cost column to runs if it doesn't exist
        try:
            cursor.execute("SELECT total_cost FROM runs LIMIT 1")
        except sqlite3.OperationalError:
            # Column doesn't exist, add it
            cursor.execute("ALTER TABLE runs ADD COLUMN total_cost REAL DEFAULT 0.0")

        for column in (
            "total_input_tokens",
            "total_cached_input_tokens",
            "total_output_tokens",
            "total_reasoning_tokens",
            "total_tokens",
            "token_details_available",
            "token_details_complete",
        ):
            try:
                cursor.execute(f"SELECT {column} FROM runs LIMIT 1")
            except sqlite3.OperationalError:
                cursor.execute(
                    f"ALTER TABLE runs ADD COLUMN {column} INTEGER DEFAULT 0"
                )

        for column in (
            "input_tokens",
            "cached_input_tokens",
            "output_tokens",
            "reasoning_tokens",
            "token_details_available",
        ):
            try:
                cursor.execute(f"SELECT {column} FROM results LIMIT 1")
            except sqlite3.OperationalError:
                cursor.execute(
                    f"ALTER TABLE results ADD COLUMN {column} INTEGER DEFAULT 0"
                )

        cursor.execute("""
            UPDATE results
            SET input_tokens = COALESCE(prompt_tokens, 0)
            WHERE COALESCE(input_tokens, 0) = 0
        """)
        cursor.execute("""
            UPDATE results
            SET output_tokens = COALESCE(completion_tokens, 0)
            WHERE COALESCE(output_tokens, 0) = 0
        """)

        # Migrate: Add result invalidation fields for resumable repair runs
        try:
            cursor.execute("SELECT invalidated_at FROM results LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE results ADD COLUMN invalidated_at TIMESTAMP")

        try:
            cursor.execute("SELECT invalidation_reason FROM results LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE results ADD COLUMN invalidation_reason TEXT")

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_results_run_problem_active
            ON results(run_id, problem_name, invalidated_at)
        """)

        if "benchmark_suite" not in {
            row[1] for row in cursor.execute("PRAGMA table_info(runs)")
        }:
            cursor.execute(
                "ALTER TABLE runs ADD COLUMN benchmark_suite TEXT NOT NULL DEFAULT 'v1'"
            )
        for row in cursor.execute("SELECT id, metadata FROM runs").fetchall():
            cursor.execute(
                "UPDATE runs SET benchmark_suite = ? WHERE id = ?",
                (suite_from_metadata(row["metadata"]), row["id"]),
            )
        cursor.execute("DROP INDEX IF EXISTS idx_runs_model_name_unique")
        self._coalesce_duplicate_model_runs(cursor)
        self._recompute_all_runs_with_cursor(cursor)

        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_runs_model_suite_unique
            ON runs(model_name, benchmark_suite)
        """)
        if self.db_path == ":memory:":
            self._create_change_tracking(cursor)

        conn.commit()

    @staticmethod
    def _create_change_tracking(cursor):
        """Record the ID of each run that a statement writes.

        The snapshot export reads `changed_runs` to find the runs that changed
        after the previous export. Triggers record every write, including direct
        SQL from a script and writes from another connection.

        Only an in-memory database has this table. One process owns that
        database, so no other process can clear a mark before the export reads it.
        """
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS changed_runs (
                run_id INTEGER PRIMARY KEY
            )
        """)
        events = (
            ("INSERT", ("NEW",)),
            ("UPDATE", ("OLD", "NEW")),
            ("DELETE", ("OLD",)),
        )
        for table, column in (("runs", "id"), ("results", "run_id")):
            for event, rows in events:
                # A plain INSERT with a WHERE clause does not depend on the
                # conflict policy of the statement that fires the trigger.
                marks = " ".join(
                    f"INSERT INTO changed_runs (run_id) SELECT {row}.{column} "
                    f"WHERE NOT EXISTS (SELECT 1 FROM changed_runs "
                    f"WHERE run_id = {row}.{column});"
                    for row in rows
                )
                cursor.execute(
                    f"CREATE TRIGGER IF NOT EXISTS {table}_{event.lower()}_marks_changed_run "
                    f"AFTER {event} ON {table} BEGIN {marks} END"
                )

    def _coalesce_duplicate_model_runs(self, cursor):
        """Collapse old multi-run-per-model data into one canonical run."""
        cursor.execute("""
            SELECT id, model_name, benchmark_suite
            FROM runs
            ORDER BY model_name, started_at DESC, id DESC
        """)
        runs_by_model = {}
        for row in cursor.fetchall():
            runs_by_model.setdefault(
                (row["model_name"], row["benchmark_suite"]), []
            ).append(row["id"])

        for run_ids in runs_by_model.values():
            if len(run_ids) <= 1:
                continue

            canonical_id = run_ids[0]
            duplicate_ids = run_ids[1:]
            placeholders = ",".join("?" for _ in duplicate_ids)

            cursor.execute(
                f"UPDATE results SET run_id = ? WHERE run_id IN ({placeholders})",
                [canonical_id, *duplicate_ids],
            )
            cursor.execute(
                f"DELETE FROM runs WHERE id IN ({placeholders})",
                duplicate_ids,
            )
            self._recompute_run_with_cursor(cursor, canonical_id)

    def _recompute_all_runs_with_cursor(self, cursor):
        """Refresh cached totals for all canonical runs that have results."""
        cursor.execute("""
            SELECT DISTINCT runs.id
            FROM runs
            JOIN results ON results.run_id = runs.id
        """)
        for row in cursor.fetchall():
            self._recompute_run_with_cursor(cursor, row["id"])

    def _run_stats_with_cursor(self, cursor, run_id: int):
        cursor.execute(
            """
            SELECT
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
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
        """,
            (run_id,),
        )
        return cursor.fetchone()

    def _recompute_run_with_cursor(self, cursor, run_id: int):
        """Recompute one run from latest non-invalidated result per problem."""
        stats = self._run_stats_with_cursor(cursor, run_id)
        cursor.execute(
            """
            UPDATE runs
            SET total_problems = ?,
                total_passed = ?,
                total_failed = ?,
                score = ?,
                total_cost = ?,
                total_input_tokens = ?,
                total_cached_input_tokens = ?,
                total_output_tokens = ?,
                total_reasoning_tokens = ?,
                total_tokens = ?,
                token_details_available = ?,
                token_details_complete = ?
            WHERE id = ?
        """,
            (
                stats["total"] or 0,
                stats["passed"] or 0,
                stats["failed"] or 0,
                stats["score"] or 0.0,
                stats["total_cost"] or 0.0,
                stats["total_input_tokens"] or 0,
                stats["total_cached_input_tokens"] or 0,
                stats["total_output_tokens"] or 0,
                stats["total_reasoning_tokens"] or 0,
                stats["total_tokens"] or 0,
                stats["token_details_available"] or 0,
                stats["token_details_complete"] or 0,
                run_id,
            ),
        )

    def create_run(
        self,
        model_name: str,
        metadata: Optional[str] = None,
        suite: Optional[str] = None,
    ) -> int:
        """Create a new benchmark run.

        Args:
            model_name: Name of the model being tested
            metadata: Optional JSON metadata

        Returns:
            Run ID
        """
        model_name = normalize_model_name(model_name)
        suite = validate_suite(suite or suite_from_metadata(metadata))
        if suite_from_metadata(metadata) != suite:
            if suite_from_metadata(metadata) != "v1":
                raise ValueError("Run metadata suite does not match requested suite")
            metadata = json.dumps(
                {**json.loads(metadata or "{}"), "benchmark_suite": suite}
            )
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM runs WHERE model_name = ? AND benchmark_suite = ?",
            (model_name, suite),
        )
        row = cursor.fetchone()
        if row:
            if metadata is not None:
                cursor.execute(
                    "UPDATE runs SET metadata = ? WHERE id = ?",
                    (metadata, row["id"]),
                )
                conn.commit()
            return row["id"]

        try:
            cursor.execute(
                """
                INSERT INTO runs (model_name, started_at, metadata, benchmark_suite)
                VALUES (?, ?, ?, ?)
            """,
                (model_name, datetime.now(), metadata, suite),
            )
        except sqlite3.IntegrityError:
            cursor.execute(
                "SELECT id FROM runs WHERE model_name = ? AND benchmark_suite = ?",
                (model_name, suite),
            )
            row = cursor.fetchone()
            if row:
                return row["id"]
            raise
        conn.commit()
        return cursor.lastrowid

    def get_run(self, run_id: int):
        """Get one benchmark run by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM runs WHERE id = ?", (run_id,))
        return cursor.fetchone()

    def get_latest_run_for_model(self, model_name: str, suite: str = "v1"):
        """Get the latest run for a model, completed or not."""
        model_name = normalize_model_name(model_name)
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM runs
            WHERE model_name = ? AND benchmark_suite = ?
            ORDER BY started_at DESC, id DESC
            LIMIT 1
        """,
            (model_name, validate_suite(suite)),
        )
        return cursor.fetchone()

    def update_run_metadata(self, run_id: int, metadata: Optional[str]) -> None:
        """Update benchmark settings metadata for an existing run."""
        conn = self._get_connection()
        self._validate_run_suite_metadata(conn, run_id, metadata)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE runs SET metadata = ? WHERE id = ?",
            (metadata, run_id),
        )
        conn.commit()

    @staticmethod
    def _validate_run_suite_metadata(conn, run_id, metadata):
        row = conn.execute(
            "SELECT benchmark_suite FROM runs WHERE id = ?", (run_id,)
        ).fetchone()
        if row and row["benchmark_suite"] != suite_from_metadata(metadata):
            raise ValueError(f"Cannot change suite of run {run_id}")

    def delete_run(self, run_id: int) -> None:
        """Delete a run and its results from the runtime cache."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        conn.commit()

    def complete_run(
        self,
        run_id: int,
        total_problems: int,
        total_passed: int,
        total_failed: int,
        score: float,
        total_cost: float = 0.0,
        total_input_tokens: int = 0,
        total_cached_input_tokens: int = 0,
        total_output_tokens: int = 0,
        total_reasoning_tokens: int = 0,
        total_tokens: int = 0,
        token_details_available: bool = False,
        token_details_complete: bool = False,
        completed: bool = True,
    ):
        """Mark a run as completed and update statistics.

        Args:
            run_id: Run ID
            total_problems: Total number of problems attempted
            total_passed: Number of problems passed
            total_failed: Number of problems failed
            score: Overall score
            total_cost: Total cost of the run in USD
            total_input_tokens: Total input tokens from surviving results
            total_cached_input_tokens: Cached input tokens from surviving results
            total_output_tokens: Total output tokens from surviving results
            total_reasoning_tokens: Reasoning output tokens from surviving results
            total_tokens: Total tokens from surviving results
            token_details_available: Whether any surviving result has detail metrics
            token_details_complete: Whether all surviving results have detail metrics
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE runs 
            SET completed_at = ?,
                total_problems = ?,
                total_passed = ?,
                total_failed = ?,
                score = ?,
                total_cost = ?,
                total_input_tokens = ?,
                total_cached_input_tokens = ?,
                total_output_tokens = ?,
                total_reasoning_tokens = ?,
                total_tokens = ?,
                token_details_available = ?,
                token_details_complete = ?
            WHERE id = ?
        """,
            (
                datetime.now() if completed else None,
                total_problems,
                total_passed,
                total_failed,
                score,
                total_cost,
                total_input_tokens,
                total_cached_input_tokens,
                total_output_tokens,
                total_reasoning_tokens,
                total_tokens,
                token_details_available,
                token_details_complete,
                run_id,
            ),
        )
        conn.commit()

    def save_result(
        self,
        run_id: int,
        problem_name: str,
        problem_type: str,
        category: str,
        prompt: str,
        response: Optional[str],
        expected: str,
        passed: bool,
        score: float = 0.0,
        weight: float = 1.0,
        error_message: Optional[str] = None,
        execution_time: Optional[float] = None,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        total_tokens: int = 0,
        input_tokens: Optional[int] = None,
        cached_input_tokens: int = 0,
        output_tokens: Optional[int] = None,
        reasoning_tokens: int = 0,
        token_details_available: bool = False,
        cost: float = 0.0,
        metadata: Optional[str] = None,
    ):
        """Save a single problem result.

        Args:
            run_id: Run ID this result belongs to
            problem_name: Name of the problem
            problem_type: Type (qa, coding, analysis)
            category: Problem category
            prompt: The prompt sent to the model
            response: Model's response
            expected: Expected answer/output
            passed: Whether the test passed
            score: Partial score (0.0 to 1.0, where 1.0 = fully passed)
            weight: Weight/points for this problem (default: 1.0)
            error_message: Error message if failed
            execution_time: Time taken to execute
            prompt_tokens: Number of prompt tokens used
            completion_tokens: Number of completion tokens used
            total_tokens: Total tokens used
            input_tokens: Input tokens used
            cached_input_tokens: Cached input tokens included in input usage
            output_tokens: Output tokens used
            reasoning_tokens: Reasoning tokens included in output usage
            token_details_available: Whether provider returned detailed token metrics
            cost: Cost of this API call in USD
            metadata: Optional JSON metadata
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        input_tokens = prompt_tokens if input_tokens is None else input_tokens
        output_tokens = completion_tokens if output_tokens is None else output_tokens
        cursor.execute(
            """
            INSERT INTO results (
                run_id, problem_name, problem_type, category, prompt, 
                response, expected, passed, score, weight, error_message, execution_time,
                prompt_tokens, completion_tokens, total_tokens,
                input_tokens, cached_input_tokens, output_tokens, reasoning_tokens,
                token_details_available, cost,
                created_at, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                run_id,
                problem_name,
                problem_type,
                category,
                prompt,
                response,
                expected,
                passed,
                score,
                weight,
                error_message,
                execution_time,
                prompt_tokens,
                completion_tokens,
                total_tokens,
                input_tokens,
                cached_input_tokens,
                output_tokens,
                reasoning_tokens,
                token_details_available,
                cost,
                datetime.now(),
                metadata,
            ),
        )
        conn.commit()

    def invalidate_results(
        self, run_id: int, problem_name: str, reason: Optional[str] = None
    ) -> int:
        """Mark active results for a problem as invalidated.

        Invalidated rows are retained as audit history and excluded from active
        run scoring.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE results
            SET invalidated_at = ?,
                invalidation_reason = ?
            WHERE run_id = ?
              AND problem_name = ?
              AND invalidated_at IS NULL
        """,
            (datetime.now(), reason, run_id, problem_name),
        )
        conn.commit()
        return cursor.rowcount

    def update_result_metadata(self, result_id: int, metadata: Optional[str]) -> None:
        """Replace metadata for one result row."""
        conn = self._get_connection()
        conn.execute(
            "UPDATE results SET metadata = ? WHERE id = ?",
            (metadata, result_id),
        )
        conn.commit()

    def reset_run_for_fresh_execution(
        self,
        run_id: int,
        metadata: Optional[str],
        reason: Optional[str] = None,
    ) -> int:
        """Reset canonical run before a fresh benchmark execution."""
        conn = self._get_connection()
        self._validate_run_suite_metadata(conn, run_id, metadata)
        cursor = conn.cursor()
        now = datetime.now()
        cursor.execute(
            """
            UPDATE results
            SET invalidated_at = ?,
                invalidation_reason = ?
            WHERE run_id = ?
              AND invalidated_at IS NULL
        """,
            (now, reason, run_id),
        )
        invalidated = cursor.rowcount
        cursor.execute(
            """
            UPDATE runs
            SET started_at = ?,
                completed_at = NULL,
                total_problems = 0,
                total_passed = 0,
                total_failed = 0,
                score = 0,
                total_cost = 0,
                total_input_tokens = 0,
                total_cached_input_tokens = 0,
                total_output_tokens = 0,
                total_reasoning_tokens = 0,
                total_tokens = 0,
                token_details_available = 0,
                token_details_complete = 0,
                metadata = ?
            WHERE id = ?
        """,
            (now, metadata, run_id),
        )
        conn.commit()
        return invalidated

    def invalidate_results_not_in_problem_names(
        self,
        run_id: int,
        problem_names: set[str],
        reason: Optional[str] = None,
    ) -> int:
        """Invalidate active run results whose problems are no longer in corpus."""
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now()

        if not problem_names:
            cursor.execute(
                """
                UPDATE results
                SET invalidated_at = ?,
                    invalidation_reason = ?
                WHERE run_id = ?
                  AND invalidated_at IS NULL
            """,
                (now, reason, run_id),
            )
        else:
            placeholders = ",".join("?" for _ in problem_names)
            cursor.execute(
                f"""
                UPDATE results
                SET invalidated_at = ?,
                    invalidation_reason = ?
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                  AND problem_name NOT IN ({placeholders})
            """,
                [now, reason, run_id, *sorted(problem_names)],
            )

        conn.commit()
        return cursor.rowcount

    def update_active_result_weights(
        self,
        run_id: int,
        weights_by_problem: dict[str, float],
    ) -> int:
        """Sync active result weights from the current problem corpus."""
        if not weights_by_problem:
            return 0

        conn = self._get_connection()
        cursor = conn.cursor()
        updated = 0
        for problem_name, weight in weights_by_problem.items():
            cursor.execute(
                """
                UPDATE results
                SET weight = ?
                WHERE run_id = ?
                  AND problem_name = ?
                  AND invalidated_at IS NULL
                  AND COALESCE(weight, -1) != ?
            """,
                (float(weight), run_id, problem_name, float(weight)),
            )
            updated += cursor.rowcount

        conn.commit()
        return updated

    def get_active_run_results(self, run_id: int):
        """Get latest non-invalidated result per problem for a run."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT r.*
            FROM results r
            JOIN (
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
            ORDER BY r.created_at
        """,
            (run_id,),
        )
        return cursor.fetchall()

    def get_active_result_map(self, run_id: int):
        """Map problem name to latest active result row for a run."""
        return {row["problem_name"]: row for row in self.get_active_run_results(run_id)}

    def recompute_run(self, run_id: int, *, completed: bool = True):
        """Recompute run totals from latest active result rows."""
        rows = self.get_active_run_results(run_id)
        total = len(rows)
        passed = sum(1 for row in rows if row["passed"])
        failed = total - passed
        total_weight = sum(float(row["weight"] or 0.0) for row in rows)
        total_weighted_score = sum(
            float(row["score"] or 0.0) * float(row["weight"] or 0.0) for row in rows
        )
        score = (total_weighted_score / total_weight * 100.0) if total_weight else 0.0
        total_cost = sum(float(row["cost"] or 0.0) for row in rows)
        total_input_tokens = sum(int(row["input_tokens"] or 0) for row in rows)
        total_cached_input_tokens = sum(
            int(row["cached_input_tokens"] or 0) for row in rows
        )
        total_output_tokens = sum(int(row["output_tokens"] or 0) for row in rows)
        total_reasoning_tokens = sum(int(row["reasoning_tokens"] or 0) for row in rows)
        total_tokens = sum(int(row["total_tokens"] or 0) for row in rows)
        token_details_available = any(row["token_details_available"] for row in rows)
        token_details_complete = bool(rows) and all(
            row["token_details_available"] for row in rows
        )
        self.complete_run(
            run_id,
            total,
            passed,
            failed,
            score,
            total_cost,
            total_input_tokens,
            total_cached_input_tokens,
            total_output_tokens,
            total_reasoning_tokens,
            total_tokens,
            token_details_available,
            token_details_complete,
            completed=completed,
        )
        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "score": score,
            "total_cost": total_cost,
            "total_input_tokens": total_input_tokens,
            "total_cached_input_tokens": total_cached_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_reasoning_tokens": total_reasoning_tokens,
            "total_tokens": total_tokens,
            "token_details_available": token_details_available,
            "token_details_complete": token_details_complete,
            "rows": rows,
        }

    def get_run_results(self, run_id: int, active_only: bool = True):
        """Get all results for a specific run.

        Args:
            run_id: Run ID
            active_only: Return latest non-invalidated result per problem

        Returns:
            List of result rows
        """
        if active_only:
            return self.get_active_run_results(run_id)

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM results WHERE run_id = ?
            ORDER BY created_at
        """,
            (run_id,),
        )
        return cursor.fetchall()

    def get_run_stats(self, run_id: int):
        """Get statistics for a specific run.

        Args:
            run_id: Run ID

        Returns:
            Dictionary with statistics
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                problem_type,
                COUNT(*) as total,
                SUM(CASE WHEN passed THEN 1 ELSE 0 END) as passed,
                AVG(CASE WHEN passed THEN 1.0 ELSE 0.0 END) * 100 as pass_rate,
                AVG(score) * 100 as avg_score,
                AVG(execution_time) as avg_time,
                SUM(input_tokens) as total_input_tokens,
                SUM(cached_input_tokens) as total_cached_input_tokens,
                SUM(output_tokens) as total_output_tokens,
                SUM(reasoning_tokens) as total_reasoning_tokens,
                SUM(total_tokens) as total_tokens,
                AVG(total_tokens) as avg_tokens_per_problem
            FROM results r
            JOIN (
                SELECT problem_name, MAX(id) AS id
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                GROUP BY problem_name
            ) latest ON latest.id = r.id
            GROUP BY problem_type
        """,
            (run_id,),
        )
        return cursor.fetchall()

    def get_model_history(self, model_name: str, suite: str = "v1"):
        """Get all runs for a specific model.

        Args:
            model_name: Model name

        Returns:
            List of run rows
        """
        model_name = normalize_model_name(model_name)
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM runs
            WHERE model_name = ?
              AND benchmark_suite = ?
            ORDER BY started_at DESC
        """,
            (model_name, validate_suite(suite)),
        )
        return cursor.fetchall()

    def get_all_runs(self, suite: str = "v1"):
        """Get all benchmark runs.

        Returns:
            List of all run rows
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM runs
            WHERE benchmark_suite = ?
            ORDER BY started_at DESC
        """,
            (validate_suite(suite),),
        )
        return cursor.fetchall()

    def get_model_ranking(self, suite: str = "v1"):
        """Get aggregated model ranking data.

        Returns:
            List of dicts with model ranking information
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                model_name,
                benchmark_suite,
                total_passed as passed_count,
                total_problems as question_count,
                score as avg_score,
                score as max_score,
                total_cost as avg_cost,
                total_input_tokens,
                total_cached_input_tokens,
                total_output_tokens,
                total_reasoning_tokens,
                total_tokens,
                token_details_available,
                token_details_complete,
                COALESCE(completed_at, started_at) as latest_run,
                id as latest_run_id
            FROM runs
            WHERE benchmark_suite = ?
            ORDER BY score DESC
        """,
            (validate_suite(suite),),
        )
        return cursor.fetchall()

    def close(self):
        """Close database connections."""
        local_conn = getattr(self.local, "conn", None)
        if local_conn is not None and local_conn is not self.conn:
            local_conn.close()
        if hasattr(self, "conn"):
            self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
