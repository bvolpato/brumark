"""JSON snapshot storage for benchmark results.

SQLite is a disposable runtime cache. Committed JSON snapshots are the
portable source of truth.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import uuid
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any
from urllib.parse import quote
from src.benchmark_suite import snapshot_key, suite_from_metadata

SCHEMA_VERSION = 7
LEGACY_SCHEMA_VERSION = 1
IDLESS_MODEL_SCHEMA_VERSION = 4
MODEL_LAYOUT_SCHEMA_VERSIONS = {2, 3, 4, 5, 6, SCHEMA_VERSION}
DEFAULT_RESULTS_DIR = "benchmark_results"
RESULT_CHUNK_SIZE = 250
SNAPSHOT_READ_RETRIES = 5


def default_data_dir() -> Path:
    """Default local BruMark state directory (~/.brumark), overridable via BRUMARK_DATA_DIR."""
    configured = os.environ.get("BRUMARK_DATA_DIR", "").strip()
    return (
        Path(configured).expanduser().resolve()
        if configured
        else (Path.home() / ".brumark").resolve()
    )


def default_results_dir() -> str:
    """Default local results directory (~/.brumark/results), overridable via BRUMARK_RESULTS_DIR."""
    configured = os.environ.get("BRUMARK_RESULTS_DIR", "").strip()
    if configured:
        return str(Path(configured).expanduser().resolve())
    return str(default_data_dir() / "results")


def default_extra_problems_dirs() -> list[Path]:
    """Drop-in problem directories: ~/.brumark/problems plus BRUMARK_PROBLEMS_DIR entries."""
    dirs = [default_data_dir() / "problems"]
    raw = os.environ.get("BRUMARK_PROBLEMS_DIR", "").strip()
    if raw:
        for part in raw.split(os.pathsep):
            if part.strip():
                candidate = Path(part.strip()).expanduser().resolve()
                if candidate not in dirs:
                    dirs.append(candidate)
    return dirs


@dataclass(frozen=True)
class _ExportedRun:
    """The snapshot files that one export produced for one run."""

    model_snapshot: dict[str, Any]
    file_identities: dict[str, tuple[int, int, int, int]]


@dataclass(frozen=True)
class _ExportState:
    """The result of the last export of one database adapter."""

    directory: Path
    runs: dict[int, _ExportedRun]


@dataclass(frozen=True)
class _LoadedModel:
    """The snapshot files that the adapter holds for one run."""

    source: int
    signature: tuple | None
    model_name: str
    suite: str
    result_count: int
    chunk_count: int


@dataclass(frozen=True)
class _LoadState:
    """The result of the last `changed_only` load of one database adapter."""

    directories: tuple[Path, ...]
    models: dict[str, _LoadedModel]


class _FullLoadRequired(Exception):
    """A snapshot source has a layout that a partial load cannot read."""


RUN_COLUMNS = (
    "id",
    "model_name",
    "benchmark_suite",
    "started_at",
    "completed_at",
    "total_problems",
    "total_passed",
    "total_failed",
    "score",
    "metadata",
    "total_cost",
    "total_input_tokens",
    "total_cached_input_tokens",
    "total_output_tokens",
    "total_reasoning_tokens",
    "total_tokens",
    "token_details_available",
    "token_details_complete",
)

RESULT_COLUMNS = (
    "id",
    "run_id",
    "problem_name",
    "problem_type",
    "category",
    "prompt",
    "response",
    "expected",
    "passed",
    "score",
    "weight",
    "error_message",
    "execution_time",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "token_details_available",
    "cost",
    "created_at",
    "metadata",
    "invalidated_at",
    "invalidation_reason",
)

RUN_SNAPSHOT_COLUMNS = tuple(
    column for column in RUN_COLUMNS if column not in {"id", "benchmark_suite"}
)
RESULT_SNAPSHOT_COLUMNS = tuple(
    column
    for column in RESULT_COLUMNS
    if column not in {"id", "run_id", "input_tokens", "output_tokens"}
)


def acquire_results_lock(results_dir: str = DEFAULT_RESULTS_DIR):
    """Hold exclusive snapshot mutation lock until returned file is closed."""
    snapshot_dir = str(Path(results_dir).resolve())
    lock_id = hashlib.sha256(snapshot_dir.encode()).hexdigest()[:16]
    lock_path = Path(tempfile.gettempdir()) / f"brumark-results-{lock_id}.lock"
    lock_file = lock_path.open("a+")
    try:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        lock_file.seek(0)
        owner = lock_file.read().strip()
        lock_file.close()
        suffix = f" (owner pid: {owner})" if owner else ""
        raise RuntimeError(
            f"Another benchmark mutation is already running{suffix}"
        ) from exc

    lock_file.seek(0)
    lock_file.truncate()
    lock_file.write(str(os.getpid()))
    lock_file.flush()
    return lock_file


def export_results(
    db,
    results_dir: str = DEFAULT_RESULTS_DIR,
) -> dict[str, int]:
    """Export adapter contents into deterministic model-owned JSON snapshots.

    The adapter remembers its last export. A later export to the same directory
    reads only the runs that changed and links the other snapshots.
    """
    conn = db._get_connection()
    previous = getattr(db, "_snapshot_export_state", None)
    # A failed export leaves no state, so the next export compares every run.
    db._snapshot_export_state = None
    changed_run_ids = _claim_changed_runs(conn)
    directory = Path(results_dir).resolve()
    unchanged_runs = {}
    if (
        changed_run_ids is not None
        and previous is not None
        and previous.directory == directory
    ):
        unchanged_runs = {
            run_id: exported
            for run_id, exported in previous.runs.items()
            if run_id not in changed_run_ids
        }
    stats, exported_runs = _export_connection(conn, results_dir, unchanged_runs)
    if changed_run_ids is not None and exported_runs is not None:
        db._snapshot_export_state = _ExportState(directory, exported_runs)
    return stats


def export_database(
    db_path: str,
    results_dir: str = DEFAULT_RESULTS_DIR,
) -> dict[str, int]:
    """Export a legacy file-backed SQLite database into JSON snapshots."""
    db_file = Path(db_path)
    if not db_file.exists():
        raise FileNotFoundError(f"Database not found: {db_file}")

    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    try:
        return _export_connection(conn, results_dir)[0]
    finally:
        conn.close()


def _claim_changed_runs(conn: sqlite3.Connection) -> set[int] | None:
    """Return the runs written since the last claim, and clear their marks.

    Return None when the database cannot report changes. The export then
    compares every run with its snapshot.
    """
    if conn.in_transaction:
        # A commit here would also commit the open changes of the caller.
        return None
    try:
        run_ids = {row[0] for row in conn.execute("SELECT run_id FROM changed_runs")}
        # Clear the marks before the export reads a row. A write during the
        # export sets its mark again, so the next export includes that write.
        conn.executemany(
            "DELETE FROM changed_runs WHERE run_id = ?",
            [(run_id,) for run_id in run_ids],
        )
        conn.commit()
    except sqlite3.OperationalError:
        # A file-backed database has no such table, or a writer holds the table.
        conn.rollback()
        return None
    return run_ids


def _latest_run_results(conn: sqlite3.Connection, run_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT results.*
        FROM results
        JOIN (
            SELECT MAX(id) AS id
            FROM results
            WHERE run_id = ? AND invalidated_at IS NULL
            GROUP BY problem_name
        ) latest ON latest.id = results.id
        ORDER BY results.problem_name, results.created_at, results.id
        """,
        (run_id,),
    ).fetchall()
    return [_row_to_dict(row) for row in rows]


