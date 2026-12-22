import json

import pytest

from backend.api.routes import create_app
from backend.database.db import BenchmarkDatabase as WebDatabase
from backend.database.db import result_slug, run_slug
from src.database import BenchmarkDatabase
from src.problem_loader import ProblemLoader
from src.results_store import (
    export_results,
    hydrate_results_sources,
    load_results_database,
)


def seed_result(
    db, suite, model="test/shared", problem="Shared problem", complete=True
):
    metadata = {"benchmark_version": "v10" if suite == "v1" else "decisions-v1.3"}
    if suite != "v1":
        metadata["benchmark_suite"] = suite
    run = db.create_run(model, json.dumps(metadata))
    db.save_result(
        run,
        problem,
        "qa" if suite == "v1" else "decision",
        "tests",
        "prompt",
        None if suite == "v1" else "answer",
        "answer",
        suite != "v1",
        error_message="API error: failure" if suite == "v1" else None,
    )
    db.recompute_run(run)
    if not complete:
        db._get_connection().execute(
            "UPDATE runs SET completed_at = NULL, started_at = '2020-01-01' WHERE id = ?",
            (run,),
        )
        db._get_connection().commit()
    return run


def test_decisions_fresh_execution_never_resets_v1_and_survives_reopen(tmp_path):
    path = str(tmp_path / "runs.db")
    with BenchmarkDatabase(path) as db:
        v1 = seed_result(db, "v1", complete=False)
        original = dict(db.get_run(v1))
        decisions = seed_result(db, "decisions_v1")
        assert v1 != decisions
        db.reset_run_for_fresh_execution(
            decisions, '{"benchmark_suite":"decisions_v1"}'
        )
        assert dict(db.get_run(v1)) == original
        assert len(db.get_active_run_results(v1)) == 1
        assert not db.get_active_run_results(decisions)
        with pytest.raises(ValueError, match="Cannot change suite"):
            db.reset_run_for_fresh_execution(v1, '{"benchmark_suite":"decisions_v1"}')
    with BenchmarkDatabase(path) as db:
        assert db.get_latest_run_for_model("test/shared", "v1")["id"] == v1
        assert (
            db.get_latest_run_for_model("test/shared", "decisions_v1")["id"]
            == decisions
        )


def test_adding_decisions_preserves_v1_snapshot_bytes_and_stable_slugs(tmp_path):
    snapshots = tmp_path / "snapshots"
    with WebDatabase() as db:
        v1 = seed_result(db, "v1", complete=False)
        db._get_connection().execute(
            "UPDATE runs SET total_output_tokens = 123, score = 12.5 WHERE id = ?",
            (v1,),
        )
        db._get_connection().commit()
        export_results(db, str(snapshots))
        original = {
            str(p.relative_to(snapshots)): p.read_bytes()
            for p in snapshots.rglob("*.json")
            if p.name != "manifest.json"
        }
        original_slug = db.get_run(v1)["slug"]
    with load_results_database(str(snapshots), database_class=WebDatabase) as db:
        v1 = db.get_latest_run_for_model("test/shared")["id"]
        decisions = seed_result(db, "decisions_v1")
        assert db.get_run(v1)["slug"] == original_slug
        assert db.get_run(decisions)["slug"] != original_slug
        export_results(db, str(snapshots))
    assert all(
        (snapshots / name).read_bytes() == content for name, content in original.items()
    )
    with load_results_database(str(snapshots), database_class=WebDatabase) as db:
        assert len(db.get_all_runs("v1")) == len(db.get_all_runs("decisions_v1")) == 1
        assert db.get_model_ranking("v1")[0]["benchmark_suite"] == "v1"
        assert db.get_model_ranking("v1")[0]["error_rate"] == 100
        assert (
            db.get_run(db.get_latest_run_for_model("test/shared")["id"])["completed_at"]
            is None
        )


def test_api_filters_same_model_and_problem_without_hiding_historical_failures(
    tmp_path,
):
    snapshots = str(tmp_path / "snapshots")
    with WebDatabase() as db:
        v1 = seed_result(db, "v1", complete=False)
        decisions = seed_result(db, "decisions_v1")
        slug1, slug2 = db.get_run(v1)["slug"], db.get_run(decisions)["slug"]
        export_results(db, snapshots)
    client = create_app(results_dir=snapshots).test_client()
    suites = client.get("/api/suites").get_json()
    assert [suite["id"] for suite in suites] == ["v1", "decisions_v1"]
    for suite in ("v1", "decisions_v1"):
        assert (
            client.get(f"/api/runs?suite={suite}").get_json()[0]["benchmark_suite"]
            == suite
        )
        assert (
            client.get(f"/api/ranking?suite={suite}").get_json()[0]["benchmark_suite"]
            == suite
        )
        assert (
            client.get(
                f"/api/problems/Shared%20problem/history?suite={suite}"
            ).get_json()[0]["benchmark_suite"]
            == suite
        )
        assert (
            client.get(f"/api/problems/stats?suite={suite}").get_json()[0][
                "total_attempts"
            ]
            == 1
        )
    assert client.get(f"/api/runs/{slug1}?suite=decisions_v1").status_code == 404
    assert client.get(f"/api/runs/{slug2}/results?suite=v1").status_code == 404
    assert client.get(f"/api/compare/{slug1}/{slug2}?suite=decisions_v1").status_code == 400
    assert client.get("/api/ranking?suite=unknown").status_code == 400
    assert client.get("/api/runs").get_json()[0]["benchmark_suite"] == "v1"


