import json
import sqlite3
import subprocess
import sys
import threading

import pytest

from backend.api.routes import create_app
from src.benchmark_version import CURRENT_BENCHMARK_VERSION
from src.database import BenchmarkDatabase
from src import results_store
from src.results_store import (
    acquire_results_lock,
    export_database,
    export_results,
    forget_hydrated_run,
    hydrate_database,
    hydrate_results,
    hydrate_results_sources,
    load_results_database,
)


def test_results_lock_rejects_concurrent_snapshot_mutation(tmp_path):
    results_dir = tmp_path / "snapshots"
    first_lock = acquire_results_lock(str(results_dir))
    try:
        with pytest.raises(RuntimeError, match="already running"):
            acquire_results_lock(str(results_dir))
    finally:
        first_lock.close()

    second_lock = acquire_results_lock(str(results_dir))
    second_lock.close()


def test_default_data_results_and_dropin_problem_paths(monkeypatch, tmp_path):
    monkeypatch.delenv("BRUMARK_RESULTS_DIR", raising=False)
    monkeypatch.delenv("BRUMARK_PROBLEMS_DIR", raising=False)
    monkeypatch.setenv("BRUMARK_DATA_DIR", str(tmp_path / "home_brumark"))

    assert results_store.default_results_dir() == str(
        (tmp_path / "home_brumark" / "results").resolve()
    )
    dropin = (tmp_path / "home_brumark" / "problems").resolve()
    assert results_store.default_extra_problems_dirs() == [dropin]

    extra_env = (tmp_path / "custom_prompts").resolve()
    extra_env.mkdir(parents=True)
    monkeypatch.setenv("BRUMARK_PROBLEMS_DIR", str(extra_env))
    assert results_store.default_extra_problems_dirs() == [dropin, extra_env]

    custom_results = (tmp_path / "other_results").resolve()
    monkeypatch.setenv("BRUMARK_RESULTS_DIR", str(custom_results))
    assert results_store.default_results_dir() == str(custom_results)