def _file_identity(path: Path) -> tuple[int, int, int, int]:
    stat = path.stat()
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)


def _snapshot_files_unchanged(target_dir: Path, exported: _ExportedRun) -> bool:
    try:
        return all(
            _file_identity(target_dir / path) == identity
            for path, identity in exported.file_identities.items()
        )
    except OSError:
        return False


def _export_connection(
    conn: sqlite3.Connection,
    results_dir: str,
    unchanged_runs: dict[int, _ExportedRun] | None = None,
) -> tuple[dict[str, int], dict[int, _ExportedRun] | None]:
    """Write the snapshots. Return the export counts and the exported files.

    `unchanged_runs` holds the runs that have no write since the export that
    produced their files. The export links those files without reading the
    run, unless another program replaced or edited a file.
    """
    # Keep checkpoint sorts in memory instead of spilling saved responses to disk.
    conn.execute("PRAGMA temp_store = MEMORY")
    unchanged_runs = unchanged_runs or {}
    runs = [
        _row_to_dict(row)
        for row in conn.execute(
            "SELECT * FROM runs ORDER BY model_name, started_at, id"
        ).fetchall()
    ]

    target_dir = Path(results_dir)
    existing_model_order = _existing_model_order(target_dir)
    temp_dir = target_dir.parent / f".{target_dir.name}.tmp-{uuid.uuid4().hex}"
    backup_dir = target_dir.parent / f".{target_dir.name}.bak-{uuid.uuid4().hex}"
    temp_dir.mkdir(parents=True)

    try:
        model_snapshots_by_name = {}
        model_snapshots_by_run_id = {}
        result_count = 0
        chunk_count = 0
        model_dirs = set()
        for run in runs:
            suite = run.get("benchmark_suite") or suite_from_metadata(
                run.get("metadata")
            )
            key = snapshot_key(run["model_name"], suite)
            model_dir = _model_snapshot_dir(run["model_name"])
            if suite != "v1":
                model_dir = Path(suite) / model_dir
            if model_dir in model_dirs:
                raise ValueError(f"Model snapshot path collision: {model_dir}")
            model_dirs.add(model_dir)

            run_file = model_dir / "run.json"
            exported = unchanged_runs.get(run["id"])
            if (
                exported is not None
                and exported.model_snapshot["run_file"] == run_file.as_posix()
                and _snapshot_files_unchanged(target_dir, exported)
            ):
                for path in exported.file_identities:
                    _link_or_copy(target_dir / path, temp_dir / path)
                model_snapshot = exported.model_snapshot
                model_snapshots_by_name[key] = model_snapshot
                model_snapshots_by_run_id[run["id"]] = model_snapshot
                result_count += model_snapshot["result_count"]
                chunk_count += len(model_snapshot["result_chunks"])
                continue

            run_snapshot = _snapshot_run(run)

            chunk_paths = []
            # Read one run at a time. All saved responses together need more
            # than 1 GB of memory.
            model_results = _latest_run_results(conn, run["id"])
            result_count += len(model_results)
            result_snapshots = []
            for part, start in enumerate(
                range(0, len(model_results), RESULT_CHUNK_SIZE), 1
            ):
                relative_path = model_dir / "chunks" / f"part-{part:04d}.json"
                chunk = model_results[start : start + RESULT_CHUNK_SIZE]
                result_snapshots.append([_snapshot_result(row) for row in chunk])
                chunk_paths.append(
                    {"path": relative_path.as_posix(), "rows": len(chunk)}
                )
                chunk_count += 1

            model_snapshot = {
                "model_name": run["model_name"],
                "run_file": run_file.as_posix(),
                "result_count": len(model_results),
                "result_chunks": chunk_paths,
            }
            if suite != "v1":
                model_snapshot["benchmark_suite"] = suite
            if not _copy_existing_model_snapshot(
                target_dir=target_dir,
                temp_dir=temp_dir,
                model_snapshot=model_snapshot,
                run_snapshot=run_snapshot,
                result_snapshots=result_snapshots,
            ):
                _write_json(temp_dir / run_file, run_snapshot)
                for chunk_snapshot, chunk_meta in zip(
                    result_snapshots, chunk_paths, strict=True
                ):
                    _write_json(temp_dir / chunk_meta["path"], chunk_snapshot)
            model_snapshots_by_name[key] = model_snapshot
            model_snapshots_by_run_id[run["id"]] = model_snapshot

        ordered_model_names = [
            model_name
            for model_name in existing_model_order
            if model_name in model_snapshots_by_name
        ]
        ordered_model_names.extend(
            sorted(
                model_name
                for model_name in model_snapshots_by_name
                if model_name not in existing_model_order
            )
        )
        model_snapshots = [
            model_snapshots_by_name[model_name] for model_name in ordered_model_names
        ]

        manifest = {
            "schema_version": SCHEMA_VERSION,
            "run_count": len(runs),
            "result_count": result_count,
            "models": model_snapshots,
        }
        _write_json(temp_dir / "manifest.json", manifest)

        if target_dir.exists():
            os.replace(target_dir, backup_dir)
        os.replace(temp_dir, target_dir)
    except Exception:
        if backup_dir.exists() and not target_dir.exists():
            os.replace(backup_dir, target_dir)
        raise
    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        if backup_dir.exists():
            shutil.rmtree(backup_dir)

    stats = {"runs": len(runs), "results": result_count, "chunks": chunk_count}
    try:
        exported_runs = {
            run_id: _ExportedRun(
                model_snapshot,
                {
                    path: _file_identity(target_dir / path)
                    for path in (
                        model_snapshot["run_file"],
                        *(chunk["path"] for chunk in model_snapshot["result_chunks"]),
                    )
                },
            )
            for run_id, model_snapshot in model_snapshots_by_run_id.items()
        }
    except OSError:
        # Another program changed the new directory. The export itself succeeded.
        exported_runs = None
    return stats, exported_runs


