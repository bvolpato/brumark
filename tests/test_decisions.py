"""Protect provider translation, probability grading, and resumable execution."""

from collections import Counter
from dataclasses import replace
import json
from types import SimpleNamespace

import pytest

from src.database import BenchmarkDatabase
from src.decisions.adapters import (
    DecisionAdapter,
    DecisionProviderError,
    normalize_answer,
)
from src.decisions.corpus import CORPUS_DIR, load_decision_cases, validate_case
from src.decisions.evaluation import aggregate_results, score_answer
from src.decisions.report import compare_rows, write_comparison
from src.decisions.runner import run_provider, run_rows
from src.results_store import load_results_database


@pytest.fixture
def cases():
    return load_decision_cases()


def response(case, provider, *, selected=None, probabilities=None):
    kind = case.question["type"]
    if kind == "predicate":
        answer = {
            "type": "noul" if provider == "typesafe" else kind,
            "noul" if provider == "typesafe" else "probability": float(case.expected),
        }
    else:
        keys = (
            [option["value"] for option in case.question["choices"]]
            if kind == "choice"
            else [str(i) for i in range(len(case.question["levels"]))]
        )
        selected = str(case.expected) if selected is None else selected
        probabilities = probabilities or {key: float(key == selected) for key in keys}
        answer = {
            "type": kind,
            "confidence": 0.99,
            "probabilities": (
                probabilities
                if provider == "typesafe"
                else [
                    {"value": key if kind == "choice" else int(key), "probability": p}
                    for key, p in probabilities.items()
                ]
            ),
        }
        answer["choice" if kind == "choice" else "score"] = (
            selected
            if kind == "choice"
            else sum(int(key) * p for key, p in probabilities.items())
        )
    if provider == "openai":
        answer["name"] = case.id
    return {
        "model": "jev-1.13.0" if provider == "typesafe" else "gpt-6-luna",
        "answers": {case.id: answer} if provider == "typesafe" else [answer],
        "usage": {"input_tokens": 100, "output_tokens": 10},
    }


def test_frozen_corpus_has_typed_labels_and_excludes_expected_from_requests(cases):
    assert len(cases) == 211
    assert Counter(case.question["type"] for case in cases) == {
        "choice": 107,
        "predicate": 68,
        "score": 36,
    }
    assert Counter(
        case.expected for case in cases if case.question["type"] == "predicate"
    ) == {True: 32, False: 36}
    for case in cases:
        assert set(case.request()) == {"state", "question"}


def test_jevbench_import_preserves_every_public_hard_case(cases):
    import_path = CORPUS_DIR.parents[1] / "reports/decisions_v1_import/hard.jsonl"
    if not import_path.exists():
        pytest.skip("Optional upstream JevBench import file not present")
    upstream = [
        json.loads(line)
        for line in import_path.read_text().splitlines()
    ]
    imported = cases[100:]
    assert len(upstream) == len(imported) == 111
    for source, case in zip(upstream, imported):
        assert case.source["id"] == source["id"]
        assert case.state == source["state"]
        assert case.rationale == source["provenance"]["rationale"]
        kind = source["question"]["type"]
        if kind == "noul":
            assert case.expected == (source["expected"] == "yes")
            for criterion in source["question"]["criteria"].values():
                assert criterion in case.question["instructions"]
        elif kind == "choice":
            assert [item["value"] for item in case.question["choices"]] == source[
                "labels"
            ]
            assert [item["description"] for item in case.question["choices"]] == [
                source["question"]["criteria"][key] for key in source["labels"]
            ]
            assert case.expected == source["expected"]
        else:
            assert [item["description"] for item in case.question["levels"]] == source[
                "question"
            ]["criteria"]
            assert case.expected == source["expected"]
        if gold := source["provenance"].get("gold_probs"):
            translated = {
                ("true" if key == "yes" else "false" if key == "no" else key): p
                for key, p in gold.items()
            }
            assert case.expected_probabilities == translated
        else:
            assert case.expected_probabilities is None
    assert sum(case.expected_probabilities is not None for case in imported) == 10


