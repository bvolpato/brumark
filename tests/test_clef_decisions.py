"""Protect Clef identity pinning, local payloads, and rounded forecasts."""

import json
import sys
from dataclasses import replace
from types import SimpleNamespace

import pytest

import run_decisions
from src.database import BenchmarkDatabase
from src.decisions.adapters import DecisionProviderError, normalize_answer
from src.decisions.clef import (
    CLEF_MODELS,
    CloudflareWorkersAIDecisionAdapter,
    ClefDecisionAdapter,
)
from src.decisions.corpus import load_decision_cases
from src.decisions.evaluation import score_answer
from src.decisions.runner import evaluate_case, run_provider

REVISION = "a" * 40
ACCOUNT_ID = "0123456789abcdef0123456789abcdef"
API_TOKEN = "test-cloudflare-secret"


@pytest.fixture
def cases():
    corpus = load_decision_cases()
    return {
        "choice": next(case for case in corpus if case.question["type"] == "choice"),
        "predicate": next(
            case for case in corpus if case.question["type"] == "predicate"
        ),
        "score": next(
            case
            for case in corpus
            if case.question["type"] == "score" and len(case.question["levels"]) == 4
        ),
    }


def health(**overrides):
    return {
        "status": "ok",
        "model": CLEF_MODELS["clef-flash"],
        "revision": REVISION,
        "quantization": "nf4",
        "max_length": 4096,
        "gpu": {"name": "NVIDIA GPU"},
        "runtime": {"backend": "transformers"},
        **overrides,
    }


def provider_body(case, probabilities=None, *, noul=0.1234):
    kind = case.question["type"]
    answer = {"type": "noul" if kind == "predicate" else kind}
    if kind == "predicate":
        answer["noul"] = noul
    else:
        if probabilities is None:
            keys = (
                [item["value"] for item in case.question["choices"]]
                if kind == "choice"
                else [str(index) for index in range(len(case.question["levels"]))]
            )
            selected = str(case.expected)
            probabilities = {key: float(key == selected) for key in keys}
        answer["probabilities"] = probabilities
        if kind == "choice":
            answer["choice"] = max(probabilities, key=probabilities.get)
        else:
            answer["score"] = sum(
                int(key) * probability for key, probability in probabilities.items()
            )
    return {
        "model": CLEF_MODELS["clef-flash"],
        "answers": {case.id: answer},
        "inference": {
            "revision": REVISION,
            "quantization": "nf4",
            "input_truncated": False,
        },
        "usage": {},
    }


def hosted_body(case, model="clef-flash", probabilities=None):
    body = provider_body(case, probabilities)
    body.pop("inference")
    body["model"] = model
    body["usage"] = {"input_tokens": 346, "output_tokens": 0}
    body["cloudflare_response"] = {
        "success": True,
        "errors": [],
        "messages": [],
    }
    return body


def hosted_envelope(case, model="clef-flash", probabilities=None):
    body = hosted_body(case, model, probabilities)
    provenance = body.pop("cloudflare_response")
    return {
        "result": body,
        "success": provenance["success"],
        "errors": provenance["errors"],
        "messages": provenance["messages"],
    }


def test_clef_accepts_bounded_four_decimal_probabilities_and_checks_score_mean(cases):
    case = cases["score"]
    probabilities = {"0": 0.0, "1": 0.0, "2": 0.3333, "3": 0.6666}
    body = provider_body(case, probabilities)
    answer = normalize_answer(case, body, "cloudflare")
    _, metrics = score_answer(case, answer)

    assert sum(answer.probabilities.values()) == pytest.approx(1)
    assert answer.value == pytest.approx(2.6664)
    assert metrics["normalized_mae"] == pytest.approx(abs(2.6664 - case.expected) / 3)
    assert body["answers"][case.id]["probabilities"] == probabilities
    assert answer.cost == 0
    assert "unmeasured" in answer.pricing_basis

    bad_body = provider_body(case, {"0": 0.0, "1": 0.0, "2": 0.3333, "3": 0.6664})
    with pytest.raises(DecisionProviderError, match="sum to one"):
        normalize_answer(case, bad_body, "cloudflare")

    body = provider_body(case, probabilities)
    body["answers"][case.id]["score"] = 2.5
    with pytest.raises(DecisionProviderError, match="weighted level index"):
        normalize_answer(case, body, "cloudflare")