def hydrate_database(
    db_path: str,
    results_dir: str = DEFAULT_RESULTS_DIR,
    *,
    allow_missing: bool = False,
) -> dict[str, int]:
    """Replace runtime SQLite cache with contents loaded from JSON snapshots."""
    if db_path == ":memory:":
        raise ValueError("Cannot hydrate an in-memory SQLite database")

    snapshot_dir = Path(results_dir)
    manifest_file = snapshot_dir / "manifest.json"
    if not manifest_file.exists():
        if allow_missing:
            return {"runs": 0, "results": 0, "chunks": 0}
        raise FileNotFoundError(f"JSON snapshot manifest not found: {manifest_file}")

    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    temp_db = db_file.parent / f".{db_file.name}.tmp-{uuid.uuid4().hex}"

    try:
        from src.database import BenchmarkDatabase

        with BenchmarkDatabase(str(temp_db)) as db:
            stats = hydrate_results(db, results_dir)

        _remove_sqlite_sidecars(db_file)
        os.replace(temp_db, db_file)
    finally:
        _remove_sqlite_files(temp_db)

    return {
        "runs": stats["runs"],
        "results": stats["results"],
        "chunks": stats["chunks"],
    }


def hydrate_results(
    db,
    results_dir: str = DEFAULT_RESULTS_DIR,
    *,
    allow_missing: bool = False,
    changed_only: bool = False,
) -> dict[str, int]:
    """Replace adapter contents with committed JSON snapshots.

    With `changed_only`, the adapter remembers the snapshot files that it
    loaded. A later call reads only the models whose files changed. Before the
    caller writes to a run in the adapter, it must call `forget_hydrated_run`.
    """
    if changed_only:
        stats = _hydrate_changed_models(
            db, (results_dir,), allow_missing=allow_missing, sort_models=False
        )
        if stats is not None:
            return stats
    db._snapshot_load_state = None
    db._snapshot_export_state = None
    streamed = _hydrate_single_directory_streaming(
        db, results_dir, allow_missing=allow_missing
    )
    if streamed is not None:
        return streamed
    loaded = _load_snapshots(results_dir, allow_missing=allow_missing)
    if loaded is None:
        return {"runs": 0, "results": 0, "chunks": 0}

    runs, results, chunk_count = loaded
    _replace_hydrated_results(db, runs, results)
    return {"runs": len(runs), "results": len(results), "chunks": chunk_count}


def hydrate_results_sources(
    db,
    results_dirs: list[str] | tuple[str, ...],
    *,
    allow_missing: bool = False,
    changed_only: bool = False,
) -> dict[str, int]:
    """Merge snapshot sources, with later sources replacing matching models.

    `changed_only` works as it does in `hydrate_results`.
    """
    if changed_only:
        stats = _hydrate_changed_models(
            db, tuple(results_dirs), allow_missing=allow_missing, sort_models=True
        )
        if stats is not None:
            return stats
    db._snapshot_load_state = None
    selected: dict[str, tuple[dict, list[dict]]] = {}
    chunk_count = 0
    loaded_any = False

    for results_dir in results_dirs:
        loaded = _load_snapshots(results_dir, allow_missing=allow_missing)
        if loaded is None:
            continue
        loaded_any = True
        runs, results, source_chunks = loaded
        results_by_run: dict[Any, list[dict]] = defaultdict(list)
        for result in results:
            results_by_run[result["run_id"]].append(result)
        for run in runs:
            key = snapshot_key(
                run["model_name"], suite_from_metadata(run.get("metadata"))
            )
            selected[key] = (
                {**run, "id": key},
                [
                    {**result, "run_id": key}
                    for result in results_by_run.get(run["id"], [])
                ],
            )
        chunk_count += source_chunks

    if not loaded_any:
        return {"runs": 0, "results": 0, "chunks": 0}

    runs = []
    results = []
    for model_name in sorted(selected):
        run, model_results = selected[model_name]
        runs.append(run)
        results.extend(model_results)

    _replace_hydrated_results(db, runs, results)
    return {"runs": len(runs), "results": len(results), "chunks": chunk_count}