def test_canonical_corpus_loads_without_import_artifacts_or_network(
    tmp_path, monkeypatch
):
    def reject_network(*args, **kwargs):
        pytest.fail("Problem loading must not fetch external data")

    monkeypatch.setattr("requests.sessions.Session.request", reject_network)
    for name in ("cases.json", "cases.sha256"):
        (tmp_path / name).write_bytes((CORPUS_DIR / name).read_bytes())
    assert len(load_decision_cases(tmp_path)) == 211


@pytest.mark.parametrize("kind", ["choice", "predicate"])
def test_forecast_brier_rewards_true_distribution_over_certain_mode(cases, kind):
    case = next(
        case
        for case in cases
        if case.question["type"] == kind and case.expected_probabilities is not None
    )
    target = case.expected_probabilities
    body = response(case, "typesafe", probabilities=target)
    if kind == "predicate":
        body["answers"][case.id]["noul"] = target["true"]
    optimal = normalize_answer(case, body, "typesafe")
    _, calibrated = score_answer(case, optimal)
    _, certain = score_answer(
        case, normalize_answer(case, response(case, "typesafe"), "typesafe")
    )
    assert calibrated["brier"] == pytest.approx(
        (1 - sum(p**2 for p in target.values())) / 2
    )
    assert calibrated["brier_regret"] == pytest.approx(0)
    assert calibrated["brier"] < certain["brier"]
    assert calibrated["log_loss"] < certain["log_loss"]
    assert calibrated["probability_score"] < 1
    assert calibrated["correct"] == certain["correct"] == 1
    assert "expected_probabilities" not in case.request()


@pytest.mark.parametrize(
    "distribution",
    [
        {"false": 0.1, "true": 0.8},
        {"false": -0.1, "true": 1.1},
        {"true": 1},
        {"false": float("nan"), "true": 1},
    ],
)
def test_invalid_forecast_ground_truth_is_rejected(cases, distribution):
    case = next(case for case in cases if case.question["type"] == "predicate")
    with pytest.raises(ValueError, match="ground-truth distribution"):
        validate_case(replace(case, expected_probabilities=distribution))


@pytest.mark.parametrize("kind", ["predicate", "choice", "score"])
def test_native_adapters_share_evidence_and_rubrics_without_labels(cases, kind):
    case = next(case for case in cases if case.question["type"] == kind)
    luna = DecisionAdapter("openai", api_key="test").payload(case)
    jev = DecisionAdapter("typesafe", api_key="test").payload(case)
    assert luna["input"] == jev["state"] == json.dumps(case.state, sort_keys=True)
    assert (
        luna["questions"][0]["instructions"]
        == jev["questions"][case.id]["instructions"]
    )
    assert "expected" not in luna and "expected" not in jev
    translated = jev["questions"][case.id]
    assert translated["type"] == ("noul" if kind == "predicate" else kind)
    if kind == "choice":
        assert translated["criteria"] == {
            item["value"]: item["description"] for item in case.question["choices"]
        }
    elif kind == "score":
        assert translated["criteria"] == [
            f"{item['label']}: {item['description']}"
            for item in case.question["levels"]
        ]


@pytest.mark.parametrize("provider", ["typesafe", "openai"])
@pytest.mark.parametrize("kind", ["predicate", "choice", "score"])
def test_native_answers_grade_perfect_labels_and_probabilities(cases, provider, kind):
    case = next(case for case in cases if case.question["type"] == kind)
    answer = normalize_answer(case, response(case, provider), provider)
    passed, metrics = score_answer(case, answer)
    assert passed and metrics["log_loss"] == 0
    assert metrics.get("brier", metrics.get("rps")) == 0
    assert answer.cost > 0


@pytest.mark.parametrize(
    "distribution",
    [
        {"0": float("nan"), "1": 0, "2": 0, "3": 0},
        {"0": 0.2, "1": 0.2, "2": 0.2, "3": 0.2},
        {"0": 1},
        {"0": -0.1, "1": 1.1, "2": 0, "3": 0},
    ],
)
def test_invalid_distributions_are_not_scored(cases, distribution):
    case = next(case for case in cases if case.question["type"] == "score")
    with pytest.raises(DecisionProviderError):
        normalize_answer(
            case, response(case, "typesafe", probabilities=distribution), "typesafe"
        )


