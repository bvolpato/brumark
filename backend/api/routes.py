"""Flask API routes for the benchmark web interface."""

from collections import OrderedDict
import gzip
import hashlib
import os
import threading
from pathlib import Path

from flask import Flask, Response, g, jsonify, request, send_from_directory
from flask_cors import CORS

from backend.database import BenchmarkDatabase
from src.benchmark_suite import ACTIVE_SUITES, SUITES, suite_fields, validate_suite
from src.problem_loader import ProblemLoader
from src.llm_client import (
    TENCENT_HY3_API_MODEL,
    is_openrouter_free_model,
    normalize_model_name,
)
from src.pricing import load_model_pricing_data
from src.results_store import (
    DEFAULT_RESULTS_DIR,
    export_results,
    forget_hydrated_run,
    hydrate_results,
    hydrate_results_sources,
)

_COMPRESSIBLE_MIMETYPES = frozenset(
    {
        "application/json",
        "application/javascript",
        "text/javascript",
        "text/css",
        "text/html",
        "image/svg+xml",
    }
)
_MIN_GZIP_BYTES = 1024
_RESPONSE_CACHE_MAX_ENTRIES = 128


class _ReadWriteLock:
    """Allow concurrent readers while keeping snapshot refreshes and writes exclusive."""

    def __init__(self):
        self._cond = threading.Condition(threading.Lock())
        self._readers = 0
        self._writer = False
        self._waiting_writers = 0

    def acquire_read(self):
        with self._cond:
            while self._writer or self._waiting_writers > 0:
                self._cond.wait()
            self._readers += 1

    def release_read(self):
        with self._cond:
            self._readers -= 1
            if self._readers == 0:
                self._cond.notify_all()

    def acquire_write(self):
        with self._cond:
            self._waiting_writers += 1
            try:
                while self._writer or self._readers > 0:
                    self._cond.wait()
                self._writer = True
            finally:
                self._waiting_writers -= 1

    def release_write(self):
        with self._cond:
            self._writer = False
            self._cond.notify_all()