@pytest.mark.skipif(sys.platform == "win32", reason="Requires POSIX file-size limits")
def test_large_exports_survive_temporary_file_size_limits(tmp_path):
    script = """
import json
import resource
import signal
import sys
from pathlib import Path
from src.database import BenchmarkDatabase
from src.results_store import export_results

with BenchmarkDatabase() as db:
    run_id = db.create_run('test/large')
    conn = db._get_connection()
    conn.execute('PRAGMA cache_size = -16')
    conn.execute('PRAGMA temp_store = FILE')
    conn.executemany(
        'INSERT INTO results (run_id, problem_name, problem_type, category, prompt, response, expected, passed, score, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        ((run_id, f'Problem {i:05d}', 'qa', 'tests', '', 'x' * 1536, '', 0, 0.0, '2026-09-14 00:00:00') for i in reversed(range(6000))),
    )
    conn.commit()
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    _, hard_limit = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, hard_limit))
    target = Path(sys.argv[1])
    exported = export_results(db, str(target))
    assert exported['results'] == 6000
    manifest = json.loads((target / 'manifest.json').read_text())
    rows = [
        row
        for chunk in manifest['models'][0]['result_chunks']
        for row in json.loads((target / chunk['path']).read_text())
    ]
    assert [row['problem_name'] for row in rows] == [f'Problem {i:05d}' for i in range(6000)]
    assert all(row['response'] == 'x' * 1536 for row in rows)
"""
    result = subprocess.run(
        ["uv", "run", "python", "-c", script, str(tmp_path / "snapshots")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _seed_database(db_path, model_name="test/model"):
    with BenchmarkDatabase(str(db_path)) as db:
        run_id = db.create_run(model_name, '{"reasoning_effort":"xhigh"}')
        db.save_result(
            run_id,
            "Problem One",
            "qa",
            "tests",
            "prompt one",
            "wrong",
            "right",
            False,
            score=0.25,
            prompt_tokens=100,
            completion_tokens=200,
            total_tokens=300,
            input_tokens=100,
            cached_input_tokens=10,
            output_tokens=200,
            reasoning_tokens=150,
            token_details_available=True,
            metadata='{"attempt": 1}',
        )
        db.invalidate_results(run_id, "Problem One", "retry")
        db.save_result(
            run_id,
            "Problem One",
            "qa",
            "tests",
            "prompt one",
            "right",
            "right",
            True,
            score=1.0,
            prompt_tokens=7,
            completion_tokens=11,
            total_tokens=18,
            input_tokens=7,
            cached_input_tokens=3,
            output_tokens=11,
            reasoning_tokens=5,
            token_details_available=True,
            metadata='{"attempt": 2}',
        )
        db.recompute_run(run_id)
        return run_id


@pytest.mark.parametrize(
    "model_name,available",
    [
        ("xai/grok-4.7:high", True),
        ("openai/gpt-6.1-sol:high", True),
        ("test/unpriced", False),
        ("tencent/hy3:free", True),
        ("tencent/hy3:high", True),
    ],
)
def test_ranking_distinguishes_zero_cost_from_missing_pricing(
    tmp_path, model_name, available
):
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(db_path, model_name=model_name)
    export_database(str(db_path), str(results_dir))
    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()
    )
    assert ranking[0]["total_cost"] == 0
    assert ranking[0]["pricing_available"] is available


def test_json_snapshots_keep_latest_active_result_per_question(tmp_path):
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    run_id = _seed_database(db_path)

    exported = export_database(str(db_path), str(results_dir))
    assert exported == {"runs": 1, "results": 1, "chunks": 1}

    manifest = json.loads((results_dir / "manifest.json").read_text())
    assert manifest["schema_version"] == results_store.SCHEMA_VERSION
    assert manifest["result_count"] == 1
    assert manifest["models"] == [
        {
            "model_name": "test/model",
            "run_file": "models/test/model/run.json",
            "result_count": 1,
            "result_chunks": [
                {"path": "models/test/model/chunks/part-0001.json", "rows": 1}
            ],
        }
    ]
    assert not (results_dir / "chunks").exists()
    run_snapshot = json.loads((results_dir / "models/test/model/run.json").read_text())
    result_snapshot = json.loads(
        (results_dir / "models/test/model/chunks/part-0001.json").read_text()
    )[0]
    assert "id" not in run_snapshot
    assert "id" not in result_snapshot
    assert "run_id" not in result_snapshot
    assert run_snapshot["total_tokens"] == 18
    assert run_snapshot["total_input_tokens"] == 7
    assert run_snapshot["total_cached_input_tokens"] == 3
    assert run_snapshot["total_output_tokens"] == 11
    assert run_snapshot["total_reasoning_tokens"] == 5
    assert run_snapshot["token_details_available"] == 1
    assert run_snapshot["token_details_complete"] == 1
    assert "input_tokens" not in result_snapshot
    assert result_snapshot["cached_input_tokens"] == 3
    assert "output_tokens" not in result_snapshot
    assert result_snapshot["reasoning_tokens"] == 5
    assert result_snapshot["token_details_available"] == 1

    db_path.unlink()
    hydrated = hydrate_database(str(db_path), str(results_dir))
    assert hydrated == exported

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        run = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        rows = conn.execute("SELECT * FROM results ORDER BY id").fetchall()
    finally:
        conn.close()

    assert run["total_problems"] == 1
    assert run["total_passed"] == 1
    assert run["total_tokens"] == 18
    assert run["total_input_tokens"] == 7
    assert run["total_cached_input_tokens"] == 3
    assert run["total_output_tokens"] == 11
    assert run["total_reasoning_tokens"] == 5
    assert run["token_details_available"] == 1
    assert run["token_details_complete"] == 1
    assert len(rows) == 1
    assert rows[0]["response"] == "right"
    assert rows[0]["invalidated_at"] is None


def test_api_exposes_latest_surviving_token_totals(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db, "openai/gpt-5.6-sol:xhigh")
    export_database(str(source_db), str(results_dir))

    client = create_app(results_dir=str(results_dir)).test_client()
    run = client.get("/api/runs").get_json()[0]
    result = client.get(f"/api/runs/{run['slug']}/results").get_json()[0]
    ranking = client.get("/api/ranking").get_json()[0]

    assert run["total_tokens"] == 18
    assert run["total_input_tokens"] == 7
    assert run["total_cached_input_tokens"] == 3
    assert run["total_output_tokens"] == 11
    assert run["total_reasoning_tokens"] == 5
    assert result["total_tokens"] == 18
    assert result["input_tokens"] == 7
    assert result["cached_input_tokens"] == 3
    assert result["output_tokens"] == 11
    assert result["reasoning_tokens"] == 5
    assert result["token_details_available"] is True
    assert run["token_details_available"] is True
    assert run["token_details_complete"] is True
    assert ranking["token_details_available"] is True
    assert ranking["token_details_complete"] is True
    assert ranking["total_tokens"] == 18
    assert ranking["reasoning_effort"] == "xhigh"


def test_api_exposes_max_reasoning_effort(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db, "openai/gpt-5.6-sol:max")
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model("openai/gpt-5.6-sol:max")
        db.update_run_metadata(run["id"], '{"reasoning_effort":"max"}')
    export_database(str(source_db), str(results_dir))

    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()[0]
    )

    assert ranking["reasoning_effort"] == "max"


def test_api_marks_current_corpus_subset_as_partial(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db, "openai/gpt-5.6-terra:xhigh")
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model("openai/gpt-5.6-terra:xhigh")
        db.update_run_metadata(
            run["id"],
            json.dumps(
                {
                    "benchmark_version": CURRENT_BENCHMARK_VERSION,
                    "reasoning_effort": "xhigh",
                }
            ),
        )
    export_database(str(source_db), str(results_dir))

    client = create_app(results_dir=str(results_dir)).test_client()
    run = client.get("/api/runs").get_json()[0]
    ranking = client.get("/api/ranking").get_json()[0]

    assert run["total_problems"] == 1
    assert run["expected_problem_count"] > run["total_problems"]
    assert run["is_complete"] is False
    assert ranking["expected_problem_count"] == run["expected_problem_count"]
    assert ranking["is_complete"] is False