def test_duplicate_probabilities_and_wrong_question_are_rejected(cases):
    case = cases[0]
    body = response(case, "openai")
    body["answers"][0]["probabilities"].append(body["answers"][0]["probabilities"][0])
    with pytest.raises(DecisionProviderError, match="unique"):
        normalize_answer(case, body, "openai")
    body = response(case, "openai")
    body["answers"][0]["name"] = "other"
    with pytest.raises(DecisionProviderError, match="requested question"):
        normalize_answer(case, body, "openai")


def test_score_accuracy_uses_mode_not_rounded_mean(cases):
    case = replace(four_level_case(cases), expected=2)
    distribution = {"0": 0.4, "1": 0, "2": 0.6, "3": 0}
    answer = normalize_answer(
        case, response(case, "typesafe", probabilities=distribution), "typesafe"
    )
    assert answer.value == 1.2
    passed, metrics = score_answer(case, answer)
    assert passed and metrics["predicted"] == 2
    assert metrics["normalized_mae"] == pytest.approx(0.8 / 3)
    assert metrics["rps"] == pytest.approx(0.32 / 3)


def test_native_two_decimal_rounding_is_normalized_without_hiding_bad_scores(cases):
    case = four_level_case(cases)
    body = response(
        case, "typesafe", probabilities={"0": 0, "1": 0.01, "2": 0.18, "3": 0.81}
    )
    body["answers"][case.id]["score"] = 2.78
    assert normalize_answer(case, body, "typesafe").value == 2.78
    body["answers"][case.id]["score"] = 2.6
    with pytest.raises(DecisionProviderError, match="weighted"):
        normalize_answer(case, body, "typesafe")
    case = cases[0]
    keys = [item["value"] for item in case.question["choices"]]
    probabilities = {key: 0.99 if key == case.expected else 0 for key in keys}
    answer = normalize_answer(
        case, response(case, "typesafe", probabilities=probabilities), "typesafe"
    )
    assert sum(answer.probabilities.values()) == 1


def test_continue_can_regrade_saved_response_without_another_provider_call(
    cases, tmp_path
):
    case = cases[0]
    raw = response(case, "typesafe")
    calls = []

    def evaluate(item):
        calls.append(item.id)
        raise DecisionProviderError("Old parser rejected rounding", raw=raw)

    adapter = SimpleNamespace(
        model="typesafe/jev-1.13.0",
        provider="typesafe",
        api_model="jev-1.13.0",
        endpoint="test",
        evaluate=evaluate,
    )
    with BenchmarkDatabase() as db:
        run_id = run_provider(
            db, str(tmp_path / "results"), adapter, [case], max_workers=1
        )
        assert db.get_run(run_id)["completed_at"] is None
        run_provider(
            db,
            str(tmp_path / "results"),
            adapter,
            [case],
            continue_run=True,
            max_workers=1,
        )
        assert calls == [case.id]
        assert db.get_run(run_id)["score"] == 100


def test_rate_limit_retry_and_pinned_response_model(cases, monkeypatch):
    case = cases[0]
    ok = SimpleNamespace(
        status_code=200, ok=True, json=lambda: response(case, "openai")
    )
    rejected = SimpleNamespace(status_code=429, headers={"retry-after": "3"})
    pending = iter([rejected, ok])
    monkeypatch.setattr(
        "src.decisions.adapters.requests.post", lambda *args, **kwargs: next(pending)
    )
    delays = []
    monkeypatch.setattr("src.decisions.adapters.time.sleep", delays.append)
    adapter = DecisionAdapter("openai", api_key="test")
    assert adapter.evaluate(case).attempts == 2
    assert delays == [3]
    body = response(case, "openai")
    body["model"] = "another-model"
    monkeypatch.setattr(
        "src.decisions.adapters.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200, ok=True, json=lambda: body
        ),
    )
    with pytest.raises(DecisionProviderError, match="pinned model") as error:
        adapter.evaluate(case)
    assert error.value.raw == body


