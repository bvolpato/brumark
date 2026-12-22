import json

from backend.api.routes import create_app
from src.benchmark_version import (
    BENCHMARK_VERSION_METADATA_KEY,
    CURRENT_BENCHMARK_VERSION,
    LEGACY_BENCHMARK_VERSION,
    RETIRED_BENCHMARK_VERSION,
    annotate_run_versions,
    benchmark_version,
    benchmark_version_status,
)
from src.database import BenchmarkDatabase
from src.results_store import export_database, load_results_database


def _save_completed_run(db, model_name, metadata=None):
    run_id = db.create_run(model_name, metadata)
    db.save_result(
        run_id,
        "Version Test",
        "qa",
        "tests",
        "return ok",
        "ok",
        "ok",
        True,
    )
    db.recompute_run(run_id)
    return run_id


def test_missing_benchmark_version_defaults_to_stale_v2():
    assert benchmark_version(None) == LEGACY_BENCHMARK_VERSION
    assert benchmark_version('{"temperature": 0}') == LEGACY_BENCHMARK_VERSION
    assert benchmark_version_status(None) == {
        "corpus_revision": "v2",
        "benchmark_version": "v2",
        "current_benchmark_version": "v10",
        "is_stale": True,
    }


def test_retired_model_is_stale_even_with_current_corpus_metadata(monkeypatch):
    monkeypatch.setattr(
        "src.benchmark_version.RETIRED_BENCHMARK_MODELS",
        frozenset({"openai/retired-model"}),
    )
    current_metadata = json.dumps(
        {BENCHMARK_VERSION_METADATA_KEY: CURRENT_BENCHMARK_VERSION}
    )

    assert benchmark_version_status(current_metadata, "openai/retired-model") == {
        "corpus_revision": CURRENT_BENCHMARK_VERSION,
        "benchmark_version": RETIRED_BENCHMARK_VERSION,
        "current_benchmark_version": CURRENT_BENCHMARK_VERSION,
        "is_stale": True,
    }


def test_annotation_marks_selected_models_current_and_legacy_models_stale(tmp_path):
    db_path = tmp_path / "runtime.db"
    with BenchmarkDatabase(str(db_path)) as db:
        current_run = _save_completed_run(db, "openai/gpt-6-luna:high")
        stale_run = _save_completed_run(db, "google/gemini-3.5-flash")

        counts = annotate_run_versions(db, ["openai/gpt-6-luna:high"])
        assert counts == {"current": 1, "stale": 1}

        conn = db._get_connection()
        current_metadata = json.loads(
            conn.execute(
                "SELECT metadata FROM runs WHERE id = ?", (current_run,)
            ).fetchone()["metadata"]
        )
        stale_metadata = json.loads(
            conn.execute(
                "SELECT metadata FROM runs WHERE id = ?", (stale_run,)
            ).fetchone()["metadata"]
        )

    assert current_metadata[BENCHMARK_VERSION_METADATA_KEY] == CURRENT_BENCHMARK_VERSION
    assert stale_metadata[BENCHMARK_VERSION_METADATA_KEY] == LEGACY_BENCHMARK_VERSION


def test_api_exposes_version_status_and_ranks_current_models_first(tmp_path):
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    with BenchmarkDatabase(str(db_path)) as db:
        _save_completed_run(db, "openai/gpt-6-luna:high")
        _save_completed_run(db, "google/gemini-3.5-flash")
        annotate_run_versions(db, ["openai/gpt-6-luna:high"])
    export_database(str(db_path), str(results_dir))

    app = create_app(results_dir=str(results_dir))
    client = app.test_client()
    ranking = client.get("/api/ranking").get_json()
    runs = client.get("/api/runs").get_json()

    assert [row["model_name"] for row in ranking] == [
        "openai/gpt-6-luna:high",
        "google/gemini-3.5-flash",
    ]
    assert ranking[0]["benchmark_version"] == CURRENT_BENCHMARK_VERSION
    assert ranking[0]["is_stale"] is False
    assert ranking[1]["benchmark_version"] == LEGACY_BENCHMARK_VERSION
    assert ranking[1]["is_stale"] is True
    assert {row["model_name"]: row["is_stale"] for row in runs} == {
        "openai/gpt-6-luna:high": False,
        "google/gemini-3.5-flash": True,
    }

    hydrated = load_results_database(str(results_dir))
    try:
        metadata = (
            hydrated._get_connection()
            .execute(
                "SELECT metadata FROM runs WHERE model_name = ?",
                ("google/gemini-3.5-flash",),
            )
            .fetchone()["metadata"]
        )
    finally:
        hydrated.close()
    assert (
        json.loads(metadata)[BENCHMARK_VERSION_METADATA_KEY] == LEGACY_BENCHMARK_VERSION
    )


def test_api_marks_retired_models_stale_without_rewriting_snapshots(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        "src.benchmark_version.RETIRED_BENCHMARK_MODELS",
        frozenset({"openai/retired-model"}),
    )
    db_path = tmp_path / "runtime.db"
    results_dir = tmp_path / "snapshots"
    current_metadata = json.dumps(
        {BENCHMARK_VERSION_METADATA_KEY: CURRENT_BENCHMARK_VERSION}
    )
    with BenchmarkDatabase(str(db_path)) as db:
        _save_completed_run(db, "openai/gpt-5.6-luna:low", current_metadata)
        _save_completed_run(db, "openai/retired-model", current_metadata)
    export_database(str(db_path), str(results_dir))

    app = create_app(results_dir=str(results_dir))
    client = app.test_client()
    ranking = client.get("/api/ranking").get_json()
    runs = client.get("/api/runs").get_json()

    assert [row["model_name"] for row in ranking] == [
        "openai/gpt-5.6-luna:low",
        "openai/retired-model",
    ]
    assert ranking[0]["is_stale"] is False
    assert ranking[1]["benchmark_version"] == RETIRED_BENCHMARK_VERSION
    assert ranking[1]["is_stale"] is True
    assert {
        row["model_name"]: row["benchmark_version"]
        for row in runs
        if row["model_name"] == "openai/retired-model"
    } == {
        "openai/retired-model": RETIRED_BENCHMARK_VERSION,
    }
