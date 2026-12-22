"""Compare matched decisions without treating related cases as independent."""

from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path
import random
from statistics import mean

from src.benchmark_suite import SUITES

from .corpus import SUITE
from .evaluation import DECISION_SCORE_FORMULA, aggregate_results
from .runner import corpus_digest, run_rows

MODELS = (
    "typesafe/jev-1.13.0",
    "openai/gpt-6-luna",
    "cloudflare/clef",
    "cloudflare/clef:bf16",
    "cloudflare/clef:nf4",
    "cloudflare/clef-flash",
    "cloudflare/clef-flash:bf16",
    "cloudflare/clef-flash:nf4",
)


def compare_rows(left, right):
    right_map = {row["id"]: row for row in right}
    pairs = [
        (row, right_map[row["id"]])
        for row in left
        if row["id"] in right_map
        and row["content_hash"] == right_map[row["id"]]["content_hash"]
        and row.get("metrics") is not None
        and right_map[row["id"]].get("metrics") is not None
    ]
    result = {
        "paired_valid": len(pairs),
        "left_only_correct": 0,
        "right_only_correct": 0,
        "both_correct": 0,
        "both_wrong": 0,
    }
    grouped = {}
    brier_groups = {}
    for a, b in pairs:
        ac, bc = a["metrics"]["correct"], b["metrics"]["correct"]
        key = (
            "both_correct"
            if ac and bc
            else (
                "left_only_correct"
                if ac
                else "right_only_correct"
                if bc
                else "both_wrong"
            )
        )
        result[key] += 1
        grouped.setdefault(a["group"], []).append(bc - ac)
        if "brier" in a["metrics"] and "brier" in b["metrics"]:
            brier_groups.setdefault(a["group"], []).append(
                b["metrics"]["brier"] - a["metrics"]["brier"]
            )
    result["source_groups"] = len(grouped)
    if pairs:
        result["right_minus_left_accuracy"] = mean(
            b["metrics"]["correct"] - a["metrics"]["correct"] for a, b in pairs
        )
        rng = random.Random(20260929)
        groups = list(grouped.values())
        samples = sorted(
            mean(
                value for group in rng.choices(groups, k=len(groups)) for value in group
            )
            for _ in range(2000)
        )
        result["group_bootstrap_95_interval"] = [samples[49], samples[1949]]
    if brier_groups:
        result["right_minus_left_brier"] = mean(
            value for group in brier_groups.values() for value in group
        )
        rng = random.Random(20260929)
        groups = list(brier_groups.values())
        samples = sorted(
            mean(
                value for group in rng.choices(groups, k=len(groups)) for value in group
            )
            for _ in range(2000)
        )
        result["brier_group_bootstrap_95_interval"] = [samples[49], samples[1949]]
    return result