def test_continue_repairs_errors_preserves_wrong_answers_and_budget(cases, tmp_path):
    selected = cases[:2]
    calls = []
    should_fail = True

    def evaluate(case):
        calls.append(case.id)
        if case == selected[1] and should_fail:
            raise DecisionProviderError("HTTP 503")
        # Deliberately score the first answer wrong. It must survive --continue.
        choice = (
            next(
                item["value"]
                for item in case.question["choices"]
                if item["value"] != case.expected
            )
            if case == selected[0]
            else str(case.expected)
        )
        return normalize_answer(
            case, response(case, "typesafe", selected=choice), "typesafe", elapsed=0.1
        )

    adapter = SimpleNamespace(
        model="typesafe/jev-1.13.0",
        provider="typesafe",
        api_model="jev-1.13.0",
        endpoint="test",
        evaluate=evaluate,
    )
    snapshots = str(tmp_path / "results")
    with BenchmarkDatabase() as db:
        run_id = run_provider(db, snapshots, adapter, selected, max_workers=1)
        assert db.get_run(run_id)["completed_at"] is None
        first_row = db.get_active_result_map(run_id)[selected[0].name]["response"]
        should_fail = False
        run_provider(db, snapshots, adapter, selected, continue_run=True, max_workers=1)
        assert Counter(calls) == {selected[0].id: 1, selected[1].id: 2}
        run = db.get_run(run_id)
        assert run["completed_at"] is not None and run["score"] == 50
        assert json.loads(run["metadata"])["benchmark_policy"]["fresh_runs"] == 1
        assert (
            db.get_active_result_map(run_id)[selected[0].name]["response"] == first_row
        )
        with pytest.raises(ValueError, match="frozen"):
            run_provider(
                db,
                snapshots,
                adapter,
                [replace(selected[0], expected="changed"), selected[1]],
                continue_run=True,
            )
    with load_results_database(snapshots) as db:
        restored = db.get_latest_run_for_model(adapter.model, "decisions_v1")
        assert restored["total_input_tokens"] == 200
        assert restored["total_output_tokens"] == 20
        assert len(run_rows(db, restored["id"])) == 2


def test_pairing_requires_valid_same_case_hash():
    def row(identifier, correct, digest="a"):
        return {
            "id": identifier,
            "content_hash": digest,
            "group": "shared",
            "metrics": {"correct": correct},
        }

    paired = compare_rows(
        [row("1", 1), row("2", 1), row("3", 0)],
        [row("1", 0), row("2", 1, "changed"), {**row("3", 1), "metrics": None}],
    )
    assert paired["paired_valid"] == 1
    assert paired["source_groups"] == 1
    assert paired["left_only_correct"] == 1
    assert paired["group_bootstrap_95_interval"] == [-1, -1]


def test_report_excludes_runs_from_another_frozen_corpus(cases, tmp_path):
    with BenchmarkDatabase() as db:
        db.create_run(
            "typesafe/jev-1.13.0",
            json.dumps(
                {"benchmark_suite": "decisions_v1", "decision_corpus_sha256": "old"}
            ),
        )
        report = write_comparison(db, cases, str(tmp_path / "report"))
    assert report["models"] == {}
    assert report["paired"]["paired_valid"] == 0
    assert "typesafe/jev-1.13.0" in report["excluded_model_runs"]


def four_level_case(cases):
    case = next(case for case in cases if case.question["type"] == "score")
    return replace(
        case,
        question={**case.question, "levels": case.question["levels"][:4]},
        expected=2,
    )


@pytest.mark.parametrize(
    "expected,probability,correct,loss",
    [
        (True, 0.51, True, 0.2401),
        (True, 0.99, True, 0.0001),
        (False, 0.51, False, 0.2601),
        (False, 0.99, False, 0.9801),
    ],
)
def test_brier_scores_probability_quality_separately_from_accuracy(
    cases, expected, probability, correct, loss
):
    case = replace(
        next(case for case in cases if case.question["type"] == "predicate"),
        expected=expected,
    )
    raw = response(case, "openai")
    raw["answers"][0]["probability"] = probability
    passed, metrics = score_answer(case, normalize_answer(case, raw, "openai"))
    assert passed is correct
    assert metrics["brier"] == pytest.approx(loss)
    assert metrics["probability_score"] == pytest.approx(1 - loss)
    assert metrics["decision_score"] == pytest.approx(0.5 * (int(correct) + 1 - loss))