def forget_hydrated_run(db, model_name: str, suite: str) -> None:
    """Make the next `changed_only` load read this run from its snapshot again.

    Call this before a write to the run in the adapter. The load then replaces
    the run, or removes it if no snapshot source has it.
    """
    state = getattr(db, "_snapshot_load_state", None)
    key = snapshot_key(model_name, suite)
    if state is not None and key in state.models:
        state.models[key] = replace(state.models[key], signature=None)


_AGGREGATE_RUN_COLUMNS = frozenset(
    {
        "total_input_tokens",
        "total_cached_input_tokens",
        "total_output_tokens",
        "total_reasoning_tokens",
        "total_tokens",
        "token_details_available",
        "token_details_complete",
    }
)


def _insert_one_hydrated_model(
    db, cursor, run: dict, model_results: list[dict]
) -> tuple[int, bool]:
    """Insert one hydrated run and its results; return (db_run_id, recomputed)."""
    run_id_map = _insert_runs_with_generated_ids(cursor, [run])
    db_run_id = run_id_map[run.get("id")]
    if model_results:
        _insert_results_with_generated_ids(cursor, model_results, run_id_map)
    active_problems = {
        result["problem_name"]
        for result in model_results
        if result.get("invalidated_at") is None
    }
    recomputed = False
    if not _AGGREGATE_RUN_COLUMNS.issubset(run) or run.get("total_problems") != len(
        active_problems
    ):
        db._recompute_run_with_cursor(cursor, db_run_id)
        recomputed = True
    return db_run_id, recomputed


def _canonical_run_file(model_name: str, suite: str) -> str:
    model_dir = _model_snapshot_dir(model_name)
    if suite != "v1":
        model_dir = Path(suite) / model_dir
    return (model_dir / "run.json").as_posix()


def _hydrate_single_directory_streaming(
    db,
    results_dir: str,
    *,
    allow_missing: bool,
) -> dict[str, int] | None:
    """Stream model-layout snapshots into SQLite one model at a time.

    Returns None when the directory uses an older schema that requires the
    legacy full-load path.
    """
    snapshot_dir = Path(results_dir)
    resolved_dir = snapshot_dir.resolve()
    conn = db._get_connection()
    last_error: Exception | None = None

    for _attempt in range(SNAPSHOT_READ_RETRIES):
        identity_before = _directory_identity(snapshot_dir)
        manifest_file = snapshot_dir / "manifest.json"
        if not manifest_file.exists():
            if allow_missing:
                return {"runs": 0, "results": 0, "chunks": 0}
            raise FileNotFoundError(
                f"JSON snapshot manifest not found: {manifest_file}"
            )

        try:
            manifest = _read_json(manifest_file)
            schema_version = manifest.get("schema_version")
            if schema_version == LEGACY_SCHEMA_VERSION:
                return None
            if schema_version not in MODEL_LAYOUT_SCHEMA_VERSIONS:
                raise ValueError(
                    f"Unsupported snapshot schema version: {schema_version}"
                )
            if schema_version < IDLESS_MODEL_SCHEMA_VERSION:
                return None
            _validate_model_manifest(manifest)

            cursor = conn.cursor()
            cursor.execute("DELETE FROM results")
            cursor.execute("DELETE FROM runs")

            exported_runs: dict[int, _ExportedRun] = {}
            run_count = 0
            result_count = 0
            chunk_count = 0

            for entry in manifest["models"]:
                file_identities = None
                if schema_version == SCHEMA_VERSION:
                    paths = (
                        entry["run_file"],
                        *(chunk["path"] for chunk in entry["result_chunks"]),
                    )
                    file_identities = {
                        path: _file_identity(
                            _snapshot_path(
                                snapshot_dir, path, resolved_root=resolved_dir
                            )
                        )
                        for path in paths
                    }

                run, model_results, model_chunks = _load_model_snapshot(
                    snapshot_dir, entry, schema_version
                )
                db_run_id, recomputed = _insert_one_hydrated_model(
                    db, cursor, run, model_results
                )
                run_count += 1
                result_count += len(model_results)
                chunk_count += model_chunks

                suite = suite_from_metadata(run.get("metadata"))
                if (
                    file_identities is not None
                    and not recomputed
                    and entry["run_file"]
                    == _canonical_run_file(entry["model_name"], suite)
                ):
                    exported_runs[db_run_id] = _ExportedRun(entry, file_identities)

            if run_count != manifest["run_count"]:
                raise ValueError("Snapshot run count does not match manifest")
            if result_count != manifest["result_count"]:
                raise ValueError("Snapshot result count does not match manifest")
            if identity_before != _directory_identity(snapshot_dir):
                conn.rollback()
                continue

            if schema_version == SCHEMA_VERSION and exported_runs:
                try:
                    cursor.executemany(
                        "DELETE FROM changed_runs WHERE run_id = ?",
                        [(run_id,) for run_id in exported_runs],
                    )
                except sqlite3.OperationalError:
                    exported_runs = {}

            conn.commit()
            if exported_runs:
                db._snapshot_export_state = _ExportState(resolved_dir, exported_runs)
            return {
                "runs": run_count,
                "results": result_count,
                "chunks": chunk_count,
            }
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
            conn.rollback()
            last_error = error
            if identity_before == _directory_identity(snapshot_dir):
                raise
            continue
        except Exception:
            conn.rollback()
            raise

    if last_error is not None:
        raise last_error
    raise RuntimeError("Snapshot directory changed repeatedly while loading")


