"""Protect native probability precision and local worker ordering."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from types import SimpleNamespace

import pytest

from serve_local_decisions import WorkerQueue, create_app
from src.decisions.adapters import DecisionAdapter, DecisionProviderError
from src.decisions.corpus import load_decision_cases
from src.decisions.evaluation import score_answer
from src.decisions.local import (
    LOCAL_MANIFEST,
    LocalDecisionAdapter,
    normalize_local_answer,
)


@pytest.fixture
def cases():
    return load_decision_cases()


@pytest.mark.parametrize("kind", ["choice", "predicate", "score"])
def test_local_payload_preserves_native_rubric_and_canonical_evidence(cases, kind):
    case = next(c for c in cases if c.question["type"] == kind)
    adapter = LocalDecisionAdapter.__new__(LocalDecisionAdapter)
    adapter.api_model = "laya"
    expected = DecisionAdapter("typesafe", api_key="unused").payload(case)
    assert adapter.payload(case) == {**expected, "model": "laya"}


def test_raw_predicate_probability_is_not_replaced_by_rounded_noul(cases):
    case = next(c for c in cases if c.question["type"] == "predicate")
    body = {
        "answers": {case.id: {"type": "noul", "noul": 0.5}},
        "raw_probabilities": {case.id: [0.5001, 0.4999]},
    }
    answer = normalize_local_answer(case, body)
    assert answer.value == 0.4999
    assert score_answer(case, answer)[1]["predicted"] is False
    assert answer.cost == 0


def test_raw_score_uses_full_distribution_and_mode_for_accuracy(cases):
    case = replace(
        next(c for c in cases if c.question["type"] == "score"),
        question={"type": "score", "instructions": "Rate it", "levels": [{}, {}, {}]},
        expected=2,
    )
    body = {
        "answers": {
            case.id: {
                "type": "score",
                "score": 1.29,
                "probabilities": {"0": 0.04, "1": 0.63, "2": 0.33},
            }
        },
        "raw_probabilities": {case.id: [0.1, 0.3, 0.6]},
    }
    answer = normalize_local_answer(case, body)
    assert answer.value == pytest.approx(1.5)
    assert score_answer(case, answer)[0] is True
    assert answer.raw == body


def test_laya_four_decimal_quantization_is_normalized(cases):
    case = replace(
        next(c for c in cases if c.question["type"] == "choice"),
        question={
            "type": "choice",
            "instructions": "Pick",
            "choices": [{"value": key} for key in "abc"],
        },
    )
    answer = normalize_local_answer(
        case,
        {
            "answers": {
                case.id: {
                    "type": "choice",
                    "choice": "a",
                    "probabilities": {"a": 0.3333, "b": 0.3333, "c": 0.3333},
                }
            }
        },
    )
    assert sum(answer.probabilities.values()) == pytest.approx(1)


@pytest.mark.parametrize("raw", [[0.1], [0.9, 0.9], [float("nan"), 0.1], [-0.1, 1.1]])
def test_invalid_raw_probability_distribution_is_rejected(cases, raw):
    case = next(c for c in cases if c.question["type"] == "predicate")
    with pytest.raises(DecisionProviderError):
        normalize_local_answer(
            case,
            {
                "answers": {case.id: {"type": "noul", "noul": 0.5}},
                "raw_probabilities": {case.id: raw},
            },
        )


def test_kev_cannot_fall_back_to_rounded_native_answers(cases):
    case = next(c for c in cases if c.question["type"] == "predicate")
    with pytest.raises(DecisionProviderError, match="full-precision"):
        normalize_local_answer(
            case,
            {"model": "kev-0.8b", "answers": {case.id: {"type": "noul", "noul": 0.5}}},
        )


def test_report_uses_uniform_probability_baseline_and_sample_bins(cases):
    from src.decisions.local_report import distribution_metrics, uniform_rows

    subset = [
        next(c for c in cases if c.question["type"] == kind)
        for kind in ("choice", "predicate", "score")
    ]
    rows = uniform_rows(subset)
    expected_loss = (
        sum(0.5 * (1 - 1 / len(row["metrics"]["probabilities"])) for row in rows) / 3
    )
    assert sum(row["metrics"]["brier"] for row in rows) / 3 == pytest.approx(
        expected_loss
    )
    diagnostics = distribution_metrics(rows, subset)
    assert diagnostics["mean_normalized_entropy"] == pytest.approx(1)
    assert sum(diagnostics["truth_probability_histogram"]) == 3
    assert sum(bin["count"] for bin in diagnostics["reliability_bins"]) == 3


def test_local_regrade_uses_full_precision_without_another_inference_call(cases):
    from src.decisions.runner import evaluate_case

    case = next(c for c in cases if c.question["type"] == "predicate")
    body = {
        "model": "kev-0.8b",
        "answers": {case.id: {"type": "noul", "noul": 0.5}},
        "raw_probabilities": {case.id: [0.5001, 0.4999]},
    }
    adapter = SimpleNamespace(
        provider="kevala",
        api_model="kev-0.8b",
        normalize=normalize_local_answer,
        evaluate=lambda _: pytest.fail(
            "A retained valid response must be graded locally"
        ),
    )
    retained = {
        "metadata": json.dumps({"provider_response": body, "attempts": 1}),
        "execution_time": 0.2,
    }
    _, _, metrics, error, elapsed, _, cost, _ = evaluate_case(adapter, case, retained)
    assert error is None and elapsed == 0.2 and cost == 0
    assert metrics["value"] == 0.4999 and metrics["predicted"] is False


def test_worker_correlates_results_and_does_not_sort_options(monkeypatch, tmp_path):
    def git_output(command, **kwargs):
        return LOCAL_MANIFEST["engine_commit"] if command[1] == "rev-parse" else ""

    monkeypatch.setattr("serve_local_decisions.subprocess.check_output", git_output)
    monkeypatch.setattr("serve_local_decisions.verify", lambda *args: True)
    app = create_app(tmp_path, tmp_path, timeout=1)
    worker = app.extensions["decision_worker"]
    payload = {
        "model": "laya",
        "state": "A ticket",
        "questions": {"q": {"type": "choice", "criteria": {"z": "last", "a": "first"}}},
    }
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(worker.submit, payload)
        queued = app.test_client().get("/worker/next").get_json()
        assert list(queued["questions"]["q"]["criteria"]) == ["z", "a"]
        assert worker.finish("unrelated", {"answers": {}}) is False
        assert worker.finish(queued["id"], {"answers": {"q": "z"}}) is True
        assert future.result() == ({"answers": {"q": "z"}}, 200)


def test_expired_job_is_not_accepted_later():
    worker = WorkerQueue({}, timeout=0.001)
    response, status = worker.submit({"model": "laya"})
    identifier = worker.pending.get_nowait()
    assert status == 504 and "timed out" in response["error"]
    assert worker.finish(identifier, {"answers": {}}) is False


def test_locally_built_pack_is_verified_before_use(tmp_path, monkeypatch):
    import hashlib
    import subprocess

    import download_decision_models as downloader

    content = b"verified local decision pack"
    spec = {
        "pack": len(content),
        "packSha256": hashlib.sha256(content).hexdigest(),
        "build": {},
    }
    calls = []

    def build(command, check):
        calls.append(command)
        assert check
        (tmp_path / "semif-qwen3.5-9b-q8.kevala").write_bytes(content)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(downloader.subprocess, "run", build)
    path = downloader.download("semif-qwen3.5-9b", spec, tmp_path)
    assert path.read_bytes() == content
    assert len(calls) == 1
    downloader.download("semif-qwen3.5-9b", spec, tmp_path)
    assert len(calls) == 1


def test_locally_built_pack_with_wrong_checksum_is_rejected(tmp_path, monkeypatch):
    import hashlib

    import download_decision_models as downloader

    content = b"expected pack"
    spec = {
        "pack": len(content),
        "packSha256": hashlib.sha256(content).hexdigest(),
        "build": {},
    }

    def build(command, check):
        (tmp_path / "semif-qwen3.5-9b-q8.kevala").write_bytes(b"modified pack")

    monkeypatch.setattr(downloader.subprocess, "run", build)
    with pytest.raises(ValueError, match="built pack size or SHA-256 does not match"):
        downloader.download("semif-qwen3.5-9b", spec, tmp_path)