def test_score_brier_and_ordinal_rps_have_distinct_meanings(cases):
    case = replace(four_level_case(cases), expected=0)
    metrics = []
    for selected in ["1", "3"]:
        answer = normalize_answer(
            case, response(case, "typesafe", selected=selected), "typesafe"
        )
        metrics.append(score_answer(case, answer)[1])
    assert [item["brier"] for item in metrics] == [1, 1]
    assert metrics[0]["rps"] < metrics[1]["rps"]


def test_uniform_class_distribution_has_unscaled_brier_and_failures_have_zero_credit(
    cases,
):
    case = four_level_case(cases)
    answer = normalize_answer(
        case,
        response(case, "typesafe", probabilities={str(i): 0.25 for i in range(4)}),
        "typesafe",
    )
    _, metrics = score_answer(case, answer)
    assert metrics["brier"] == pytest.approx(0.375)
    assert metrics["probability_score"] == pytest.approx(0.625)
    rows = [
        dict(type="score", category="test", elapsed=1, metrics=metrics),
        dict(type="score", category="test", elapsed=1, metrics=None),
    ]
    summary = aggregate_results(rows)
    assert summary["brier"] == pytest.approx(0.375)
    assert summary["probability_score"] == pytest.approx(0.3125)
    assert summary["decision_score"] == pytest.approx(
        0.5 * (summary["accuracy"] + summary["probability_score"])
    )
    assert summary["by_type"]["score"]["decision_score"] == pytest.approx(
        summary["decision_score"]
    )
    assert summary["valid"] == 1


def test_hard_oracles_handle_retry_boundaries_and_transaction_visibility():
    from scripts.build_decisions_hard_v1 import (
        logical_error_counts,
        plan_valid,
        simulate_reservations,
    )

    rows = [
        ("r", 1, 100, "customer", None, 10),
        ("r", 2, 120, "customer", 200, 10),
        ("s", 1, 119, "internal", 500, 10),
        ("t", 1, 110, "customer", 429, 10),
    ]
    assert logical_error_counts(rows) == (2, 1)
    assert plan_valid(
        ["expand", "write", "read"],
        {"expand": [], "write": ["expand"], "read": ["write"]},
    )
    assert not plan_valid(
        ["expand", "read", "write"],
        {"expand": [], "write": ["expand"], "read": ["write"]},
    )
    proposals = {"A": 6, "B": 6}
    parallel = [
        ("read_and_reserve", "A"),
        ("read_and_reserve", "B"),
        ("commit", "A"),
        ("commit", "B"),
    ]
    serial = [
        ("read_and_reserve", "A"),
        ("commit", "A"),
        ("read_and_reserve", "B"),
        ("commit", "B"),
    ]
    assert simulate_reservations(10, 0, proposals, parallel)[0] == 12
    assert simulate_reservations(10, 0, proposals, serial)[0] == 6


def test_report_retains_incomplete_run_without_inventing_probability_loss(
    cases, tmp_path
):
    def fail(case):
        raise DecisionProviderError("Provider unavailable")

    adapter = SimpleNamespace(
        model="typesafe/jev-1.13.0",
        provider="typesafe",
        api_model="jev-1.13.0",
        endpoint="test",
        evaluate=fail,
    )
    with BenchmarkDatabase() as db:
        run_provider(db, str(tmp_path / "results"), adapter, cases[:1], max_workers=1)
        report = write_comparison(db, cases[:1], str(tmp_path / "reports"))
    summary = report["models"][adapter.model]
    assert summary["brier"] is None
    assert summary["probability_score"] == 0
    assert summary["decision_score"] == 0
    assert summary["status"] == "incomplete"
    assert report["paired"]["paired_valid"] == 0