def test_four_decimal_distribution_tolerance_does_not_apply_to_other_providers(cases):
    case = cases["score"]
    body = provider_body(case, {"0": 0.0, "1": 0.0, "2": 0.3333, "3": 0.6666})

    with pytest.raises(DecisionProviderError, match="sum to one"):
        normalize_answer(case, body, "typesafe")


def test_clef_normalizes_rounded_choice_and_noul_outputs(cases):
    choice = cases["choice"]
    choice_probabilities = {
        item["value"]: (0.9999 if item["value"] == choice.expected else 0.0)
        for item in choice.question["choices"]
    }
    choice_answer = normalize_answer(
        choice, provider_body(choice, choice_probabilities), "cloudflare"
    )
    predicate = cases["predicate"]
    predicate_answer = normalize_answer(
        predicate, provider_body(predicate, noul=0.1234), "cloudflare"
    )

    assert sum(choice_answer.probabilities.values()) == pytest.approx(1)
    assert choice_answer.value == choice.expected
    assert predicate_answer.probabilities["true"] == pytest.approx(0.1234)


def test_clef_health_pins_identity_and_payload_uses_native_systemone(
    monkeypatch, cases
):
    get_calls = []
    post_calls = []

    def get(url, **kwargs):
        get_calls.append((url, kwargs))
        return SimpleNamespace(ok=True, json=lambda: health())

    monkeypatch.setattr("src.decisions.clef.requests.get", get)
    body = provider_body(cases["choice"])

    def post(url, **kwargs):
        post_calls.append((url, kwargs))
        return SimpleNamespace(ok=True, json=lambda: body)

    monkeypatch.setattr("src.decisions.clef.requests.post", post)
    adapter = ClefDecisionAdapter("clef-flash", REVISION)
    case = cases["choice"]
    payload = adapter.payload(case)

    assert adapter.model == "cloudflare/clef-flash:nf4"
    assert adapter.api_model == "Cloudflare/clef-flash"
    assert payload["model"] == adapter.api_model
    assert isinstance(payload["state"], str)
    assert payload["state"] == json.dumps(case.state, sort_keys=True)
    assert set(payload["questions"]) == {case.id}
    assert "expected" not in json.dumps(payload)
    assert get_calls == [("http://127.0.0.1:8768/health", {"timeout": 10})]
    answer = adapter.evaluate(case)
    assert answer.value == case.expected
    assert answer.cost == 0
    assert post_calls == [
        (
            "http://127.0.0.1:8768/v1/systemone",
            {"json": payload, "timeout": 60},
        )
    ]
    assert adapter.run_settings["local_inference"]["revision"] == REVISION
    assert adapter.run_settings["local_inference"]["quantization"] == "nf4"
    assert adapter.run_settings["local_inference"]["gpu"] == {"name": "NVIDIA GPU"}
    assert adapter.estimate_cost({})[0] == 0
    assert "placeholder, not a price" in adapter.estimate_cost({})[1]

    body["inference"]["revision"] = "b" * 40
    with pytest.raises(DecisionProviderError, match="inference identity"):
        adapter.evaluate(case)


def test_bf16_uses_bare_stored_model_name(monkeypatch):
    monkeypatch.setattr(
        "src.decisions.clef.requests.get",
        lambda *args, **kwargs: SimpleNamespace(
            ok=True,
            json=lambda: health(model=CLEF_MODELS["clef"], quantization="bf16"),
        ),
    )
    adapter = ClefDecisionAdapter("clef", REVISION, quantization="bf16")

    assert adapter.model == "cloudflare/clef:bf16"
    assert adapter.api_model == "Cloudflare/clef"