def _hydrate_changed_models(
    db,
    results_dirs: tuple[str, ...],
    *,
    allow_missing: bool,
    sort_models: bool,
) -> dict[str, int] | None:
    """Load the models whose snapshot files changed since the last load.

    Streams one changed model at a time into SQLite so peak memory does not
    hold every snapshot chunk in Python simultaneously.

    Return None if a source needs a full load.
    """
    directories = tuple(Path(results_dir).resolve() for results_dir in results_dirs)
    previous = getattr(db, "_snapshot_load_state", None)
    if previous is not None and previous.directories != directories:
        previous = None
    held = previous.models if previous is not None else {}

    conn = db._get_connection()
    last_error: Exception | None = None

    for _attempt in range(SNAPSHOT_READ_RETRIES):
        source_dirs = [Path(path) for path in results_dirs]
        identities_before = [_directory_identity(d) for d in source_dirs]
        selected: dict[str, _LoadedModel] = {}
        changed_entries: dict[str, tuple[Path, dict, int]] = {}
        chunk_count = 0
        loaded_any = False

        try:
            # A later source replaces a matching model, so scan the last source first.
            for source in reversed(range(len(results_dirs))):
                snapshot_dir = source_dirs[source]
                replaced = frozenset(selected)
                scanned = _scan_changed_models_once(
                    snapshot_dir,
                    resolved_root=directories[source],
                    allow_missing=allow_missing,
                    source=source,
                    held=held,
                    replaced=replaced,
                )
                if scanned is None:
                    continue
                loaded_any = True
                schema_version, entries = scanned
                for model, entry in entries:
                    chunk_count += model.chunk_count
                    key = snapshot_key(model.model_name, model.suite)
                    if key in replaced:
                        continue
                    selected[key] = model
                    if entry is not None:
                        changed_entries[key] = (snapshot_dir, entry, schema_version)

            if not loaded_any:
                return {"runs": 0, "results": 0, "chunks": 0}

            stale = None
            if previous is not None:
                stale = [
                    (model.model_name, model.suite)
                    for key, model in held.items()
                    if key not in selected
                ]
                stale += [
                    (selected[key].model_name, selected[key].suite)
                    for key in changed_entries
                ]
            order = (
                sorted(changed_entries)
                if sort_models
                else [key for key in selected if key in changed_entries]
            )

            # A failed write leaves no state, so the next load replaces every run.
            db._snapshot_load_state = None
            if stale is None or stale or order:
                cursor = conn.cursor()
                if stale is None:
                    cursor.execute("DELETE FROM results")
                    cursor.execute("DELETE FROM runs")
                for model_key in stale or ():
                    cursor.execute(
                        "DELETE FROM results WHERE run_id IN (SELECT id FROM runs "
                        "WHERE model_name = ? AND benchmark_suite = ?)",
                        model_key,
                    )
                    cursor.execute(
                        "DELETE FROM runs WHERE model_name = ? AND benchmark_suite = ?",
                        model_key,
                    )
                for key in order:
                    snapshot_dir, entry, schema_version = changed_entries[key]
                    run, model_results, _model_chunks = _load_model_snapshot(
                        snapshot_dir, entry, schema_version
                    )
                    if run["id"] != key:
                        # An old manifest does not name the suite of each model.
                        raise _FullLoadRequired
                    _insert_one_hydrated_model(db, cursor, run, model_results)

                if any(
                    before != _directory_identity(d)
                    for before, d in zip(identities_before, source_dirs, strict=True)
                ):
                    conn.rollback()
                    continue
                conn.commit()
            elif any(
                before != _directory_identity(d)
                for before, d in zip(identities_before, source_dirs, strict=True)
            ):
                continue

            db._snapshot_load_state = _LoadState(directories, selected)
            return {
                "runs": len(selected),
                "results": sum(model.result_count for model in selected.values()),
                "chunks": chunk_count,
            }
        except _FullLoadRequired:
            conn.rollback()
            return None
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
            conn.rollback()
            last_error = error
            if all(
                before == _directory_identity(d)
                for before, d in zip(identities_before, source_dirs, strict=True)
            ):
                raise
            continue
        except Exception:
            conn.rollback()
            raise

    if last_error is not None:
        raise last_error
    raise RuntimeError("Snapshot directory changed repeatedly while loading")


def _scan_changed_models_once(
    snapshot_dir: Path,
    *,
    resolved_root: Path,
    allow_missing: bool,
    source: int,
    held: dict[str, _LoadedModel],
    replaced: frozenset[str],
) -> tuple[int, list[tuple[_LoadedModel, dict | None]]] | None:
    manifest_file = snapshot_dir / "manifest.json"
    if not manifest_file.exists():
        if allow_missing:
            return None
        raise FileNotFoundError(f"JSON snapshot manifest not found: {manifest_file}")

    manifest = _read_json(manifest_file)
    schema_version = manifest.get("schema_version")
    if schema_version == LEGACY_SCHEMA_VERSION:
        raise _FullLoadRequired
    if schema_version not in MODEL_LAYOUT_SCHEMA_VERSIONS:
        raise ValueError(f"Unsupported snapshot schema version: {schema_version}")
    if schema_version < IDLESS_MODEL_SCHEMA_VERSION:
        raise _FullLoadRequired
    _validate_model_manifest(manifest)

    models: list[tuple[_LoadedModel, dict | None]] = []
    for entry in manifest["models"]:
        # Take the file identities before any read. If a file changes during
        # the read, the next load sees a different identity and reads it again.
        model = _LoadedModel(
            source=source,
            signature=_model_signature(snapshot_dir, entry, resolved_root=resolved_root),
            model_name=entry["model_name"],
            suite=entry.get("benchmark_suite", "v1"),
            result_count=entry["result_count"],
            chunk_count=len(entry["result_chunks"]),
        )
        key = snapshot_key(model.model_name, model.suite)
        changed_entry = entry if key not in replaced and held.get(key) != model else None
        models.append((model, changed_entry))

    if len(models) != manifest["run_count"]:
        raise ValueError("Snapshot run count does not match manifest")
    if sum(model.result_count for model, _ in models) != manifest["result_count"]:
        raise ValueError("Snapshot result count does not match manifest")
    return schema_version, models


