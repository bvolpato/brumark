"""Snapshot refresh is required only for routes that read result data."""

import json
import os
import sqlite3
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.api import routes
from src.database import BenchmarkDatabase
from src.results_store import export_results


@pytest.mark.parametrize(
    "static_enabled,path,expected_status",
    [
        (True, "/api/health", 200),
        (True, "/api/suites", 200),
        (True, "/", 200),
        (True, "/app.js", 200),
        (True, "/runs/v2/example", 200),
        (False, "/frontend/route", 404),
    ],
)
def test_routes_without_result_data_skip_changed_snapshot_refresh(
    tmp_path, monkeypatch, static_enabled, path, expected_status
):
    results_dir = tmp_path / "results"
    results_dir.mkdir()
    manifest = results_dir / "manifest.json"
    manifest.write_text("{}")
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text("<html>BruMark</html>")
    (static_dir / "app.js").write_text("console.log('BruMark');")
    hydration_calls = []

    def hydrate(*args, **kwargs):
        hydration_calls.append(True)
        return {"runs": 0, "results": 0, "chunks": 0}

    monkeypatch.setattr(routes, "hydrate_results", hydrate)
    monkeypatch.setattr(routes.ProblemLoader, "load_all_problems", lambda self: [])
    app = routes.create_app(
        results_dir=str(results_dir),
        static_folder=str(static_dir) if static_enabled else None,
    )
    client = app.test_client()
    assert len(hydration_calls) == 1
    stat = manifest.stat()
    os.utime(manifest, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1))

    assert client.get(path).status_code == expected_status
    assert len(hydration_calls) == 1

    # The exempt request must leave the change pending for a result-data route.
    assert client.get("/api/ranking").status_code == 200
    assert len(hydration_calls) == 2
    assert client.get("/api/ranking").status_code == 200
    assert len(hydration_calls) == 2


def test_request_connections_close_without_losing_in_memory_results(
    tmp_path, monkeypatch
):
    results_dir = tmp_path / "results"
    with BenchmarkDatabase() as source:
        source.create_run("test/first")
        export_results(source, str(results_dir))

    database = routes.BenchmarkDatabase()
    monkeypatch.setattr(routes, "BenchmarkDatabase", lambda path: database)
    connections = []
    get_connection = database._get_connection

    def track_connection():
        connection = get_connection()
        if not connections or connection is not connections[-1]:
            connections.append(connection)
        return connection

    monkeypatch.setattr(database, "_get_connection", track_connection)
    app = routes.create_app(results_dir=str(results_dir))
    client = app.test_client()
    try:
        for _ in range(3):
            assert client.get("/api/models").get_json() == ["test/first"]
            with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
                connections[-1].execute("SELECT 1")
            assert database.conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 1
        assert len(connections) == 3

        with BenchmarkDatabase() as source:
            source.create_run("test/second")
            export_results(source, str(results_dir))
        assert client.get("/api/models").get_json() == ["test/second"]
        assert (
            database.conn.execute("SELECT model_name FROM runs").fetchone()[0]
            == "test/second"
        )
    finally:
        database.close()


def test_concurrent_requests_share_one_complete_snapshot_refresh(tmp_path, monkeypatch):
    results_dir = tmp_path / "results"
    with BenchmarkDatabase() as source:
        source.create_run("test/old")
        export_results(source, str(results_dir))
    app = routes.create_app(results_dir=str(results_dir))
    with BenchmarkDatabase() as source:
        source.create_run("test/new")
        export_results(source, str(results_dir))

    entered = threading.Event()
    release = threading.Event()
    second_started = threading.Event()
    hydration_calls = []
    hydrate = routes.hydrate_results

    def pause_hydration(*args, **kwargs):
        hydration_calls.append(True)
        entered.set()
        assert release.wait(5)
        return hydrate(*args, **kwargs)

    monkeypatch.setattr(routes, "hydrate_results", pause_hydration)

    def get_models(second=False):
        if second:
            second_started.set()
        with app.test_client() as client:
            response = client.get("/api/models")
            assert response.status_code == 200
            return response.get_json()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(get_models)
        assert entered.wait(5)
        second = pool.submit(get_models, True)
        try:
            assert second_started.wait(5)
            assert not second.done()
        finally:
            release.set()
        assert first.result(timeout=5) == ["test/new"]
        assert second.result(timeout=5) == ["test/new"]
    assert len(hydration_calls) == 1


def test_failed_refresh_releases_request_lock_and_keeps_change_pending(
    tmp_path, monkeypatch
):
    results_dir = tmp_path / "results"
    with BenchmarkDatabase() as source:
        source.create_run("test/old")
        export_results(source, str(results_dir))
    app = routes.create_app(results_dir=str(results_dir))
    app.testing = True
    with BenchmarkDatabase() as source:
        source.create_run("test/new")
        export_results(source, str(results_dir))
    hydrate = routes.hydrate_results

    def fail_hydration(*args, **kwargs):
        raise ValueError("Snapshot chunk row count mismatch")

    monkeypatch.setattr(routes, "hydrate_results", fail_hydration)
    with pytest.raises(ValueError, match="Snapshot chunk row count mismatch"):
        app.test_client().get("/api/models")
    monkeypatch.setattr(routes, "hydrate_results", hydrate)
    with ThreadPoolExecutor(max_workers=1) as pool:
        response = pool.submit(lambda: app.test_client().get("/api/models")).result(
            timeout=5
        )
    assert response.status_code == 200
    assert response.get_json() == ["test/new"]