@pytest.mark.parametrize(
    "response,error_message,completion_tokens,reasoning_tokens,retryable,incomplete,"
    "output_limited,complete,error_rate",
    [
        (
            None,
            "Unexpected error: AI Gateway read timed out",
            0,
            0,
            True,
            True,
            False,
            False,
            100.0,
        ),
        (
            "",
            "Incomplete response: empty_response",
            32768,
            32765,
            True,
            True,
            False,
            False,
            100.0,
        ),
        (
            "",
            "Incomplete response: max_output_tokens",
            65536,
            65533,
            False,
            True,
            True,
            True,
            0.0,
        ),
        (
            "partial",
            "Incomplete response: max_output_tokens\nPassed 1/2 test cases.",
            100,
            80,
            True,
            True,
            True,
            True,
            0.0,
        ),
        (
            None,
            "Incomplete response: max_output_tokens",
            100,
            100,
            True,
            True,
            True,
            True,
            0.0,
        ),
        (
            "partial",
            "Incomplete response: length\nPassed 1/2 test cases.",
            100,
            80,
            True,
            True,
            True,
            True,
            0.0,
        ),
        (
            None,
            "Incomplete response: max_tokens: reached cap",
            100,
            100,
            True,
            True,
            True,
            True,
            0.0,
        ),
        (
            None,
            "Incomplete response: max_output_tokens_error",
            100,
            100,
            True,
            True,
            False,
            False,
            100.0,
        ),
        (
            "HTTP 429",
            "Passed 0/1 test cases. Test 1: expected 'yes', got 'HTTP 429'",
            5,
            0,
            False,
            False,
            False,
            True,
            0.0,
        ),
    ],
)
def test_api_distinguishes_retryable_results_from_scored_failures(
    tmp_path,
    monkeypatch,
    response,
    error_message,
    completion_tokens,
    reasoning_tokens,
    retryable,
    incomplete,
    output_limited,
    complete,
    error_rate,
):
    monkeypatch.setattr("src.benchmark_completion.current_problem_count", lambda _suite: 1)
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    run_id = _seed_database(source_db, "google/gemini-4-argon:high")
    with BenchmarkDatabase(str(source_db)) as db:
        db.update_run_metadata(run_id, json.dumps({"benchmark_version": CURRENT_BENCHMARK_VERSION}))
        conn = db._get_connection()
        conn.execute(
            """
            UPDATE results
            SET response = ?, error_message = ?, passed = 0, score = 0,
                completion_tokens = ?, reasoning_tokens = ?
            WHERE run_id = ? AND invalidated_at IS NULL
            """,
            (response, error_message, completion_tokens, reasoning_tokens, run_id),
        )
        conn.commit()
        db.recompute_run(run_id)
    export_database(str(source_db), str(results_dir))

    client = create_app(results_dir=str(results_dir)).test_client()
    run = client.get("/api/runs").get_json()[0]
    ranking = client.get("/api/ranking").get_json()[0]
    detail = client.get(f"/api/runs/{run['slug']}").get_json()

    for result in (run, ranking, detail):
        assert result["retryable_problem_count"] == int(retryable)
        assert result["incomplete_problem_count"] == int(incomplete)
        assert result["output_limited_problem_count"] == int(output_limited)
        assert result["is_complete"] is complete
    assert ranking["error_rate"] == error_rate


@pytest.mark.parametrize("response", ["", "partial answer"])
def test_waived_provider_failure_is_final_only_for_that_attempt(monkeypatch, response):
    from backend.database import BenchmarkDatabase as ApiDatabase
    from src.runner import BenchmarkRunner

    monkeypatch.setattr("src.benchmark_completion.current_problem_count", lambda _suite: 1)
    error = "Incomplete response: OpenAI provider failed: server_error"
    with ApiDatabase() as db:
        run_id = db.create_run(
            "openai/gpt-6.2-astra:max",
            json.dumps({"benchmark_version": CURRENT_BENCHMARK_VERSION}),
        )
        for waived in (True, False):
            db.save_result(
                run_id, "Problem", "qa", "tests", "prompt", response, "right", False,
                error_message=error,
                metadata=json.dumps({"retry_waived": True}) if waived else None,
            )
            db.recompute_run(run_id)
            row = db.get_active_result_map(run_id)["Problem"]
            assert BenchmarkRunner._result_needs_retry(row) is (not waived)
            ranking = db.get_model_ranking()[0]
            for summary in (db.get_run(run_id), ranking):
                assert summary["is_complete"] is waived
                assert summary["retryable_problem_count"] == int(not waived)
            assert ranking["error_rate"] == 100.0
            assert ranking["avg_score"] == 0.0


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_api_exposes_kindle_reasoning_effort_variants(tmp_path, effort):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    model = f"openai/gpt-5.6-sol:{effort}"
    _seed_database(source_db, model)
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model(model)
        db.update_run_metadata(run["id"], json.dumps({"reasoning_effort": effort}))
    export_database(str(source_db), str(results_dir))

    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()[0]
    )

    assert ranking["reasoning_effort"] == effort


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_api_exposes_gpt_54_mini_reasoning_effort_variants(tmp_path, effort):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    model = f"openai/gpt-5.4-mini:{effort}"
    _seed_database(source_db, model)
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model(model)
        db.update_run_metadata(run["id"], json.dumps({"reasoning_effort": effort}))
    export_database(str(source_db), str(results_dir))

    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()[0]
    )

    assert ranking["reasoning_effort"] == effort