def create_app(
    db_path: str = ":memory:",
    static_folder: str = None,
    results_dir: str = DEFAULT_RESULTS_DIR,
    hydrate_snapshot: bool = True,
    additional_results_dirs: list[str] | None = None,
):
    """Create and configure the Flask application.

    Args:
        db_path: SQLite cache path or :memory:
        static_folder: Path to static files (built frontend)
        results_dir: Path to JSON result snapshots
        hydrate_snapshot: Load JSON snapshots into the cache before serving
        additional_results_dirs: Extra snapshot sources; later sources win by model

    Returns:
        Configured Flask app
    """
    app = Flask(__name__, static_folder=static_folder, static_url_path="")
    CORS(app)

    db = BenchmarkDatabase(db_path)
    results_dirs = (results_dir, *(additional_results_dirs or []))
    snapshot_manifests = tuple(Path(path) / "manifest.json" for path in results_dirs)
    snapshot_rwlock = _ReadWriteLock()
    snapshot_state = None
    data_version = 1
    cache_lock = threading.Lock()
    response_cache: OrderedDict[tuple[int, str], tuple[bytes, bytes | None, str]] = (
        OrderedDict()
    )
    suites_cache: list[dict] | None = None
    suites_cache_lock = threading.Lock()

    def invalidate_response_cache():
        nonlocal data_version
        with cache_lock:
            data_version += 1
            response_cache.clear()

    def etag_for(version: int, cache_key: str) -> str:
        digest = hashlib.blake2b(cache_key.encode("utf-8"), digest_size=8).hexdigest()
        return f'"v{version}-{digest}"'

    def accepts_gzip() -> bool:
        return "gzip" in request.headers.get("Accept-Encoding", "").lower()

    def build_cached_json_response(
        raw_bytes: bytes,
        gzip_bytes: bytes | None,
        etag: str,
    ) -> Response:
        if request.headers.get("If-None-Match") == etag:
            resp = Response(status=304)
            resp.headers["ETag"] = etag
            resp.headers["Cache-Control"] = "no-cache"
            resp.headers["Vary"] = "Accept-Encoding"
            return resp
        if accepts_gzip() and len(raw_bytes) >= _MIN_GZIP_BYTES:
            body = gzip_bytes if gzip_bytes is not None else gzip.compress(raw_bytes, compresslevel=5)
            resp = Response(body, status=200, mimetype="application/json")
            resp.headers["Content-Encoding"] = "gzip"
            resp.headers["Content-Length"] = str(len(body))
        else:
            resp = Response(raw_bytes, status=200, mimetype="application/json")
            resp.headers["Content-Length"] = str(len(raw_bytes))
        resp.headers["ETag"] = etag
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Vary"] = "Accept-Encoding"
        return resp

    def cached_json_route(compute):
        version = data_version
        cache_key = request.full_path
        etag = etag_for(version, cache_key)
        if request.headers.get("If-None-Match") == etag:
            resp = Response(status=304)
            resp.headers["ETag"] = etag
            resp.headers["Cache-Control"] = "no-cache"
            resp.headers["Vary"] = "Accept-Encoding"
            return resp
        entry_key = (version, cache_key)
        with cache_lock:
            cached = response_cache.get(entry_key)
            if cached is not None:
                response_cache.move_to_end(entry_key)
        if cached is not None:
            raw_bytes, gzip_bytes, cached_etag = cached
            if accepts_gzip() and gzip_bytes is None and len(raw_bytes) >= _MIN_GZIP_BYTES:
                gzip_bytes = gzip.compress(raw_bytes, compresslevel=5)
                with cache_lock:
                    if entry_key in response_cache:
                        response_cache[entry_key] = (raw_bytes, gzip_bytes, cached_etag)
            return build_cached_json_response(raw_bytes, gzip_bytes, cached_etag)

        payload = compute()
        raw_bytes = app.json.dumps(payload).encode("utf-8")
        gzip_bytes = (
            gzip.compress(raw_bytes, compresslevel=5)
            if accepts_gzip() and len(raw_bytes) >= _MIN_GZIP_BYTES
            else None
        )
        with cache_lock:
            if version == data_version:
                response_cache[entry_key] = (raw_bytes, gzip_bytes, etag)
                if len(response_cache) > _RESPONSE_CACHE_MAX_ENTRIES:
                    response_cache.popitem(last=False)
        return build_cached_json_response(raw_bytes, gzip_bytes, etag)

    def current_snapshot_state():
        return tuple(
            manifest.stat().st_mtime_ns if manifest.exists() else None
            for manifest in snapshot_manifests
        )

    def hydrate_snapshot_sources():
        # A running benchmark changes one model on each checkpoint. Read only
        # the models whose snapshot files changed.
        if len(results_dirs) == 1:
            stats = hydrate_results(
                db, results_dir, allow_missing=True, changed_only=True
            )
        else:
            stats = hydrate_results_sources(
                db, results_dirs, allow_missing=True, changed_only=True
            )
        return stats

    def forget_snapshot_of(run):
        # Call this before a write to the run. The cache then differs from the
        # snapshot files of the run, so the next refresh reads the run again.
        # This also undoes a write that the export did not save.
        invalidate_response_cache()
        forget_hydrated_run(db, run["model_name"], run["benchmark_suite"])

    if hydrate_snapshot:
        hydrate_snapshot_sources()
        snapshot_state = current_snapshot_state()

    @app.before_request
    def refresh_changed_snapshot():
        nonlocal snapshot_state
        # These routes do not read results; keep snapshot changes pending until
        # a result-data request needs the potentially expensive cache refresh.
        if request.endpoint in {
            "health",
            "get_suites",
            "serve_index",
            "serve_static",
            "static",
        }:
            return
        is_write = request.method not in {"GET", "HEAD", "OPTIONS"}
        if is_write:
            snapshot_rwlock.acquire_write()
            g.snapshot_lock_mode = "write"
            if hydrate_snapshot:
                current_state = current_snapshot_state()
                if current_state != snapshot_state:
                    hydrate_snapshot_sources()
                    snapshot_state = current_state
                    invalidate_response_cache()
            return

        # Fast path for concurrent reads when snapshots are unchanged.
        if hydrate_snapshot and current_snapshot_state() != snapshot_state:
            snapshot_rwlock.acquire_write()
            try:
                current_state = current_snapshot_state()
                if current_state != snapshot_state:
                    hydrate_snapshot_sources()
                    snapshot_state = current_state
                    invalidate_response_cache()
            finally:
                snapshot_rwlock.release_write()

        snapshot_rwlock.acquire_read()
        g.snapshot_lock_mode = "read"

    @app.after_request
    def add_caching_and_compression(response: Response):
        if response.status_code != 200:
            return response
        if request.endpoint == "static":
            if request.path.startswith("/assets/"):
                response.headers["Cache-Control"] = (
                    "public, max-age=31536000, immutable"
                )
            if (
                "Content-Encoding" not in response.headers
                and accepts_gzip()
                and response.mimetype in _COMPRESSIBLE_MIMETYPES
            ):
                response.direct_passthrough = False
                data = response.get_data()
                if len(data) >= _MIN_GZIP_BYTES:
                    compressed = gzip.compress(data, compresslevel=5)
                    response.set_data(compressed)
                    response.headers["Content-Encoding"] = "gzip"
                    response.headers["Content-Length"] = str(len(compressed))
                    response.headers.add("Vary", "Accept-Encoding")
            return response
        if not response.direct_passthrough:
            if (
                request.path.startswith("/api/")
                and request.method == "GET"
                and "ETag" not in response.headers
            ):
                etag = etag_for(data_version, request.full_path)
                response.headers["ETag"] = etag
                response.headers["Cache-Control"] = "no-cache"
                response.headers["Vary"] = "Accept-Encoding"
            if (
                "Content-Encoding" not in response.headers
                and accepts_gzip()
                and response.mimetype in _COMPRESSIBLE_MIMETYPES
            ):
                data = response.get_data()
                if len(data) >= _MIN_GZIP_BYTES:
                    compressed = gzip.compress(data, compresslevel=5)
                    response.set_data(compressed)
                    response.headers["Content-Encoding"] = "gzip"
                    response.headers["Content-Length"] = str(len(compressed))
                    response.headers.add("Vary", "Accept-Encoding")
        return response

    @app.teardown_request
    def close_request_connection(error):
        # Werkzeug creates request threads. Close their SQLite caches explicitly
        # while retaining the anchor connection that owns the in-memory database.
        connection = getattr(db.local, "conn", None)
        try:
            if connection is not None and connection is not db.conn:
                connection.close()
                del db.local.conn
        finally:
            lock_mode = g.pop("snapshot_lock_mode", None)
            if lock_mode == "read":
                snapshot_rwlock.release_read()
            elif lock_mode == "write":
                snapshot_rwlock.release_write()

    # =========================================================================
    # API ROUTES
    # =========================================================================

    def requested_suite():
        return validate_suite(request.args.get("suite", "v1"))

    @app.before_request
    def validate_requested_suite():
        if request.path.startswith("/api/"):
            try:
                suite = requested_suite()
            except ValueError as error:
                return jsonify({"error": str(error)}), 400
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                if suite not in ACTIVE_SUITES:
                    return jsonify(
                        {"error": "Retired suite results are read-only"}
                    ), 409
                if suite == "decisions_v1" and request.method == "PATCH":
                    return jsonify(
                        {
                            "error": "Decision scores use fixed ground truth and cannot be manually overridden"
                        }
                    ), 409

    def scoped_run(run_key):
        run = db.get_run_by_key(run_key)
        return run if run and run["benchmark_suite"] == requested_suite() else None

    def scoped_result(result):
        return (
            result
            if result and result["benchmark_suite"] == requested_suite()
            else None
        )

    @app.route("/api/suites")
    def get_suites():
        nonlocal suites_cache
        if suites_cache is None:
            with suites_cache_lock:
                if suites_cache is None:
                    root = Path(__file__).resolve().parents[2] / "problems"
                    suites = []
                    for suite, info in SUITES.items():
                        if suite not in ACTIVE_SUITES:
                            continue
                        loader = ProblemLoader(str(root), suite=suite)
                        problems = (
                            loader.load_all_problems()
                            if loader.problems_dir.exists()
                            else []
                        )
                        suites.append({**info, "problem_count": len(problems)})
                    suites_cache = suites
        return jsonify(suites_cache)

    @app.route("/api/health")
    def health():
        """Health check endpoint."""
        return jsonify({"status": "ok"})

    # -------------------------------------------------------------------------
    # RANKING & MODELS
    # -------------------------------------------------------------------------

    @app.route("/api/ranking")
    def get_ranking():
        """Get model ranking."""
        suite = requested_suite()

        def compute():
            ranking = db.get_model_ranking(suite)
            pricing = load_model_pricing_data()
            for model in ranking:
                model["pricing_available"] = (
                    model["total_cost"] > 0
                    or model["model_name"] in pricing
                    or is_openrouter_free_model(model["model_name"])
                    or model["model_name"]
                    == normalize_model_name(TENCENT_HY3_API_MODEL)
                )
            return ranking

        return cached_json_route(compute)

    @app.route("/api/models")
    def get_models():
        """Get list of all models."""
        models = db.get_all_models(requested_suite())
        return jsonify(models)

    @app.route("/api/models/<path:model_name>/history")
    def get_model_history(model_name: str):
        """Get run history for a specific model."""
        history = db.get_model_history(model_name, requested_suite())
        return jsonify(history)

    # -------------------------------------------------------------------------
    # RUNS
    # -------------------------------------------------------------------------

    @app.route("/api/runs")
    def get_runs():
        """Get all runs."""
        suite = requested_suite()
        return cached_json_route(lambda: db.get_all_runs(suite))

    @app.route("/api/runs/<run_key>")
    def get_run(run_key: str):
        """Get a specific run."""
        run = scoped_run(run_key)
        if not run:
            return jsonify({"error": "Run not found"}), 404
        return jsonify(run)

    @app.route("/api/runs/<run_key>/results")
    def get_run_results(run_key: str):
        """Get all results for a run."""
        summary = request.args.get("summary") == "1"
        run = scoped_run(run_key)
        if not run:
            return jsonify({"error": "Run not found"}), 404
        run_id = run["id"]
        return cached_json_route(lambda: db.get_run_results(run_id, summary=summary))

    @app.route("/api/runs/<run_key>/stats")
    def get_run_stats(run_key: str):
        """Get statistics for a run."""
        run = scoped_run(run_key)
        if not run:
            return jsonify({"error": "Run not found"}), 404
        run_id = run["id"]
        run_suite = run["benchmark_suite"]
        return cached_json_route(
            lambda: [
                {**row, **suite_fields(run_suite)} for row in db.get_run_stats(run_id)
            ]
        )

    @app.route("/api/runs/<run_key>/categories")
    def get_run_categories(run_key: str):
        """Get category breakdown for a run."""
        run = scoped_run(run_key)
        if not run:
            return jsonify({"error": "Run not found"}), 404
        run_id = run["id"]
        run_suite = run["benchmark_suite"]
        return cached_json_route(
            lambda: [
                {**row, **suite_fields(run_suite)}
                for row in db.get_category_stats(run_id)
            ]
        )

    @app.route("/api/runs/<run_key>", methods=["DELETE"])
    def delete_run(run_key: str):
        """Delete a run."""
        run = scoped_run(run_key)
        if not run:
            return jsonify({"error": "Run not found"}), 404
        forget_snapshot_of(run)
        db.delete_run_by_key(run_key)
        export_results(db, results_dir)
        return jsonify({"status": "deleted"})

    # -------------------------------------------------------------------------
    # RESULTS
    # -------------------------------------------------------------------------

    @app.route("/api/results/<int:result_id>")
    def get_result(result_id: int):
        """Get a specific result."""
        result = scoped_result(db.get_result(result_id))
        if not result:
            return jsonify({"error": "Result not found"}), 404
        return jsonify(result)

    @app.route("/api/runs/<run_key>/results/<result_key>")
    def get_result_by_key(run_key: str, result_key: str):
        """Get a specific result by stable run and result slugs."""
        result = scoped_result(db.get_result_by_key(run_key, result_key))
        if not result:
            return jsonify({"error": "Result not found"}), 404
        return jsonify(result)

    @app.route("/api/results/<int:result_id>", methods=["PATCH"])
    def update_result(result_id: int):
        """Update a result's passed/score status and recalculate run stats.

        Request body:
            passed: boolean - new passed status
            score: float (optional) - new score (0-1), defaults to 1 if passed, 0 if not
        """
        result = scoped_result(db.get_result(result_id))
        if not result:
            return jsonify({"error": "Result not found"}), 404
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body required"}), 400

        if "passed" not in data:
            return jsonify({"error": "passed field is required"}), 400

        passed = bool(data["passed"])
        score = data.get("score", 1.0 if passed else 0.0)
        error_message = data.get("error_message")

        # Update the result and get the run_id
        forget_snapshot_of(result)
        run_id = db.update_result(result_id, passed, score, error_message)
        if run_id is None:
            return jsonify({"error": "Result not found"}), 404

        # Recalculate run statistics
        run_stats = db.recalculate_run_stats(run_id)
        export_results(db, results_dir)

        # Get the updated result
        updated_result = db.get_result(result_id)

        return jsonify({"result": updated_result, "run_stats": run_stats})

    @app.route("/api/runs/<run_key>/results/<result_key>", methods=["PATCH"])
    def update_result_by_key(run_key: str, result_key: str):
        """Update a result by stable run and result slugs."""
        result = scoped_result(db.get_result_by_key(run_key, result_key))
        if not result:
            return jsonify({"error": "Result not found"}), 404
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body required"}), 400

        if "passed" not in data:
            return jsonify({"error": "passed field is required"}), 400

        passed = bool(data["passed"])
        score = data.get("score", 1.0 if passed else 0.0)
        error_message = data.get("error_message")

        forget_snapshot_of(result)
        run_id = db.update_result_by_key(
            run_key, result_key, passed, score, error_message
        )
        if run_id is None:
            return jsonify({"error": "Result not found"}), 404

        run_stats = db.recalculate_run_stats(run_id)
        export_results(db, results_dir)
        updated_result = db.get_result_by_key(run_key, result_key)

        return jsonify({"result": updated_result, "run_stats": run_stats})

    # -------------------------------------------------------------------------
    # PROBLEMS
    # -------------------------------------------------------------------------

    @app.route("/api/problems")
    def get_problems():
        """Get list of all problems."""
        problems = db.get_all_problems(requested_suite())
        return jsonify(problems)

    @app.route("/api/problems/stats")
    def get_problem_stats():
        """Get aggregated statistics for all problems."""
        suite = requested_suite()
        include_models_solved = request.args.get("summary") != "1"
        return cached_json_route(
            lambda: db.get_problem_stats(
                suite, include_models_solved=include_models_solved
            )
        )

    @app.route("/api/problems/<path:problem_name>/history")
    def get_problem_history(problem_name: str):
        """Get history for a specific problem across all runs."""
        suite = requested_suite()
        return cached_json_route(lambda: db.get_problem_history(problem_name, suite))

    # -------------------------------------------------------------------------
    # COMPARISONS
    # -------------------------------------------------------------------------

    @app.route("/api/comparison/shared")
    def shared_comparison():
        parts = request.args.get("run_ids", "").split(",")
        if any(
            not part.isascii() or not part.isdecimal() or len(part) > 19
            for part in parts
        ):
            return jsonify({"error": "Provide comma-separated numeric run IDs"}), 400
        run_ids = [int(part) for part in parts]
        if any(not 0 < run_id <= 2**63 - 1 for run_id in run_ids) or len(
            run_ids
        ) != len(set(run_ids)):
            return jsonify({"error": "Provide distinct positive run IDs"}), 400
        suite = requested_suite()
        # Check cache/ETag first; compute returns None only if a run is missing.
        version = data_version
        cache_key = request.full_path
        etag = etag_for(version, cache_key)
        if request.headers.get("If-None-Match") == etag:
            resp = Response(status=304)
            resp.headers["ETag"] = etag
            resp.headers["Cache-Control"] = "no-cache"
            resp.headers["Vary"] = "Accept-Encoding"
            return resp
        entry_key = (version, cache_key)
        with cache_lock:
            cached = response_cache.get(entry_key)
            if cached is not None:
                response_cache.move_to_end(entry_key)
        if cached is not None:
            return build_cached_json_response(*cached)
        comparison = db.get_shared_comparison(run_ids, suite)
        if comparison is None:
            return jsonify({"error": "Run not found in the requested suite"}), 404
        raw_bytes = app.json.dumps(comparison).encode("utf-8")
        gzip_bytes = (
            gzip.compress(raw_bytes, compresslevel=5)
            if accepts_gzip() and len(raw_bytes) >= _MIN_GZIP_BYTES
            else None
        )
        with cache_lock:
            if version == data_version:
                response_cache[entry_key] = (raw_bytes, gzip_bytes, etag)
                if len(response_cache) > _RESPONSE_CACHE_MAX_ENTRIES:
                    response_cache.popitem(last=False)
        return build_cached_json_response(raw_bytes, gzip_bytes, etag)

    @app.route("/api/compare/<run_key_1>/<run_key_2>")
    def compare_runs(run_key_1: str, run_key_2: str):
        """Compare two runs."""
        run1 = db.get_run_by_key(run_key_1)
        run2 = db.get_run_by_key(run_key_2)
        if run1 and run2 and run1["benchmark_suite"] != run2["benchmark_suite"]:
            return jsonify({"error": "Cannot compare different benchmark suites"}), 400
        suite = requested_suite()
        if (
            not run1
            or not run2
            or any(run["benchmark_suite"] != suite for run in (run1, run2))
        ):
            return jsonify({"error": "Run not found"}), 404
        shared_completed = request.args.get("shared_completed") == "1"
        return cached_json_route(
            lambda: db.compare_runs(
                run1["id"],
                run2["id"],
                shared_completed=shared_completed,
            )
        )

    # =========================================================================
    # FRONTEND SERVING
    # =========================================================================

    def _serve_static_asset(relative_path: str):
        resp = send_from_directory(static_folder, relative_path)
        if relative_path.startswith("assets/"):
            resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            resp.headers["Cache-Control"] = "no-cache"
        if accepts_gzip() and resp.mimetype in _COMPRESSIBLE_MIMETYPES:
            resp.direct_passthrough = False
            data = resp.get_data()
            if len(data) >= _MIN_GZIP_BYTES:
                compressed = gzip.compress(data, compresslevel=5)
                resp.set_data(compressed)
                resp.headers["Content-Encoding"] = "gzip"
                resp.headers["Content-Length"] = str(len(compressed))
                resp.headers.add("Vary", "Accept-Encoding")
        return resp

    @app.route("/")
    def serve_index():
        """Serve the frontend index.html."""
        if static_folder and os.path.exists(os.path.join(static_folder, "index.html")):
            return _serve_static_asset("index.html")
        return jsonify({"message": "BruMark API", "docs": "/api/health"})

    @app.route("/<path:path>")
    def serve_static(path):
        """Serve static files or SPA fallback."""
        if not static_folder:
            return jsonify({"error": "Not found"}), 404

        # If it's an API route that wasn't matched, return 404
        if path.startswith("api/"):
            return jsonify({"error": "Not found"}), 404

        # Try to serve static file
        full_path = os.path.join(static_folder, path)
        if os.path.exists(full_path) and os.path.isfile(full_path):
            return _serve_static_asset(path)

        # For SPA routing, return index.html for all other paths
        index_path = os.path.join(static_folder, "index.html")
        if os.path.exists(index_path):
            return _serve_static_asset("index.html")

        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(404)
    def not_found_handler(e):
        """Handle 404 errors - serve index.html for SPA routes."""
        if static_folder:
            index_path = os.path.join(static_folder, "index.html")
            if os.path.exists(index_path):
                return send_from_directory(static_folder, "index.html")
        return jsonify({"error": "Not found"}), 404

    return app