def write_comparison(db, cases, output_dir="reports"):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    rows, summaries, excluded = {}, {}, {}
    digest = corpus_digest(cases)
    for model in MODELS:
        run = db.get_latest_run_for_model(model, SUITE)
        if run:
            metadata = json.loads(run["metadata"])
            if metadata.get("decision_corpus_sha256") != digest:
                excluded[model] = (
                    "The saved run uses a different corpus revision or content hash."
                )
                continue
            rows[model] = run_rows(db, run["id"])
            summaries[model] = {
                **aggregate_results(rows[model]),
                "correct": sum(
                    (row.get("metrics") or {}).get("correct", 0) for row in rows[model]
                ),
                "status": metadata["decision_status"],
                "fresh_runs": metadata["benchmark_policy"]["fresh_runs"],
                "started_at": run["started_at"],
                "completed_at": run["completed_at"],
                "provider": metadata.get("decision_provider"),
                "api_model": metadata.get("api_model"),
                "response_model_alias": metadata.get("response_model_alias"),
                "endpoint": metadata.get("endpoint"),
                "pricing_basis": metadata.get("pricing_basis"),
                "model_identity_limit": metadata.get("model_identity_limit"),
            }
    paired = compare_rows(rows.get(MODELS[0], []), rows.get(MODELS[1], []))
    pairwise = [
        {"left": left, "right": right, **compare_rows(rows[left], rows[right])}
        for left, right in combinations(rows, 2)
    ]
    report = {
        "suite": SUITE,
        "revision": SUITES[SUITE]["corpus_revision"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "problem_count": len(cases),
        "corpus_sha256": digest,
        "models": summaries,
        "excluded_model_runs": excluded,
        "paired": paired,
        "pairwise": pairwise,
        "primary_metric": DECISION_SCORE_FORMULA,
        "calibration_target": "60-70% label accuracy is a development target, not a scoring transformation or guaranteed result.",
        "pricing": "Jev uses its published $0.042/M input-only rate. Luna is estimated from text rates; Decisions endpoint rates are unverified. Hosted Cloudflare Clef and Clef Flash use published input-only rates of $0.24/M and $0.038/M respectively. Local Cloudflare Clef inference costs are unmeasured; their stored zero is a placeholder, not a price. Costs cover persisted attempts, not separate smoke requests or provider bills.",
        "limitations": "Public development corpus: 100 authored software cases and all 111 public JevBench hard cases. No JevBench cases were selected or dropped based on model outcomes. Known gold distributions use expected Brier loss rather than a certain modal label. Related BruMark variants share source groups, and JevBench cases cluster by ten families. Earlier corpora and captures are archived. This revision was frozen before its first provider call. DeepJudge-style finding-count agreement is not production DeepJudge parity. The accuracy target is a calibration goal, not an acceptance guarantee or a fitted score.",
    }
    (output / "decisions_v1_comparison.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    lines = [
        "# Decisions V1 comparison",
        "",
        f"This report uses the frozen {len(cases)}-case corpus at revision `{report['revision']}` (`{report['corpus_sha256']}`). Only runs with this corpus hash are included. Ground-truth labels remain local. Each request contains one question.",
        "",
        "Score is `100 × (0.5 × label accuracy + 0.5 × (1 − Brier))`, so higher is better. The weights were chosen after reviewing the initial results. Saved answers and the frozen corpus are unchanged. Label accuracy and raw Brier loss remain visible below.",
        "",
        "| Model | Valid coverage | Score ↑ | Brier loss ↓ | Correct labels | Label accuracy | Median latency | P95 latency | Estimated cost |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for model, summary in summaries.items():
        brier = f"{summary['brier']:.4f}" if summary["brier"] is not None else "n/a"
        cost = (
            "Unmeasured"
            if summary["provider"] in {"datadog", "cloudflare"}
            else f"${summary['estimated_cost_usd']:.6f}"
        )
        lines.append(
            f"| {model} | {summary['valid']}/{len(cases)} | {summary['decision_score']:.1%} | {brier} | {summary['correct']}/{len(cases)} | {summary['accuracy']:.1%} | {summary.get('latency_p50_seconds', 0):.3f}s | {summary.get('latency_p95_seconds', 0):.3f}s | {cost} |"
        )
    if pairwise:
        lines += [
            "",
            "| Left model | Right model | Paired valid | Left only correct | Right only correct | Accuracy difference (right minus left) | Brier difference (right minus left) |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for pair in pairwise:
            accuracy = (
                f"{pair['right_minus_left_accuracy']:+.1%}"
                if pair["paired_valid"]
                else "n/a"
            )
            brier = (
                f"{pair['right_minus_left_brier']:+.4f}"
                if "right_minus_left_brier" in pair
                else "n/a"
            )
            lines.append(
                f"| {pair['left']} | {pair['right']} | {pair['paired_valid']}/{len(cases)} | {pair['left_only_correct']} | {pair['right_only_correct']} | {accuracy} | {brier} |"
            )
        for pair in pairwise:
            if pair["paired_valid"]:
                low, high = pair["group_bootstrap_95_interval"]
                interval = f"For {pair['right']} minus {pair['left']}, the source-group bootstrap 95% accuracy interval is [{low:+.1%}, {high:+.1%}] across {pair['source_groups']} groups."
                if "brier_group_bootstrap_95_interval" in pair:
                    low, high = pair["brier_group_bootstrap_95_interval"]
                    interval += f" The Brier difference interval is [{low:+.4f}, {high:+.4f}]. A negative Brier difference favors the right model."
                lines += [
                    "",
                    interval,
                ]
    for model, summary in summaries.items():
        if summary["model_identity_limit"]:
            lines += [
                "",
                f"{model} requested `{summary['api_model']}` at `{summary['endpoint']}` and received `{summary['response_model_alias']}`. {summary['model_identity_limit']}",
            ]
    lines += [
        "",
        "| Model | Primitive | Accuracy | Brier | Normalized mean-score error | Ranked probability score | Log loss |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for model, summary in summaries.items():
        for kind, metrics in summary["by_type"].items():
            numbers = [
                f"{metrics[metric]:.4f}" if metric in metrics else "n/a"
                for metric in ("brier", "normalized_mae", "rps", "log_loss")
            ]
            lines.append(
                f"| {model} | {kind} | {metrics['accuracy']:.1%} | {' | '.join(numbers)} |"
            )
    lines += [
        "",
        "Choice and Score Brier use half the sum of squared class errors, with range [0,1]. Predicate Brier uses the equivalent binary formula. Ten forecasts with known gold distributions use expected loss under those distributions. Log loss becomes cross-entropy for these cases. Score accuracy uses the most probable level, and ordinal error uses the returned mean and cumulative probabilities. Log loss clips zero probabilities at 1e-15. Provider failures count as incorrect for accuracy and receive zero stored credit, but remain outside probability-loss averages. Incomplete runs must not be compared as final results.",
        "",
        "| Model | Corpus origin | Valid coverage | Score | Accuracy | Brier |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for model, summary in summaries.items():
        for origin, metrics in summary.get("by_origin", {}).items():
            brier = f"{metrics['brier']:.4f}" if "brier" in metrics else "n/a"
            lines.append(
                f"| {model} | {origin} | {metrics['valid']}/{metrics['attempted']} | {metrics['decision_score']:.1%} | {metrics['accuracy']:.1%} | {brier} |"
            )
    lines += [
        "",
        "| Category | " + " | ".join(f"{model} accuracy" for model in summaries) + " |",
        "|---|" + "---:|" * len(summaries),
    ]
    for category in sorted({case.category for case in cases}):
        values = [
            (
                f"{summaries[model]['by_category'][category]['accuracy']:.1%}"
                if model in summaries and category in summaries[model]["by_category"]
                else "n/a"
            )
            for model in summaries
        ]
        lines.append(f"| {category} | {' | '.join(values)} |")
    lines += [
        "",
        report["pricing"],
        "",
        report["limitations"],
        "",
        report["calibration_target"],
        "",
        "The JSON report and model snapshots retain per-case answers, probabilities, provenance, usage, latency, errors, and local grading. Scored wrong answers are preserved during repairs.",
        "",
    ]
    (output / "decisions_v1_comparison.md").write_text("\n".join(lines))
    return report