@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high"])
def test_api_exposes_gpt_5_mini_reasoning_effort_variants(tmp_path, effort):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    model = f"openai/gpt-5-mini:{effort}"
    _seed_database(source_db, model)
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model(model)
        db.update_run_metadata(run["id"], json.dumps({"reasoning_effort": effort}))
    export_database(str(source_db), str(results_dir))

    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()[0]
    )

    assert ranking["reasoning_effort"] == effort


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_api_exposes_gpt_54_nano_reasoning_effort_variants(tmp_path, effort):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    model = f"openai/gpt-5.4-nano:{effort}"
    _seed_database(source_db, model)
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model(model)
        db.update_run_metadata(run["id"], json.dumps({"reasoning_effort": effort}))
    export_database(str(source_db), str(results_dir))

    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()[0]
    )

    assert ranking["reasoning_effort"] == effort


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_api_exposes_anthropic_reasoning_effort(tmp_path, effort):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    model = f"anthropic/sonnet-5:{effort}"
    _seed_database(source_db, model)
    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model(model)
        db.update_run_metadata(run["id"], json.dumps({"reasoning_effort": effort}))
    export_database(str(source_db), str(results_dir))

    ranking = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/ranking")
        .get_json()[0]
    )

    assert ranking["reasoning_effort"] == effort