def test_hosted_cloudflare_payload_unwraps_native_response_and_estimates_input_cost(
    monkeypatch, cases
):
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    post_calls = []
    case = cases["choice"]
    envelope = hosted_envelope(case)

    def post(url, **kwargs):
        post_calls.append((url, kwargs))
        return SimpleNamespace(
            ok=True,
            status_code=200,
            headers={},
            json=lambda: envelope,
        )

    monkeypatch.setattr("src.decisions.clef.requests.post", post)
    adapter = CloudflareWorkersAIDecisionAdapter(
        "clef-flash", api_token=API_TOKEN, account_id=ACCOUNT_ID
    )
    payload = adapter.payload(case)
    answer = adapter.evaluate(case)

    assert adapter.model == "cloudflare/clef-flash"
    assert adapter.api_model == "@cf/cloudflare/clef-flash"
    assert adapter.response_model == "clef-flash"
    assert payload["model"] == "clef-flash"
    assert isinstance(payload["state"], str)
    assert set(payload["questions"]) == {case.id}
    assert post_calls == [
        (
            f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/@cf/cloudflare/clef-flash",
            {
                "json": payload,
                "headers": {
                    "Authorization": f"Bearer {API_TOKEN}",
                    "Content-Type": "application/json",
                },
                "timeout": 60,
            },
        )
    ]
    assert answer.value == case.expected
    assert answer.raw["model"] == "clef-flash"
    assert answer.raw["cloudflare_response"]["success"] is True
    assert answer.cost == pytest.approx(346 * 0.038 / 1_000_000)
    assert "$0.038/M" in answer.pricing_basis
    assert ACCOUNT_ID not in json.dumps(adapter.run_settings)
    assert API_TOKEN not in json.dumps(adapter.run_settings)

    wrong_model = hosted_body(case, "clef")
    with pytest.raises(DecisionProviderError, match="requested Cloudflare alias"):
        adapter.normalize(case, wrong_model)


def test_hosted_cloudflare_accepts_rounded_probabilities_and_checks_mean(cases):
    case = cases["score"]
    probabilities = {"0": 0.0043, "1": 0.0047, "2": 0.0292, "3": 0.9618}
    adapter = CloudflareWorkersAIDecisionAdapter(
        "clef", api_token=API_TOKEN, account_id=ACCOUNT_ID
    )
    body = hosted_body(case, "clef", probabilities)
    body["answers"][case.id]["score"] = 2.9484
    answer = adapter.normalize(case, body)
    _, metrics = score_answer(case, answer)

    assert answer.value == pytest.approx(2.9484)
    assert sum(answer.probabilities.values()) == pytest.approx(1)
    assert metrics["normalized_mae"] == pytest.approx(abs(2.9484 - case.expected) / 3)
    assert answer.cost == pytest.approx(346 * 0.24 / 1_000_000)

    bad = hosted_body(case, "clef", {"0": 0.0043, "1": 0.0047, "2": 0.0292, "3": 0.96})
    with pytest.raises(DecisionProviderError, match="sum to one"):
        adapter.normalize(case, bad)
    bad = hosted_body(case, "clef", probabilities)
    bad["answers"][case.id]["score"] = 2.5
    with pytest.raises(DecisionProviderError, match="weighted level index"):
        adapter.normalize(case, bad)


def test_cloudflare_env_file_is_plain_data_and_not_persisted(tmp_path, monkeypatch):
    marker = tmp_path / "should-not-exist"
    env_file = tmp_path / "cloudflare.env"
    token_expression = f"$(touch {marker})"
    env_file.write_text(
        f'CLOUDFLARE_API_TOKEN="{token_expression}"\n'
        f"CLOUDFLARE_ACCOUNT_ID={ACCOUNT_ID}\n"
        "UNUSED=value\n"
    )
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)

    adapter = CloudflareWorkersAIDecisionAdapter("clef", env_file=env_file)

    assert adapter.api_token == token_expression
    assert not marker.exists()
    assert token_expression not in json.dumps(adapter.run_settings)
    assert ACCOUNT_ID not in json.dumps(adapter.run_settings)