def _model_signature(
    snapshot_dir: Path, entry: dict, *, resolved_root: Path | None = None
) -> tuple:
    root = resolved_root if resolved_root is not None else snapshot_dir.resolve()
    paths = [entry["run_file"], *(chunk["path"] for chunk in entry["result_chunks"])]
    return (
        json.dumps(entry, sort_keys=True),
        tuple(
            _file_identity(_snapshot_path(snapshot_dir, path, resolved_root=root))
            for path in paths
        ),
    )


def _replace_hydrated_results(
    db,
    runs: list[dict],
    results: list[dict],
    *,
    stale: list[tuple[str, str]] | None = None,
) -> None:
    """Insert loaded runs in place of the runs that the adapter holds.

    `stale` lists the model name and suite of each run to delete. Without it,
    the insert replaces every run.
    """
    conn = db._get_connection()
    cursor = conn.cursor()
    if stale is None:
        cursor.execute("DELETE FROM results")
        cursor.execute("DELETE FROM runs")
    for model in stale or ():
        cursor.execute(
            "DELETE FROM results WHERE run_id IN (SELECT id FROM runs "
            "WHERE model_name = ? AND benchmark_suite = ?)",
            model,
        )
        cursor.execute(
            "DELETE FROM runs WHERE model_name = ? AND benchmark_suite = ?", model
        )
    run_id_map = _insert_runs_with_generated_ids(cursor, runs)
    _insert_results_with_generated_ids(cursor, results, run_id_map)
    # Current snapshots own their cached totals. Recomputing them during import
    # would silently rewrite historical V1 scores and token totals on a V2 export.
    # Backfill older schemas and runs whose result count changed before export.
    aggregate_columns = {
        "total_input_tokens",
        "total_cached_input_tokens",
        "total_output_tokens",
        "total_reasoning_tokens",
        "total_tokens",
        "token_details_available",
        "token_details_complete",
    }
    active_problems = defaultdict(set)
    for result in results:
        if result.get("invalidated_at") is None:
            active_problems[result["run_id"]].add(result["problem_name"])
    for run in runs:
        if not aggregate_columns.issubset(run) or run.get("total_problems") != len(
            active_problems[run["id"]]
        ):
            db._recompute_run_with_cursor(cursor, run_id_map[run["id"]])
    conn.commit()


def load_results_database(
    results_dir: str = DEFAULT_RESULTS_DIR,
    *,
    database_class=None,
    allow_missing: bool = False,
):
    """Load committed JSON snapshots into an in-memory SQLite adapter."""
    if database_class is None:
        from src.database import BenchmarkDatabase

        database_class = BenchmarkDatabase

    db = database_class(":memory:")
    try:
        hydrate_results(db, results_dir, allow_missing=allow_missing)
    except Exception:
        db.close()
        raise
    return db


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def _snapshot_run(row: dict[str, Any]) -> dict[str, Any]:
    return {column: row.get(column) for column in RUN_SNAPSHOT_COLUMNS}


def _snapshot_result(row: dict[str, Any]) -> dict[str, Any]:
    return {
        column: row.get(column)
        for column in RESULT_SNAPSHOT_COLUMNS
        if column
        not in {
            "cached_input_tokens",
            "reasoning_tokens",
            "token_details_available",
        }
        or row.get(column)
    }


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def _existing_model_order(snapshot_dir: Path) -> list[str]:
    manifest_file = snapshot_dir / "manifest.json"
    if not manifest_file.exists():
        return []
    try:
        manifest = _read_json(manifest_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError):
        return []
    models = manifest.get("models")
    if not isinstance(models, list):
        return []
    return [
        snapshot_key(model["model_name"], model.get("benchmark_suite", "v1"))
        for model in models
        if isinstance(model, dict) and isinstance(model.get("model_name"), str)
    ]


def _copy_existing_model_snapshot(
    *,
    target_dir: Path,
    temp_dir: Path,
    model_snapshot: dict[str, Any],
    run_snapshot: dict[str, Any],
    result_snapshots: list[list[dict[str, Any]]],
) -> bool:
    run_file = target_dir / model_snapshot["run_file"]
    if not run_file.exists():
        return False

    try:
        existing_run = _read_json(run_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError):
        return False
    if not _json_semantically_equal(existing_run, run_snapshot):
        return False

    for chunk_meta, chunk_snapshot in zip(
        model_snapshot["result_chunks"], result_snapshots, strict=True
    ):
        existing_chunk_file = target_dir / chunk_meta["path"]
        if not existing_chunk_file.exists():
            return False
        try:
            existing_chunk = _read_json(existing_chunk_file)
        except (FileNotFoundError, ValueError, json.JSONDecodeError):
            return False
        if not _json_semantically_equal(existing_chunk, chunk_snapshot):
            return False

    _link_or_copy(run_file, temp_dir / model_snapshot["run_file"])
    for chunk_meta in model_snapshot["result_chunks"]:
        _link_or_copy(target_dir / chunk_meta["path"], temp_dir / chunk_meta["path"])
    return True