def test_api_recomputes_partial_run_without_marking_it_complete(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    with BenchmarkDatabase(str(source_db)) as db:
        run_id = db.create_run("openai/gpt-5.6-sol:max")
        db.save_result(
            run_id,
            "Partial Problem",
            "qa",
            "tests",
            "prompt",
            "answer",
            "answer",
            True,
            score=1.0,
            weight=2.0,
        )
    export_database(str(source_db), str(results_dir))

    run = (
        create_app(results_dir=str(results_dir))
        .test_client()
        .get("/api/runs")
        .get_json()[0]
    )

    assert run["completed_at"] is None
    assert run["total_problems"] == 1
    assert run["total_passed"] == 1
    assert run["score"] == 100.0


def test_api_refreshes_when_snapshot_manifest_changes(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    with BenchmarkDatabase(str(source_db)) as db:
        run_id = db.create_run("openai/gpt-5.6-sol:max")
        db.save_result(
            run_id,
            "First Problem",
            "qa",
            "tests",
            "prompt",
            "answer",
            "answer",
            True,
            score=1.0,
        )
    export_database(str(source_db), str(results_dir))

    client = create_app(results_dir=str(results_dir)).test_client()
    assert client.get("/api/runs").get_json()[0]["total_problems"] == 1

    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model("openai/gpt-5.6-sol:max")
        db.save_result(
            run["id"],
            "Second Problem",
            "qa",
            "tests",
            "prompt",
            "wrong",
            "answer",
            False,
            score=0.0,
        )
    export_database(str(source_db), str(results_dir))

    refreshed = client.get("/api/runs").get_json()[0]
    assert refreshed["total_problems"] == 2
    assert refreshed["total_passed"] == 1
    assert refreshed["score"] == 50.0


def test_export_preserves_unchanged_snapshot_bytes_and_manifest_order(tmp_path):
    source_db = tmp_path / "source.db"
    reference_dir = tmp_path / "reference"
    results_dir = tmp_path / "snapshots"

    with BenchmarkDatabase(str(source_db)) as db:
        old_run_id = db.create_run("old/model", '{"reasoning_effort":"high"}')
        db.save_result(
            old_run_id,
            "Old Problem",
            "qa",
            "tests",
            "prompt",
            "98.33°F",
            "98.33°F",
            True,
            score=1.0,
            cost=1.23,
        )
        db.recompute_run(old_run_id)

        new_run_id = db.create_run("new/model", '{"reasoning_effort":"low"}')
        db.save_result(
            new_run_id,
            "New Problem",
            "qa",
            "tests",
            "prompt",
            "ok",
            "ok",
            True,
            score=1.0,
        )
        db.recompute_run(new_run_id)

    export_database(str(source_db), str(reference_dir))

    old_run_path = reference_dir / "models/old/model/run.json"
    old_chunk_path = reference_dir / "models/old/model/chunks/part-0001.json"
    old_run_obj = json.loads(old_run_path.read_text())
    old_chunk_obj = json.loads(old_chunk_path.read_text())

    old_run_text = (
        json.dumps(old_run_obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    )
    old_run_text = old_run_text.replace(
        '"total_cost": 1.23,',
        '"total_cost": 1.2300000000000002,',
    )
    old_chunk_text = (
        json.dumps(old_chunk_obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    )
    assert "\\u00b0" in old_chunk_text

    (results_dir / "models/old/model/chunks").mkdir(parents=True, exist_ok=True)
    (results_dir / "models/old/model/run.json").write_text(old_run_text)
    (results_dir / "models/old/model/chunks/part-0001.json").write_text(old_chunk_text)
    (results_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 6,
                "run_count": 1,
                "result_count": 1,
                "models": [
                    {
                        "model_name": "old/model",
                        "run_file": "models/old/model/run.json",
                        "result_count": 1,
                        "result_chunks": [
                            {
                                "path": "models/old/model/chunks/part-0001.json",
                                "rows": 1,
                            }
                        ],
                    }
                ],
            },
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
        )
        + "\n"
    )

    old_chunk_inode = (
        results_dir / "models/old/model/chunks/part-0001.json"
    ).stat().st_ino

    export_database(str(source_db), str(results_dir))

    # An unchanged snapshot is linked into the new export, not written again.
    assert (
        results_dir / "models/old/model/chunks/part-0001.json"
    ).stat().st_ino == old_chunk_inode
    assert (results_dir / "models/old/model/run.json").read_text() == old_run_text
    assert (
        results_dir / "models/old/model/chunks/part-0001.json"
    ).read_text() == old_chunk_text
    manifest = json.loads((results_dir / "manifest.json").read_text())
    assert [model["model_name"] for model in manifest["models"]] == [
        "old/model",
        "new/model",
    ]


def _export_two_models(tmp_path):
    results_dir = tmp_path / "snapshots"
    db = BenchmarkDatabase(":memory:")
    for model_name in ("first/model", "second/model"):
        run_id = db.create_run(model_name)
        db.save_result(
            run_id, "Problem", "qa", "tests", "prompt", "answer", "answer", True
        )
        db.recompute_run(run_id)
    export_results(db, str(results_dir))
    return db, results_dir


def test_repeated_export_writes_only_runs_changed_by_any_connection(tmp_path):
    db, results_dir = _export_two_models(tmp_path)
    first_chunk = results_dir / "models/first/model/chunks/part-0001.json"
    second_chunk = results_dir / "models/second/model/chunks/part-0001.json"
    first_inode = first_chunk.stat().st_ino

    def update_with_direct_sql():
        conn = db._get_connection()
        conn.execute("""
            UPDATE results SET response = 'changed'
            WHERE run_id = (SELECT id FROM runs WHERE model_name = 'second/model')
        """)
        conn.commit()

    try:
        thread = threading.Thread(target=update_with_direct_sql)
        thread.start()
        thread.join()
        export_results(db, str(results_dir))
    finally:
        db.close()

    assert json.loads(second_chunk.read_text())[0]["response"] == "changed"
    assert json.loads(first_chunk.read_text())[0]["response"] == "answer"
    assert first_chunk.stat().st_ino == first_inode


def _responses_by_model(db):
    rows = db._get_connection().execute("""
        SELECT runs.model_name, results.response
        FROM results JOIN runs ON runs.id = results.run_id
    """)
    return {row[0]: row[1] for row in rows}


def _set_response(db, model_name, response):
    conn = db._get_connection()
    conn.execute(
        """
        UPDATE results SET response = ?
        WHERE run_id = (SELECT id FROM runs WHERE model_name = ?)
        """,
        (response, model_name),
    )
    conn.commit()


def test_changed_only_load_reads_only_models_whose_files_changed(tmp_path, monkeypatch):
    writer, results_dir = _export_two_models(tmp_path)
    read_models = []
    load_model = results_store._load_model_snapshot

    def record_read(snapshot_dir, model, schema_version):
        read_models.append(model["model_name"])
        return load_model(snapshot_dir, model, schema_version)

    monkeypatch.setattr(results_store, "_load_model_snapshot", record_read)

    def reload(viewer):
        read_models.clear()
        hydrate_results(viewer, str(results_dir), changed_only=True)
        return list(read_models), _responses_by_model(viewer)

    with writer, BenchmarkDatabase(":memory:") as viewer:
        assert reload(viewer) == (
            ["first/model", "second/model"],
            {"first/model": "answer", "second/model": "answer"},
        )

        _set_response(writer, "second/model", "changed")
        third_run_id = writer.create_run("third/model")
        writer.save_result(
            third_run_id, "Problem", "qa", "tests", "prompt", "new", "answer", True
        )
        writer.recompute_run(third_run_id)
        export_results(writer, str(results_dir))
        assert reload(viewer) == (
            ["second/model", "third/model"],
            {"first/model": "answer", "second/model": "changed", "third/model": "new"},
        )

        conn = writer._get_connection()
        conn.execute("DELETE FROM results WHERE run_id = ?", (third_run_id,))
        conn.execute("DELETE FROM runs WHERE id = ?", (third_run_id,))
        conn.commit()
        export_results(writer, str(results_dir))
        assert reload(viewer) == (
            [],
            {"first/model": "answer", "second/model": "changed"},
        )

        # A write to the viewer itself changes no snapshot file.
        forget_hydrated_run(viewer, "first/model", "v1")
        _set_response(viewer, "first/model", "unsaved")
        assert reload(viewer) == (
            ["first/model"],
            {"first/model": "answer", "second/model": "changed"},
        )


def test_changed_only_load_restores_model_that_later_source_drops(tmp_path):
    primary, results_dir = _export_two_models(tmp_path)
    primary.close()
    overlay_dir = tmp_path / "overlay"
    sources = (str(results_dir), str(overlay_dir))

    with BenchmarkDatabase(":memory:") as overlay, BenchmarkDatabase() as viewer:
        run_id = overlay.create_run("first/model")
        overlay.save_result(
            run_id, "Problem", "qa", "tests", "prompt", "overlay", "answer", True
        )
        overlay.recompute_run(run_id)
        export_results(overlay, str(overlay_dir))
        hydrate_results_sources(viewer, sources, changed_only=True)
        assert _responses_by_model(viewer) == {
            "first/model": "overlay",
            "second/model": "answer",
        }

        conn = overlay._get_connection()
        conn.execute("DELETE FROM results")
        conn.execute("DELETE FROM runs")
        conn.commit()
        export_results(overlay, str(overlay_dir))
        hydrate_results_sources(viewer, sources, changed_only=True)
        assert _responses_by_model(viewer) == {
            "first/model": "answer",
            "second/model": "answer",
        }


def test_repeated_export_restores_snapshot_edited_by_another_program(tmp_path):
    db, results_dir = _export_two_models(tmp_path)
    chunk = results_dir / "models/first/model/chunks/part-0001.json"
    original = chunk.read_text()
    chunk.write_text(original.replace('"answer"', '"edited outside"'))

    try:
        export_results(db, str(results_dir))
    finally:
        db.close()

    assert chunk.read_text() == original


def test_hydrate_seeds_export_state_for_incremental_first_checkpoint(tmp_path, monkeypatch):
    writer, results_dir = _export_two_models(tmp_path)
    writer.close()

    with BenchmarkDatabase(":memory:") as runner_db:
        hydrate_results(runner_db, str(results_dir))
        _set_response(runner_db, "second/model", "updated")

        read_run_ids = []
        original_latest = results_store._latest_run_results

        def record_latest(conn, run_id):
            read_run_ids.append(run_id)
            return original_latest(conn, run_id)

        monkeypatch.setattr(results_store, "_latest_run_results", record_latest)
        export_results(runner_db, str(results_dir))

        assert len(read_run_ids) == 1
        assert _responses_by_model(runner_db) == {
            "first/model": "answer",
            "second/model": "updated",
        }


def test_snapshot_load_retries_atomic_directory_swap(tmp_path, monkeypatch):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)
    export_database(str(source_db), str(results_dir))

    with BenchmarkDatabase(str(source_db)) as db:
        run = db.get_latest_run_for_model("test/model")
        db.save_result(
            run["id"],
            "Problem Two",
            "qa",
            "tests",
            "prompt",
            "answer",
            "answer",
            True,
            score=1.0,
        )

    original_read = results_store._read_snapshot_json
    swapped = False

    def swap_before_first_snapshot_read(snapshot_dir, relative_path):
        nonlocal swapped
        if not swapped:
            swapped = True
            export_database(str(source_db), str(results_dir))
        return original_read(snapshot_dir, relative_path)

    monkeypatch.setattr(
        results_store,
        "_read_snapshot_json",
        swap_before_first_snapshot_read,
    )

    with load_results_database(str(results_dir)) as db:
        run = db.get_latest_run_for_model("test/model")
        assert len(db.get_active_result_map(run["id"])) == 2


def test_api_merges_snapshot_sources_and_refreshes_additional_source(tmp_path):
    primary_db = tmp_path / "primary.db"
    primary_results = tmp_path / "primary"
    additional_db = tmp_path / "additional.db"
    additional_results = tmp_path / "additional"

    _seed_database(primary_db, "test/model")
    export_database(str(primary_db), str(primary_results))

    with BenchmarkDatabase(str(additional_db)) as db:
        run_id = db.create_run("other/model", '{"reasoning_effort":"low"}')
        db.save_result(
            run_id,
            "Other Problem",
            "qa",
            "tests",
            "prompt",
            "answer",
            "answer",
            True,
        )
        db.recompute_run(run_id)
    export_database(str(additional_db), str(additional_results))

    app = create_app(
        results_dir=str(primary_results),
        additional_results_dirs=[str(additional_results)],
    )
    client = app.test_client()
    assert {run["model_name"] for run in client.get("/api/runs").get_json()} == {
        "other/model",
        "test/model",
    }

    with BenchmarkDatabase(str(additional_db)) as db:
        run = db.get_latest_run_for_model("other/model")
        db.save_result(
            run["id"],
            "Second Other Problem",
            "qa",
            "tests",
            "prompt",
            "answer",
            "answer",
            True,
        )
        db.recompute_run(run["id"])
    export_database(str(additional_db), str(additional_results))

    other = next(
        run
        for run in client.get("/api/runs").get_json()
        if run["model_name"] == "other/model"
    )
    assert other["total_problems"] == 2


def test_later_snapshot_source_replaces_matching_model(tmp_path):
    primary_db = tmp_path / "primary.db"
    primary_results = tmp_path / "primary"
    additional_db = tmp_path / "additional.db"
    additional_results = tmp_path / "additional"

    _seed_database(primary_db, "test/model")
    export_database(str(primary_db), str(primary_results))
    _seed_database(additional_db, "test/model")
    with BenchmarkDatabase(str(additional_db)) as db:
        run = db.get_latest_run_for_model("test/model")
        db.save_result(
            run["id"],
            "Problem Two",
            "qa",
            "tests",
            "prompt",
            "overlay",
            "overlay",
            True,
        )
        db.recompute_run(run["id"])
    export_database(str(additional_db), str(additional_results))

    with BenchmarkDatabase(":memory:") as db:
        stats = hydrate_results_sources(
            db,
            (str(primary_results), str(additional_results)),
        )
        run = db.get_latest_run_for_model("test/model")
        results = db.get_run_results(run["id"])

    assert stats["runs"] == 1
    assert {result["problem_name"] for result in results} == {
        "Problem One",
        "Problem Two",
    }


def test_hydration_replaces_stale_runtime_cache(tmp_path):
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(db_path)
    export_database(str(db_path), str(results_dir))

    with BenchmarkDatabase(str(db_path)) as db:
        stale_run_id = db.create_run("stale/model")
        db.save_result(
            stale_run_id,
            "Stale Problem",
            "qa",
            "tests",
            "stale",
            "stale",
            "stale",
            True,
        )

    stale_sidecars = [
        db_path.parent / f"{db_path.name}{suffix}" for suffix in ("-shm", "-wal")
    ]
    for sidecar in stale_sidecars:
        sidecar.write_text("stale")

    hydrate_database(str(db_path), str(results_dir))

    conn = sqlite3.connect(db_path)
    try:
        models = {
            row[0] for row in conn.execute("SELECT model_name FROM runs").fetchall()
        }
    finally:
        conn.close()

    assert models == {"test/model"}
    assert all(not sidecar.exists() for sidecar in stale_sidecars)


def test_hydration_generates_runtime_ids_from_snapshots(tmp_path):
    source_db = tmp_path / "source.db"
    runtime_db = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)
    export_database(str(source_db), str(results_dir))

    run_path = results_dir / "models" / "test" / "model" / "run.json"
    run = json.loads(run_path.read_text())
    run["id"] = 900
    run_path.write_text(json.dumps(run))

    chunk_path = results_dir / "models" / "test" / "model" / "chunks" / "part-0001.json"
    rows = json.loads(chunk_path.read_text())
    rows[0]["id"] = 1200
    rows[0]["run_id"] = 900
    chunk_path.write_text(json.dumps(rows))

    hydrate_database(str(runtime_db), str(results_dir))

    conn = sqlite3.connect(runtime_db)
    conn.row_factory = sqlite3.Row
    try:
        hydrated_run = conn.execute("SELECT id FROM runs").fetchone()
        hydrated_result = conn.execute("SELECT id, run_id FROM results").fetchone()
    finally:
        conn.close()

    assert hydrated_run["id"] == 1
    assert hydrated_result["id"] == 1
    assert hydrated_result["run_id"] == 1