def test_cloudflare_free_quota_error_stops_without_retry_or_token_leak(
    monkeypatch, cases
):
    case = cases["choice"]
    calls = []
    quota = {
        "success": False,
        "result": None,
        "errors": [{"code": 3036, "message": f"daily quota rejected {API_TOKEN}"}],
        "messages": [],
    }

    def post(*args, **kwargs):
        calls.append(args)
        return SimpleNamespace(
            ok=False,
            status_code=429,
            headers={},
            json=lambda: quota,
        )

    monkeypatch.setattr("src.decisions.clef.requests.post", post)
    adapter = CloudflareWorkersAIDecisionAdapter(
        "clef", api_token=API_TOKEN, account_id=ACCOUNT_ID
    )

    with pytest.raises(DecisionProviderError, match="code 3036") as error:
        adapter.evaluate(case)

    assert len(calls) == 1
    assert API_TOKEN not in str(error.value)
    assert API_TOKEN not in json.dumps(error.value.raw)


def test_cloudflare_payload_size_guard_runs_before_request(monkeypatch, cases):
    case = replace(cases["choice"], state="x" * 24_000)
    calls = []
    monkeypatch.setattr(
        "src.decisions.clef.requests.post",
        lambda *args, **kwargs: calls.append(args),
    )
    adapter = CloudflareWorkersAIDecisionAdapter(
        "clef-flash", api_token=API_TOKEN, account_id=ACCOUNT_ID
    )

    with pytest.raises(DecisionProviderError, match="23,552-byte payload limit"):
        adapter.evaluate(case)

    assert calls == []


def test_hosted_continuation_rejects_changed_account_before_metadata_mutation(
    monkeypatch, tmp_path, cases
):
    case = cases["choice"]
    post_calls = []

    def post(*args, **kwargs):
        post_calls.append(args)
        return SimpleNamespace(
            ok=True,
            status_code=200,
            headers={},
            json=lambda: hosted_envelope(case),
        )

    monkeypatch.setattr("src.decisions.clef.requests.post", post)
    first = CloudflareWorkersAIDecisionAdapter(
        "clef-flash", api_token=API_TOKEN, account_id=ACCOUNT_ID
    )
    snapshots = str(tmp_path / "results")

    with BenchmarkDatabase() as db:
        run_id = run_provider(db, snapshots, first, [case], max_workers=1)
        before = db.get_run(run_id)
        before_results = db.get_active_result_map(run_id)
        replacement_account = "fedcba9876543210fedcba9876543210"
        repinned = CloudflareWorkersAIDecisionAdapter(
            "clef-flash", api_token=API_TOKEN, account_id=replacement_account
        )
        with pytest.raises(ValueError, match="account_fingerprint_sha256"):
            run_provider(
                db,
                snapshots,
                repinned,
                [case],
                continue_run=True,
                max_workers=1,
            )

        after = db.get_run(run_id)
        assert after["metadata"] == before["metadata"]
        assert db.get_active_result_map(run_id) == before_results
    assert len(post_calls) == 1


def test_cli_cloudflare_provider_does_not_require_local_revision(monkeypatch, tmp_path):
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", API_TOKEN)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", ACCOUNT_ID)
    monkeypatch.setattr(run_decisions, "load_decision_cases", lambda: [object()])
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_decisions.py",
            "--provider",
            "cloudflare",
            "--clef-model",
            "clef",
            "--results-dir",
            str(tmp_path / "results"),
            "--max-workers",
            "1",
        ],
    )
    adapters = []
    monkeypatch.setattr(
        run_decisions,
        "run_provider",
        lambda db, results_dir, adapter, cases, **kwargs: adapters.append(adapter),
    )
    monkeypatch.setattr(
        run_decisions,
        "write_report",
        lambda args, cases: {"models": {"cloudflare/clef": {"status": "complete"}}},
    )

    run_decisions.main()

    assert len(adapters) == 1
    assert isinstance(adapters[0], CloudflareWorkersAIDecisionAdapter)
    assert adapters[0].model == "cloudflare/clef"
    assert adapters[0].response_model == "clef"


