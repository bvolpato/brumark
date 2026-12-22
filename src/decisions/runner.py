"""Run native decision requests and preserve canonical, resumable snapshots."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import time

import requests

from src.benchmark_policy import build_run_metadata, fresh_run_count
from src.benchmark_suite import SUITES
from src.results_store import export_results
from .adapters import DecisionProviderError, estimate_cost, normalize_answer
from .corpus import SUITE
from .evaluation import (
    DECISION_SCORE_FORMULA,
    aggregate_results,
    decision_score,
    score_answer,
)


def corpus_digest(cases):
    return hashlib.sha256(
        "\n".join(case.content_hash for case in cases).encode()
    ).hexdigest()


def run_rows(db, run_id):
    rows = []
    for row in db.get_active_run_results(run_id):
        metadata = json.loads(row["metadata"])
        rows.append(
            {
                "id": metadata["decision_id"],
                "name": row["problem_name"],
                "type": metadata["decision_type"],
                "category": row["category"],
                "origin": metadata["source"].get("origin", "brumark"),
                "group": metadata["source_group"],
                "content_hash": metadata["problem_content_hash"],
                "metrics": metadata.get("decision_metrics"),
                "elapsed": row["execution_time"],
                "cost": row["cost"],
                "error": row["error_message"],
                "usage": metadata.get("provider_response", {}).get("usage", {}),
            }
        )
    return rows


def evaluate_case(adapter, case, retained=None):
    started = time.perf_counter()
    try:
        answer = None
        if retained:
            metadata = json.loads(retained["metadata"])
            raw = metadata.get("provider_response")
            if raw and raw.get("model") == getattr(
                adapter, "response_model", adapter.api_model
            ):
                try:
                    answer = getattr(adapter, "normalize", normalize_answer)(
                        case,
                        raw,
                        adapter.provider,
                        retained["execution_time"],
                        metadata["attempts"],
                    )
                except (DecisionProviderError, KeyError, TypeError, IndexError):
                    pass
        answer = answer or adapter.evaluate(case)
        passed, metrics = score_answer(case, answer)
        return (
            answer.raw,
            passed,
            metrics,
            None,
            answer.elapsed,
            answer.attempts,
            answer.cost,
            answer.pricing_basis,
        )
    except (DecisionProviderError, requests.RequestException) as error:
        raw = getattr(error, "raw", None) or {}
        cost, basis = (
            adapter.estimate_cost(raw)
            if hasattr(adapter, "estimate_cost")
            else estimate_cost(raw, adapter.provider)
        )
        return (
            raw,
            False,
            None,
            str(error),
            time.perf_counter() - started,
            getattr(error, "attempts", 1),
            cost,
            basis,
        )


def run_provider(db, results_dir, adapter, cases, *, continue_run=False, max_workers=4):
    """Call each unscored case once. A scored wrong answer is never a repair."""
    if not cases or not 1 <= max_workers <= 16:
        raise ValueError("Use a nonempty corpus and 1 to 16 workers")
    digest = corpus_digest(cases)
    existing = db.get_latest_run_for_model(adapter.model, SUITE)
    previous_metadata = json.loads(existing["metadata"] or "{}") if existing else {}
    if continue_run and not existing:
        raise ValueError("No existing Decisions V1 run to continue")
    if continue_run and previous_metadata.get("decision_corpus_sha256") != digest:
        raise ValueError(
            "The frozen decision corpus changed. Use a new corpus revision."
        )
    if continue_run and existing:
        validate_continuation = getattr(adapter, "validate_continuation", None)
        if validate_continuation:
            validate_continuation(previous_metadata)
    floor = max(
        (
            fresh_run_count(row["metadata"])
            for suite in SUITES
            if (row := db.get_latest_run_for_model(adapter.model, suite)) is not None
        ),
        default=0,
    )
    settings = {
        "benchmark_suite": SUITE,
        "decision_corpus_sha256": digest,
        "decision_provider": adapter.provider,
        "api_model": adapter.api_model,
        "endpoint": adapter.endpoint,
        "max_workers": max_workers,
        "question_batch_size": 1,
        "grading": "fixed_ground_truth_with_expected_brier_for_known_distributions",
        "primary_metric": "decision_score",
        "score_formula": DECISION_SCORE_FORMULA,
        "stored_score": "New results use score_formula. Legacy results retain 1 - normalized categorical Brier loss.",
        "decision_status": "incomplete",
        "decision_summary": {},
        **getattr(adapter, "run_settings", {}),
    }
    metadata = build_run_metadata(
        existing["metadata"] if existing else None,
        settings,
        consume_fresh_run=not continue_run,
        fresh_run_count_floor=floor,
    )
    run_id = (
        existing["id"]
        if existing
        else db.create_run(adapter.model, metadata, suite=SUITE)
    )
    if continue_run:
        db.update_run_metadata(run_id, metadata)
    else:
        db.reset_run_for_fresh_execution(
            run_id, metadata, "Fresh decision benchmark execution"
        )
    current = db.get_active_result_map(run_id)
    pending = [
        case
        for case in cases
        if case.name not in current
        or json.loads(current[case.name]["metadata"] or "{}").get("decision_metrics")
        is None
    ]
    db.recompute_run(run_id, completed=False)
    # Reserve the fresh-run slot durably before the first provider request.
    export_results(db, results_dir)
    print(f"{adapter.model}: {len(pending)} pending cases", flush=True)
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(evaluate_case, adapter, case, current.get(case.name)): case
                for case in pending
            }
            for index, future in enumerate(as_completed(futures), 1):
                case = futures[future]
                raw, passed, metrics, error, elapsed, attempts, cost, basis = (
                    future.result()
                )
                usage = raw.get("usage", {})
                input_tokens, output_tokens = (
                    usage.get("input_tokens", 0),
                    usage.get("output_tokens", 0),
                )
                details = usage.get("input_tokens_details", {})
                result_metadata = {
                    "decision_id": case.id,
                    "decision_type": case.question["type"],
                    "source_group": case.group,
                    "source": case.source,
                    "problem_content_hash": case.content_hash,
                    "decision_metrics": metrics,
                    "score_formula": DECISION_SCORE_FORMULA.removeprefix("100 * "),
                    "provider_response": raw,
                    "attempts": attempts,
                    "pricing_basis": basis,
                    "rationale": case.rationale,
                    "error_kind": "provider" if error else None,
                }
                if case.name in current:
                    db.invalidate_results(
                        run_id, case.name, "Repair an unscored provider failure"
                    )
                db.save_result(
                    run_id,
                    case.name,
                    "decision",
                    case.category,
                    json.dumps(case.request(), sort_keys=True),
                    json.dumps(raw) if raw else None,
                    json.dumps(case.expected),
                    passed,
                    score=decision_score(metrics),
                    error_message=error,
                    execution_time=elapsed,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    prompt_tokens=input_tokens,
                    completion_tokens=output_tokens,
                    cached_input_tokens=details.get("cached_tokens", 0),
                    total_tokens=input_tokens + output_tokens,
                    token_details_available=bool(usage),
                    cost=cost,
                    metadata=json.dumps(result_metadata, sort_keys=True),
                )
                if index % 10 == 0 or index == len(pending):
                    db.recompute_run(run_id, completed=False)
                    export_results(db, results_dir)
                    print(
                        f"{adapter.model}: saved {index}/{len(pending)} new answers",
                        flush=True,
                    )
    finally:
        rows = run_rows(db, run_id)
        summary = aggregate_results(rows)
        complete = summary["valid"] == len(cases)
        db.recompute_run(run_id, completed=complete)
        final_metadata = json.loads(metadata)
        final_metadata.update(
            decision_status="complete" if complete else "incomplete",
            decision_summary=summary,
        )
        db.update_run_metadata(run_id, json.dumps(final_metadata, sort_keys=True))
        export_results(db, results_dir)
    print(
        f"{adapter.model}: {summary['valid']}/{len(cases)} valid, accuracy {summary['accuracy']:.1%}, Brier {summary['brier']}",
        flush=True,
    )
    return run_id