def test_export_order_is_stable_without_runtime_ids(tmp_path):
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"

    with BenchmarkDatabase(str(db_path)) as db:
        z_run = db.create_run("z/model")
        db.save_result(z_run, "B Problem", "qa", "tests", "b", "b", "b", True)
        db.save_result(z_run, "A Problem", "qa", "tests", "a", "a", "a", True)
        a_run = db.create_run("a/model")
        db.save_result(a_run, "C Problem", "qa", "tests", "c", "c", "c", True)

    export_database(str(db_path), str(results_dir))

    manifest = json.loads((results_dir / "manifest.json").read_text())
    assert [model["model_name"] for model in manifest["models"]] == [
        "a/model",
        "z/model",
    ]

    z_rows = json.loads(
        (results_dir / "models/z/model/chunks/part-0001.json").read_text()
    )
    assert [row["problem_name"] for row in z_rows] == ["A Problem", "B Problem"]
    assert all("id" not in row and "run_id" not in row for row in z_rows)


def test_export_ignores_results_without_run_owner(tmp_path):
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(db_path)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("""
            INSERT INTO results (
                run_id, problem_name, problem_type, category, prompt,
                response, expected, passed, score, weight, created_at
            )
            VALUES (999, 'Orphan Problem', 'qa', 'tests', 'prompt',
                    'response', 'expected', 1, 1.0, 1.0, '2026-01-01')
            """)
        conn.commit()
    finally:
        conn.close()

    exported = export_database(str(db_path), str(results_dir))

    assert exported == {"runs": 1, "results": 1, "chunks": 1}