def _link_or_copy(source: Path, destination: Path) -> None:
    # A checkpoint keeps most snapshots unchanged. A hard link keeps the same
    # bytes without writing them again. Snapshot files are never edited in place.
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def _json_semantically_equal(left: Any, right: Any) -> bool:
    if isinstance(left, dict) and isinstance(right, dict):
        if left.keys() != right.keys():
            return False
        return all(
            _json_semantically_equal(left[key], right[key]) for key in left.keys()
        )
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            return False
        return all(
            _json_semantically_equal(left_item, right_item)
            for left_item, right_item in zip(left, right, strict=True)
        )
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return abs(float(left) - float(right)) <= 1e-12
    return left == right


def _read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def _load_snapshots(
    results_dir: str,
    *,
    allow_missing: bool,
) -> tuple[list[dict], list[dict], int] | None:
    snapshot_dir = Path(results_dir)
    return _read_stable_directory(
        snapshot_dir,
        lambda: _load_snapshots_once(snapshot_dir, allow_missing=allow_missing),
    )


def _read_stable_directory(snapshot_dir: Path, read):
    """Call `read` again if an export replaces the directory during the read."""
    last_error: Exception | None = None
    for _attempt in range(SNAPSHOT_READ_RETRIES):
        identity_before = _directory_identity(snapshot_dir)
        try:
            loaded = read()
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
            last_error = error
            if identity_before == _directory_identity(snapshot_dir):
                raise
            continue

        if identity_before == _directory_identity(snapshot_dir):
            return loaded

    if last_error is not None:
        raise last_error
    raise RuntimeError("Snapshot directory changed repeatedly while loading")


def _load_snapshots_once(
    snapshot_dir: Path,
    *,
    allow_missing: bool,
) -> tuple[list[dict], list[dict], int] | None:
    manifest_file = snapshot_dir / "manifest.json"
    if not manifest_file.exists():
        if allow_missing:
            return None
        raise FileNotFoundError(f"JSON snapshot manifest not found: {manifest_file}")

    manifest = _read_json(manifest_file)
    schema_version = manifest.get("schema_version")
    if schema_version == LEGACY_SCHEMA_VERSION:
        return _load_legacy_snapshots(snapshot_dir, manifest)
    if schema_version not in MODEL_LAYOUT_SCHEMA_VERSIONS:
        raise ValueError(f"Unsupported snapshot schema version: {schema_version}")
    return _load_model_snapshots(snapshot_dir, manifest)


def _directory_identity(path: Path) -> tuple[int, int] | None:
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return stat.st_dev, stat.st_ino


def _load_legacy_snapshots(
    snapshot_dir: Path,
    manifest: dict,
) -> tuple[list[dict], list[dict], int]:
    _validate_legacy_manifest(manifest)
    runs = _read_snapshot_json(snapshot_dir, manifest["runs_file"])
    results = []
    for chunk in manifest["result_chunks"]:
        rows = _read_snapshot_json(snapshot_dir, chunk["path"])
        if len(rows) != chunk["rows"]:
            raise ValueError(f"Snapshot chunk row count mismatch: {chunk['path']}")
        results.extend(rows)

    if len(runs) != manifest["run_count"]:
        raise ValueError("Snapshot run count does not match manifest")
    if len(results) != manifest["result_count"]:
        raise ValueError("Snapshot result count does not match manifest")

    return runs, results, len(manifest["result_chunks"])


def _load_model_snapshots(
    snapshot_dir: Path,
    manifest: dict,
) -> tuple[list[dict], list[dict], int]:
    _validate_model_manifest(manifest)
    schema_version = manifest["schema_version"]
    runs = []
    results = []
    chunk_count = 0
    for model in manifest["models"]:
        run, model_results, model_chunks = _load_model_snapshot(
            snapshot_dir, model, schema_version
        )
        runs.append(run)
        results.extend(model_results)
        chunk_count += model_chunks

    if len(runs) != manifest["run_count"]:
        raise ValueError("Snapshot run count does not match manifest")
    if len(results) != manifest["result_count"]:
        raise ValueError("Snapshot result count does not match manifest")

    return runs, results, chunk_count


def _load_model_snapshot(
    snapshot_dir: Path,
    model: dict,
    schema_version: int,
) -> tuple[dict, list[dict], int]:
    run = _read_snapshot_json(snapshot_dir, model["run_file"])
    if not isinstance(run, dict):
        raise ValueError(f"Model run snapshot must be an object: {model['run_file']}")
    if run.get("model_name") != model["model_name"]:
        raise ValueError(f"Model run snapshot name mismatch: {model['run_file']}")
    suite = suite_from_metadata(run.get("metadata"))
    if model.get("benchmark_suite", suite) != suite:
        raise ValueError(f"Model run snapshot suite mismatch: {model['run_file']}")
    snapshot_run_id = (
        snapshot_key(model["model_name"], suite)
        if schema_version >= IDLESS_MODEL_SCHEMA_VERSION
        else run.get("id")
    )
    run["id"] = snapshot_run_id

    model_results = []
    for chunk in model["result_chunks"]:
        rows = _read_snapshot_json(snapshot_dir, chunk["path"])
        if len(rows) != chunk["rows"]:
            raise ValueError(f"Snapshot chunk row count mismatch: {chunk['path']}")
        if schema_version >= IDLESS_MODEL_SCHEMA_VERSION:
            for result in rows:
                result["run_id"] = snapshot_run_id
        model_results.extend(rows)

    if len(model_results) != model["result_count"]:
        raise ValueError(f"Model result count mismatch: {model['model_name']}")
    if schema_version < IDLESS_MODEL_SCHEMA_VERSION and any(
        result.get("run_id") != run.get("id") for result in model_results
    ):
        raise ValueError(f"Model result run ID mismatch: {model['model_name']}")

    return run, model_results, len(model["result_chunks"])


def _snapshot_path(
    snapshot_dir: Path, relative_path: str, *, resolved_root: Path | None = None
) -> Path:
    root = resolved_root if resolved_root is not None else snapshot_dir.resolve()
    path = (snapshot_dir / relative_path).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Snapshot path escapes result directory: {relative_path}")
    return path