def test_revision_mismatch_stops_before_fresh_run_reservation(monkeypatch, tmp_path):
    results_dir = tmp_path / "benchmark_results"
    monkeypatch.setattr(
        "src.decisions.clef.requests.get",
        lambda *args, **kwargs: SimpleNamespace(
            ok=True, json=lambda: health(revision="b" * 40)
        ),
    )
    monkeypatch.setattr(run_decisions, "load_decision_cases", lambda: [object()])
    run_calls = []
    monkeypatch.setattr(
        run_decisions, "run_provider", lambda *args, **kwargs: run_calls.append(args)
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_decisions.py",
            "--provider",
            "clef",
            "--clef-revision",
            REVISION,
            "--results-dir",
            str(results_dir),
        ],
    )

    with pytest.raises(ValueError, match="revision does not match"):
        run_decisions.main()

    assert run_calls == []
    assert not results_dir.exists()


def test_continue_rejects_clef_revision_change_before_metadata_mutation(
    monkeypatch, tmp_path, cases
):
    case = cases["choice"]
    live_revision = [REVISION]
    monkeypatch.setattr(
        "src.decisions.clef.requests.get",
        lambda *args, **kwargs: SimpleNamespace(
            ok=True, json=lambda: health(revision=live_revision[0])
        ),
    )
    post_calls = []

    def post(*args, **kwargs):
        post_calls.append(args)
        return SimpleNamespace(ok=True, json=lambda: provider_body(case))

    monkeypatch.setattr("src.decisions.clef.requests.post", post)
    first = ClefDecisionAdapter("clef-flash", REVISION)
    snapshots = str(tmp_path / "results")

    with BenchmarkDatabase() as db:
        run_id = run_provider(db, snapshots, first, [case], max_workers=1)
        before = db.get_run(run_id)
        before_results = db.get_active_result_map(run_id)
        assert json.loads(before["metadata"])["benchmark_policy"]["fresh_runs"] == 1

        live_revision[0] = "b" * 40
        repinned = ClefDecisionAdapter("clef-flash", live_revision[0])
        with pytest.raises(ValueError, match="saved revision"):
            run_provider(
                db,
                snapshots,
                repinned,
                [case],
                continue_run=True,
                max_workers=1,
            )

        after = db.get_run(run_id)
        assert after["metadata"] == before["metadata"]
        assert db.get_active_result_map(run_id) == before_results
        assert json.loads(after["metadata"])["benchmark_policy"]["fresh_runs"] == 1
    assert len(post_calls) == 1


def test_retained_clef_answer_with_wrong_inference_identity_is_recomputed(
    monkeypatch, cases
):
    case = cases["choice"]
    monkeypatch.setattr(
        "src.decisions.clef.requests.get",
        lambda *args, **kwargs: SimpleNamespace(ok=True, json=lambda: health()),
    )
    current = provider_body(case)
    post_calls = []

    def post(*args, **kwargs):
        post_calls.append(args)
        return SimpleNamespace(ok=True, json=lambda: current)

    monkeypatch.setattr("src.decisions.clef.requests.post", post)
    adapter = ClefDecisionAdapter("clef-flash", REVISION)
    stale = provider_body(case)
    stale["inference"]["revision"] = "b" * 40
    retained = {
        "metadata": json.dumps({"provider_response": stale, "attempts": 1}),
        "execution_time": 0.1,
    }

    result = evaluate_case(adapter, case, retained)

    assert len(post_calls) == 1
    assert result[0] == current
    assert result[3] is None