def run_server(
    db_path: str = ":memory:",
    results_dir: str = DEFAULT_RESULTS_DIR,
    hydrate_snapshot: bool = True,
    additional_results_dirs: list[str] | None = None,
    host: str = "127.0.0.1",
    port: int = 5000,
    debug: bool = False,
    open_browser: bool = True,
):
    """Run the web server.

    Args:
        db_path: SQLite cache path or :memory:
        results_dir: Path to JSON result snapshots
        hydrate_snapshot: Load JSON snapshots into the cache before serving
        additional_results_dirs: Extra snapshot sources; later sources win by model
        host: Host to bind to
        port: Port to bind to
        debug: Enable debug mode
        open_browser: Open browser automatically
    """
    import webbrowser

    # Determine static folder path
    project_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    static_folder = os.path.join(project_root, "frontend", "dist")

    if not os.path.exists(static_folder):
        print("Warning: Frontend not built. Run 'pnpm run build' in frontend/ first.")
        print(f"API will be available at http://{host}:{port}/api/")
        static_folder = None

    app = create_app(
        db_path=db_path,
        static_folder=static_folder,
        results_dir=results_dir,
        hydrate_snapshot=hydrate_snapshot,
        additional_results_dirs=additional_results_dirs,
    )

    url = f"http://{host}:{port}"
    print("\n🚀 BruMark Web Interface")
    print(f"   URL: {url}")
    print(f"   API: {url}/api/")
    print("\n   Press Ctrl+C to stop\n")

    if open_browser:
        webbrowser.open(url)

    app.run(host=host, port=port, debug=debug)
