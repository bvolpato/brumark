import json

import pytest

from scripts.backfill_result_costs import backfill_result_costs, row_cost
from src.pricing import load_model_pricing_data
from src.results_store import acquire_results_lock


def seed_snapshots(tmp_path):
    for name in ("selected", "other"):
        (tmp_path / f"{name}-run.json").write_text(
            json.dumps({"total_cost": 0, "score": 75})
        )
        (tmp_path / f"{name}-rows.json").write_text(
            json.dumps(
                [
                    {
                        "prompt_tokens": 1000,
                        "completion_tokens": 1000,
                        "cost": 0,
                        "score": 0.75,
                        "response": "answer",
                    }
                ]
            )
        )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "model_name": f"openai/{model}:low",
                        "run_file": f"{name}-run.json",
                        "result_chunks": [{"path": f"{name}-rows.json", "rows": 1}],
                    }
                    for name, model in (
                        ("selected", "gpt-6.1-sol"),
                        ("other", "gpt-6-sol"),
                    )
                ]
            }
        )
    )
    return manifest


def test_backfill_updates_selected_costs_and_refresh_signal_only(tmp_path):
    manifest = seed_snapshots(tmp_path)
    before = {path: path.read_bytes() for path in tmp_path.iterdir()}
    original_mtime = manifest.stat().st_mtime_ns
    kwargs = {"results_dir": str(tmp_path), "model_names": ["openai/gpt-6.1-sol:low"]}
    dry_run = backfill_result_costs(**kwargs)
    assert dry_run.changed == dry_run.runs_changed == 1
    assert {path: path.read_bytes() for path in tmp_path.iterdir()} == before
    assert manifest.stat().st_mtime_ns == original_mtime

    written = backfill_result_costs(**kwargs, write=True)
    # Sol bills uncached input as a cache write, plus output.
    assert written.after_cost == pytest.approx(0.025)
    assert json.loads((tmp_path / "selected-run.json").read_text()) == {
        "total_cost": 0.025,
        "score": 75,
    }
    row = json.loads((tmp_path / "selected-rows.json").read_text())[0]
    assert row == {
        "prompt_tokens": 1000,
        "completion_tokens": 1000,
        "cost": 0.025,
        "score": 0.75,
        "response": "answer",
    }
    assert manifest.read_bytes() == before[manifest]
    assert manifest.stat().st_mtime_ns > original_mtime
    for name in ("other-run.json", "other-rows.json"):
        assert (tmp_path / name).read_bytes() == before[tmp_path / name]
    assert backfill_result_costs(**kwargs, write=True).changed == 0


def test_backfill_rejects_another_snapshot_writer(tmp_path):
    seed_snapshots(tmp_path)
    with acquire_results_lock(str(tmp_path)):
        with pytest.raises(RuntimeError, match="already running"):
            backfill_result_costs(results_dir=str(tmp_path), write=True)


@pytest.mark.parametrize(
    "stored,expected",
    [
        # Possible with a mix of both tiers, so the per-request total stays.
        (0.30, 0.30),
        # Neither tier can produce this cost, so use the lower tier.
        (4.00, 0.07),
    ],
)
def test_summed_tool_rows_are_not_priced_as_one_long_request(stored, expected):
    row = {
        "problem_type": "tools",
        "prompt_tokens": 200_000,
        "completion_tokens": 100_000,
        "cost": stored,
    }
    model = "anthropic/haiku-5.5:max"
    assert row_cost(model, row, load_model_pricing_data()) == pytest.approx(expected)