def test_api_updates_are_exported_back_to_json(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)
    export_database(str(source_db), str(results_dir))

    app = create_app(results_dir=str(results_dir))
    client = app.test_client()

    run = client.get("/api/runs").get_json()[0]
    result = client.get(f"/api/runs/{run['slug']}/results").get_json()[0]
    response = client.patch(
        f"/api/runs/{run['slug']}/results/{result['slug']}",
        json={"passed": False, "score": 0.5, "error_message": "reviewed"},
    )
    assert response.status_code == 200

    db = load_results_database(str(results_dir))
    conn = db._get_connection()
    try:
        row = conn.execute(
            "SELECT passed, score, error_message FROM results WHERE id = ?",
            (result["id"],),
        ).fetchone()
    finally:
        db.close()

    assert row["passed"] == 0
    assert row["score"] == 0.5
    assert row["error_message"] == "reviewed"
    assert not (tmp_path / "benchmark_results.db").exists()


def test_in_memory_adapter_exports_without_runtime_db(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)
    export_database(str(source_db), str(results_dir))
    source_db.unlink()

    db = load_results_database(str(results_dir))
    try:
        db.create_run("another/model")
        exported = export_results(db, str(results_dir))
    finally:
        db.close()

    assert exported == {"runs": 2, "results": 1, "chunks": 1}
    assert list(tmp_path.glob("*.db")) == []