def test_multiple_snapshot_sources_override_only_matching_suite_and_model(tmp_path):
    first, second = str(tmp_path / "first"), str(tmp_path / "second")
    with BenchmarkDatabase() as db:
        seed_result(db, "v1")
        seed_result(db, "decisions_v1", problem="Original decision")
        export_results(db, first)
    with BenchmarkDatabase() as db:
        seed_result(db, "decisions_v1", problem="Updated decision")
        export_results(db, second)
    with BenchmarkDatabase() as db:
        hydrate_results_sources(db, [first, second])
        assert set(
            db.get_active_result_map(
                db.get_latest_run_for_model("test/shared", "v1")["id"]
            )
        ) == {"Shared problem"}
        assert set(
            db.get_active_result_map(
                db.get_latest_run_for_model("test/shared", "decisions_v1")["id"]
            )
        ) == {"Updated decision"}


def test_fixed_decision_grades_cannot_be_overridden(tmp_path):
    snapshots = str(tmp_path / "snapshots")
    suite = "decisions_v1"
    with WebDatabase() as db:
        run_id = seed_result(db, suite)
        run_key = db.get_run(run_id)["slug"]
        export_results(db, snapshots)
    client = create_app(results_dir=snapshots).test_client()
    result = client.get(f"/api/runs/{run_key}/results?suite={suite}").get_json()[0]
    for path in (
        f"/api/results/{result['id']}",
        f"/api/runs/{run_key}/results/{result['slug']}",
    ):
        assert (
            client.patch(f"{path}?suite={suite}", json={"passed": True}).status_code
            == 409
        )
    assert (
        client.get(f"/api/runs/{run_key}/results?suite={suite}").get_json()[0] == result
    )


def test_problem_loader_merges_extra_dropin_dirs_and_overrides_by_name(tmp_path):
    primary = tmp_path / "problems"
    extra = tmp_path / "extra_problems"
    for root, name, answer in (
        (primary / "qa", "Base problem", "1"),
        (primary / "qa", "Override problem", "old"),
        (extra / "qa", "Override problem", "new"),
        (extra / "qa", "Dropin problem", "42"),
    ):
        root.mkdir(parents=True, exist_ok=True)
        slug = name.lower().replace(" ", "_")
        (root / f"{slug}.md").write_text(
            f"---\nname: {name}\ntype: qa\n---\n# Problem\nAnswer.\n# Solution\n{answer}\n"
        )
    loaded = {
        p.name: p
        for p in ProblemLoader(
            str(primary), extra_problems_dirs=[str(extra)]
        ).load_all_problems()
    }
    assert set(loaded) == {"Base problem", "Override problem", "Dropin problem"}
    assert loaded["Override problem"].solution == "new"
    assert loaded["Dropin problem"].solution == "42"


@pytest.mark.parametrize("legacy", [True, False])
def test_decision_scores_blend_saved_metrics_across_api_views(tmp_path, legacy):
    snapshots = str(tmp_path / "snapshots")
    with WebDatabase() as db:
        for model, results in [
            ("test/uncertain", [(True, 0.8)] * 5),
            ("test/sharp", [(True, 1.0)] * 4 + [(False, 0.5)]),
        ]:
            metadata = json.dumps(
                {
                    "benchmark_suite": "decisions_v1",
                    "primary_metric": "brier",
                    "decision_summary": {},
                }
            )
            run = db.create_run(model, metadata)
            for i, (passed, probability_score) in enumerate(results):
                metrics = {
                    "correct": int(passed),
                    "probability_score": probability_score,
                    "brier": 1 - probability_score,
                }
                db.save_result(
                    run,
                    f"Decision {i}",
                    "decision",
                    "test",
                    "state",
                    "answer",
                    "label",
                    passed,
                    score=(
                        probability_score
                        if legacy
                        else 0.5 * (passed + probability_score)
                    ),
                    metadata=json.dumps({"decision_metrics": metrics}),
                    execution_time=0.4,
                    completion_tokens=1 if model == "test/sharp" else 50,
                )
            db.recompute_run(run)
        export_results(db, snapshots)
    client = create_app(results_dir=snapshots).test_client()
    ranking = client.get("/api/ranking?suite=decisions_v1").get_json()
    assert [row["model_name"] for row in ranking] == ["test/uncertain", "test/sharp"]
    assert ranking[0]["avg_score"] == 90
    assert ranking[1]["avg_score"] == 85
    assert ranking[0]["brier"] == pytest.approx(0.2)
    assert ranking[0]["accuracy"] == 1
    assert ranking[1]["probability_score"] == 0.9
    assert all(row["primary_metric"] == "decision_score" for row in ranking)
    assert all(row["decisions_per_second"] == 2.5 for row in ranking)
    assert ranking[0]["tokens_per_second"] != ranking[1]["tokens_per_second"]
    for row in ranking:
        url = f"/api/runs/{row['latest_run_slug']}"
        assert (
            client.get(f"{url}?suite=decisions_v1").get_json()["score"]
            == row["avg_score"]
        )
        for suffix in ("stats", "categories"):
            assert (
                client.get(f"{url}/{suffix}?suite=decisions_v1").get_json()[0][
                    "avg_score"
                ]
                == row["avg_score"]
            )
        results = client.get(f"{url}/results?suite=decisions_v1").get_json()
        assert sum(result["score"] for result in results) / 5 * 100 == row["avg_score"]
    problems = client.get("/api/problems/stats?suite=decisions_v1").get_json()
    assert problems[0]["avg_score"] == pytest.approx(57.5)