def _read_snapshot_json(snapshot_dir: Path, relative_path: str) -> Any:
    return _read_json(_snapshot_path(snapshot_dir, relative_path))


def _model_snapshot_dir(model_name: str) -> Path:
    components = []
    for component in model_name.split("/"):
        if not component:
            raise ValueError(
                f"Model name contains an empty path component: {model_name}"
            )
        encoded = quote(component, safe="-_.")
        if encoded in {".", ".."}:
            encoded = encoded.replace(".", "%2E")
        components.append(encoded)
    return Path("models", *components)


def _validate_common_manifest(manifest: Any) -> None:
    if not isinstance(manifest, dict):
        raise ValueError("Snapshot manifest must be an object")
    if not isinstance(manifest.get("run_count"), int):
        raise ValueError("Snapshot manifest is missing run_count")
    if not isinstance(manifest.get("result_count"), int):
        raise ValueError("Snapshot manifest is missing result_count")


def _validate_legacy_manifest(manifest: Any) -> None:
    _validate_common_manifest(manifest)
    if not isinstance(manifest.get("runs_file"), str):
        raise ValueError("Snapshot manifest is missing runs_file")
    if not isinstance(manifest.get("result_chunks"), list):
        raise ValueError("Snapshot manifest is missing result_chunks")
    for chunk in manifest["result_chunks"]:
        _validate_chunk(chunk)


def _validate_model_manifest(manifest: Any) -> None:
    _validate_common_manifest(manifest)
    if not isinstance(manifest.get("models"), list):
        raise ValueError("Snapshot manifest is missing models")
    for model in manifest["models"]:
        if (
            not isinstance(model, dict)
            or not isinstance(model.get("model_name"), str)
            or not isinstance(model.get("run_file"), str)
            or not isinstance(model.get("result_count"), int)
            or not isinstance(model.get("result_chunks"), list)
        ):
            raise ValueError("Snapshot manifest contains an invalid model")
        for chunk in model["result_chunks"]:
            _validate_chunk(chunk)


def _validate_chunk(chunk: Any) -> None:
    if (
        not isinstance(chunk, dict)
        or not isinstance(chunk.get("path"), str)
        or not isinstance(chunk.get("rows"), int)
    ):
        raise ValueError("Snapshot manifest contains an invalid result chunk")


def _insert_runs_with_generated_ids(cursor, rows: list[dict]) -> dict[Any, int]:
    columns = tuple(column for column in RUN_COLUMNS if column != "id")
    placeholders = ", ".join("?" for _ in columns)
    names = ", ".join(columns)
    run_id_map = {}
    for row in rows:
        cursor.execute(
            f"INSERT INTO runs ({names}) VALUES ({placeholders})",
            [_run_snapshot_value(row, column) for column in columns],
        )
        old_id = row.get("id")
        run_id_map[old_id] = cursor.lastrowid
    return run_id_map


_INSERT_RESULT_COLUMNS = tuple(
    column for column in RESULT_COLUMNS if column != "id"
)
_INSERT_RESULT_SQL = (
    f"INSERT INTO results ({', '.join(_INSERT_RESULT_COLUMNS)}) "
    f"VALUES ({', '.join('?' for _ in _INSERT_RESULT_COLUMNS)})"
)


def _insert_results_with_generated_ids(
    cursor, rows: list[dict], run_id_map: dict[Any, int]
) -> None:
    def _row_tuples():
        for row in rows:
            run_id = row.get("run_id")
            if run_id not in run_id_map:
                raise ValueError("Result references unknown snapshot run")
            prompt_tokens = row.get("prompt_tokens")
            completion_tokens = row.get("completion_tokens")
            yield (
                run_id_map[run_id],
                row.get("problem_name"),
                row.get("problem_type"),
                row.get("category"),
                row.get("prompt"),
                row.get("response"),
                row.get("expected"),
                row.get("passed"),
                row.get("score"),
                row.get("weight"),
                row.get("error_message"),
                row.get("execution_time"),
                prompt_tokens,
                completion_tokens,
                row.get("total_tokens"),
                row.get("input_tokens", prompt_tokens or 0) or 0,
                row.get("cached_input_tokens", 0) or 0,
                row.get("output_tokens", completion_tokens or 0) or 0,
                row.get("reasoning_tokens", 0) or 0,
                int(bool(row.get("token_details_available", False))),
                row.get("cost"),
                row.get("created_at"),
                row.get("metadata"),
                row.get("invalidated_at"),
                row.get("invalidation_reason"),
            )

    cursor.executemany(_INSERT_RESULT_SQL, _row_tuples())


def _run_snapshot_value(row: dict, column: str):
    if column == "benchmark_suite":
        return suite_from_metadata(row.get("metadata"))
    if column.startswith("total_") and column.endswith("_tokens"):
        return row.get(column, 0) or 0
    if column in {"token_details_available", "token_details_complete"}:
        return int(bool(row.get(column, False)))
    return row.get(column)


def _result_snapshot_value(row: dict, column: str):
    if column == "input_tokens":
        return row.get(column, row.get("prompt_tokens", 0)) or 0
    if column == "output_tokens":
        return row.get(column, row.get("completion_tokens", 0)) or 0
    if column == "token_details_available":
        return int(bool(row.get(column, False)))
    return row.get(column, 0) or 0


def _remove_sqlite_files(db_file: Path) -> None:
    if db_file.exists():
        db_file.unlink()
    _remove_sqlite_sidecars(db_file)


def _remove_sqlite_sidecars(db_file: Path) -> None:
    for suffix in ("-journal", "-shm", "-wal"):
        candidate = Path(f"{db_file}{suffix}")
        if candidate.exists():
            candidate.unlink()