def test_in_memory_adapter_shares_data_across_thread_connections(tmp_path):
    source_db = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)
    export_database(str(source_db), str(results_dir))
    source_db.unlink()

    db = load_results_database(str(results_dir))
    main_conn = db._get_connection()
    worker_connection_ids = []

    def add_run():
        worker_connection_ids.append(id(db._get_connection()))
        db.create_run("worker/model")

    worker = threading.Thread(target=add_run)
    worker.start()
    worker.join()

    try:
        models = {
            row[0]
            for row in main_conn.execute("SELECT model_name FROM runs").fetchall()
        }
    finally:
        db.close()

    assert worker_connection_ids != [id(main_conn)]
    assert models == {"test/model", "worker/model"}


def test_model_alias_uses_filesystem_safe_directory(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(db_path, "provider/free:model")

    export_database(str(db_path), str(results_dir))

    manifest = json.loads((results_dir / "manifest.json").read_text())
    assert manifest["models"][0]["run_file"] == "models/provider/free%3Amodel/run.json"


def test_model_owned_v2_snapshots_still_hydrate(tmp_path):
    source_db = tmp_path / "source.db"
    runtime_db = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)
    export_database(str(source_db), str(results_dir))

    manifest_path = results_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["schema_version"] = 2
    manifest_path.write_text(json.dumps(manifest))
    run_path = results_dir / "models" / "test" / "model" / "run.json"
    run = json.loads(run_path.read_text())
    run["id"] = 1
    run_path.write_text(json.dumps(run))
    chunk_path = results_dir / "models" / "test" / "model" / "chunks" / "part-0001.json"
    rows = json.loads(chunk_path.read_text())
    for field in (
        "input_tokens",
        "cached_input_tokens",
        "output_tokens",
        "reasoning_tokens",
        "token_details_available",
    ):
        rows[0].pop(field, None)
    rows[0]["id"] = 1
    rows[0]["run_id"] = 1
    chunk_path.write_text(json.dumps(rows))

    stats = hydrate_database(str(runtime_db), str(results_dir))

    assert stats == {"runs": 1, "results": 1, "chunks": 1}
    conn = sqlite3.connect(runtime_db)
    conn.row_factory = sqlite3.Row
    try:
        result = conn.execute("SELECT * FROM results").fetchone()
    finally:
        conn.close()
    assert result["input_tokens"] == result["prompt_tokens"] == 7
    assert result["output_tokens"] == result["completion_tokens"] == 11
    assert result["cached_input_tokens"] == 0
    assert result["reasoning_tokens"] == 0
    assert result["token_details_available"] == 0


def test_legacy_global_chunks_still_hydrate(tmp_path):
    source_db = tmp_path / "source.db"
    runtime_db = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    _seed_database(source_db)

    conn = sqlite3.connect(source_db)
    conn.row_factory = sqlite3.Row
    try:
        runs = [dict(row) for row in conn.execute("SELECT * FROM runs ORDER BY id")]
        results = [
            dict(row) for row in conn.execute("SELECT * FROM results ORDER BY id")
        ]
    finally:
        conn.close()

    (results_dir / "chunks").mkdir(parents=True)
    (results_dir / "runs.json").write_text(json.dumps(runs))
    (results_dir / "chunks" / "part-0001.json").write_text(json.dumps(results))
    (results_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "runs_file": "runs.json",
                "run_count": 1,
                "result_count": 2,
                "result_chunks": [{"path": "chunks/part-0001.json", "rows": 2}],
            }
        )
    )

    stats = hydrate_database(str(runtime_db), str(results_dir))

    assert stats == {"runs": 1, "results": 2, "chunks": 1}