def test_refresh_undoes_dashboard_change_that_export_did_not_save(
    tmp_path, monkeypatch
):
    results_dir = tmp_path / "results"
    with BenchmarkDatabase() as source:
        run_id = source.create_run("test/model")
        source.save_result(
            run_id, "Problem", "qa", "tests", "prompt", "wrong", "right", False
        )
        source.recompute_run(run_id)
        export_results(source, str(results_dir))
    client = routes.create_app(results_dir=str(results_dir)).test_client()
    run_slug = client.get("/api/runs").get_json()[0]["slug"]
    result_slug = client.get(f"/api/runs/{run_slug}/results").get_json()[0]["slug"]
    result_url = f"/api/runs/{run_slug}/results/{result_slug}"

    def fail_export(*args, **kwargs):
        raise OSError("No space left on device")

    monkeypatch.setattr(routes, "export_results", fail_export)
    assert client.patch(result_url, json={"passed": True}).status_code == 500
    assert client.get(result_url).get_json()["passed"]

    # Another process exports again. The snapshot files of this run stay the same.
    manifest = results_dir / "manifest.json"
    stat = manifest.stat()
    os.utime(manifest, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1))
    assert not client.get(result_url).get_json()["passed"]


@pytest.mark.skipif(sys.platform != "linux", reason="RSS measurement uses Linux units")
def test_ranking_does_not_copy_response_bodies_into_aggregate_sorter():
    script = """
import resource
from backend.database import BenchmarkDatabase
with BenchmarkDatabase() as database:
    run_id = database.create_run('test/large-response')
    connection = database._get_connection()
    connection.execute('PRAGMA temp_store = MEMORY')
    connection.executemany(
        'INSERT INTO results (run_id, problem_name, problem_type, category, prompt, response, passed, score, execution_time, completion_tokens, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        ((run_id, str(i), 'qa', 'tests', 'prompt', 'x' * 131072, 1, 1, 2, 20, '2026-10-12') for i in range(500)),
    )
    connection.commit()
    loaded_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    ranking = database.get_model_ranking()
    assert ranking[0]['error_rate'] == 0
    assert ranking[0]['tokens_per_second'] == 10
    extra_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - loaded_rss
    assert extra_rss < 8 * 1024, f'Ranking copied response data: {extra_rss} KiB'
"""
    result = subprocess.run(
        ["uv", "run", "--frozen", "python", "-c", script],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_etag_304_cache_invalidation_and_summary_endpoints(tmp_path):
    results_dir = tmp_path / "results"
    with BenchmarkDatabase() as source:
        run_id = source.create_run("test/model")
        source.save_result(
            run_id,
            "Problem One",
            "qa",
            "tests",
            "long prompt body",
            "wrong answer",
            "expected answer",
            False,
            error_message="Incomplete response: max_output_tokens",
            metadata=json.dumps(
                {
                    "incomplete_reason": "max_output_tokens",
                    "raw_prompt": "x" * 2048,
                }
            ),
        )
        source.recompute_run(run_id)
        export_results(source, str(results_dir))

    client = routes.create_app(results_dir=str(results_dir)).test_client()

    first = client.get("/api/ranking?suite=v1")
    assert first.status_code == 200
    etag = first.headers["ETag"]
    assert first.headers["Cache-Control"] == "no-cache"

    not_modified = client.get("/api/ranking?suite=v1", headers={"If-None-Match": etag})
    assert not_modified.status_code == 304
    assert not_modified.data == b""

    runs = client.get("/api/runs?suite=v1").get_json()
    run_slug = runs[0]["slug"]
    summary_results = client.get(f"/api/runs/{run_slug}/results?suite=v1&summary=1").get_json()
    assert len(summary_results) == 1
    assert summary_results[0]["prompt"] == ""
    assert summary_results[0]["response"] == "nonempty"
    meta = json.loads(summary_results[0]["metadata"])
    assert meta["incomplete_reason"] == "max_output_tokens"
    assert "raw_prompt" not in meta

    problem_stats = client.get("/api/problems/stats?suite=v1&summary=1").get_json()
    assert len(problem_stats) == 1
    assert problem_stats[0]["models_solved"] is None

    # Mutating a result invalidates the ETag and cached ranking.
    result_slug = summary_results[0]["slug"]
    patched = client.patch(
        f"/api/runs/{run_slug}/results/{result_slug}?suite=v1",
        json={"passed": True},
    )
    assert patched.status_code == 200
    after_patch = client.get("/api/ranking?suite=v1", headers={"If-None-Match": etag})
    assert after_patch.status_code == 200
    assert after_patch.headers["ETag"] != etag
    assert after_patch.get_json()[0]["passed_count"] == 1
