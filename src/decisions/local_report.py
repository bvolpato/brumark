"""Compare probability quality and bias on the same frozen corpus."""

from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from statistics import mean

from src.benchmark_suite import SUITES

from .adapters import DecisionAnswer
from .corpus import SUITE
from .evaluation import DECISION_SCORE_FORMULA, aggregate_results, score_answer
from .local import LOCAL_LABELS, LOCAL_MANIFEST
from .report import MODELS, compare_rows
from .runner import corpus_digest, run_rows

LOCAL_MODELS = tuple(f"kevala/{name}-q8" for name in LOCAL_MANIFEST["models"])


def uniform_rows(cases):
    rows = []
    for case in cases:
        kind = case.question["type"]
        keys = (
            ["false", "true"]
            if kind == "predicate"
            else (
                [item["value"] for item in case.question["choices"]]
                if kind == "choice"
                else [str(i) for i in range(len(case.question["levels"]))]
            )
        )
        probabilities = {key: 1 / len(keys) for key in keys}
        value = (
            0.5
            if kind == "predicate"
            else keys[0] if kind == "choice" else (len(keys) - 1) / 2
        )
        answer = DecisionAnswer(value, probabilities, None, {}, 0, 1, 0, "No inference")
        _, metrics = score_answer(case, answer)
        rows.append(
            {
                "id": case.id,
                "content_hash": case.content_hash,
                "group": case.group,
                "type": kind,
                "category": case.category,
                "origin": case.source.get("origin", "brumark"),
                "metrics": metrics,
                "elapsed": 0,
                "cost": 0,
            }
        )
    return rows


def distribution_metrics(rows, cases):
    cases_by_id = {case.id: case for case in cases}
    valid = [row for row in rows if row.get("metrics")]
    if not valid:
        return {}
    truth, entropy, wrong_certainty, predicate_yes = [], [], [], []
    bins = [[] for _ in range(10)]
    hist, positions, truth_positions = Counter(), {}, {}
    for row in valid:
        metrics = row["metrics"]
        case = cases_by_id[row["id"]]
        probs = metrics["probabilities"]
        truth_key = (
            str(case.expected).lower()
            if row["type"] == "predicate"
            else str(case.expected)
        )
        truth_p = probs[truth_key]
        truth.append(truth_p)
        hist[min(9, int(truth_p * 10))] += 1
        entropy.append(
            -sum(p * math.log(p) for p in probs.values() if p) / math.log(len(probs))
        )
        maximum = max(probs.values())
        predicted_key = (
            str(metrics["predicted"]).lower()
            if row["type"] == "predicate"
            else str(metrics["predicted"])
        )
        bins[min(9, int(maximum * 10))].append(
            (maximum, case.target_probabilities[predicted_key])
        )
        if not metrics["correct"]:
            wrong_certainty.append(maximum)
        if row["type"] == "predicate":
            predicate_yes.append(probs["true"])
        else:
            keys = (
                [item["value"] for item in case.question["choices"]]
                if row["type"] == "choice"
                else [str(i) for i in range(len(case.question["levels"]))]
            )
            positions.setdefault(row["type"], Counter())[
                keys.index(str(metrics["predicted"]))
            ] += 1
            truth_positions.setdefault(row["type"], Counter())[
                keys.index(str(case.expected))
            ] += 1
    reliability = [
        {
            "lower": i / 10,
            "upper": (i + 1) / 10,
            "count": len(values),
            "mean_max_probability": mean(p for p, _ in values) if values else None,
            "target_success_rate": (
                mean(correct for _, correct in values) if values else None
            ),
        }
        for i, values in enumerate(bins)
    ]
    return {
        "mean_truth_probability": mean(truth),
        "mean_normalized_entropy": mean(entropy),
        "mean_max_probability_on_wrong_answers": (
            mean(wrong_certainty) if wrong_certainty else None
        ),
        "ece_10_bins": sum(
            b["count"]
            / len(valid)
            * abs(b["mean_max_probability"] - b["target_success_rate"])
            for b in reliability
            if b["count"]
        ),
        "reliability_bins": reliability,
        "truth_probability_histogram": [hist[i] for i in range(10)],
        "predicted_option_position_counts": positions,
        "truth_option_position_counts": truth_positions,
        "predicate": {
            "count": len(predicate_yes),
            "predicted_yes": sum(p >= 0.5 for p in predicate_yes),
            "mean_yes_probability": mean(predicate_yes) if predicate_yes else None,
        },
    }


def write_local_comparison(db, cases, output_dir="reports"):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    digest = corpus_digest(cases)
    baseline = aggregate_results(uniform_rows(cases))
    context_path = output / "decisions_v1_local_context.json"
    context = json.loads(context_path.read_text()) if context_path.exists() else None
    if context and context.get("corpus_sha256") != digest:
        raise ValueError("The context audit uses a different frozen corpus")
    rows, summaries, excluded = {}, {}, {}
    for model in (*MODELS, *LOCAL_MODELS):
        run = db.get_latest_run_for_model(model, SUITE)
        if not run:
            continue
        metadata = json.loads(run["metadata"])
        if metadata.get("decision_corpus_sha256") != digest:
            excluded[model] = "Different frozen corpus hash"
            continue
        current = run_rows(db, run["id"])
        rows[model] = current
        summary = aggregate_results(current)
        summary.update(
            display_name=LOCAL_LABELS.get(model, model),
            distribution=distribution_metrics(current, cases),
            status=metadata["decision_status"],
            fresh_runs=metadata["benchmark_policy"]["fresh_runs"],
        )
        if summary["valid"] == len(cases):
            summary["brier_skill_vs_uniform"] = 1 - summary["brier"] / baseline["brier"]
        if model in LOCAL_MODELS:
            name = model.removeprefix("kevala/").removesuffix("-q8")
            summary["local_inference"] = metadata["local_inference"]
            if context:
                audit = context["models"][name]
                audit_by_id = {item["id"]: item for item in audit["cases"]}
                mismatch = [
                    row["id"]
                    for row in current
                    if row.get("metrics")
                    and row["usage"].get("input_tokens")
                    != audit_by_id[row["id"]]["native_input_tokens"]
                ]
                if mismatch:
                    raise ValueError(
                        f"{model}: input token counts differ from the context audit: {mismatch}"
                    )
                summary["context_audit"] = audit["summary"]
                for label, truncated in (
                    ("full_native_input", False),
                    ("native_input_truncated", True),
                ):
                    summary[label] = aggregate_results(
                        [
                            row
                            for row in current
                            if audit_by_id[row["id"]]["any_truncated"] == truncated
                        ]
                    )
        summaries[model] = summary
    size_comparisons = [
        ("kevala/kev-0.8b-q8", "kevala/kev-4b-q8"),
        ("kevala/semif-qwen3.5-0.8b-q8", "kevala/semif-qwen3.5-4b-q8"),
        ("kevala/kev-4b-q8", "kevala/kev-9b-q8"),
        ("kevala/semif-qwen3.5-0.8b-q8", "kevala/semif-qwen3.5-2b-q8"),
        ("kevala/semif-qwen3.5-2b-q8", "kevala/semif-qwen3.5-4b-q8"),
        ("kevala/semif-qwen3.5-4b-q8", "kevala/semif-qwen3.5-9b-q8"),
    ]
    comparisons = [
        (left, right) for left in MODELS for right in LOCAL_MODELS
    ] + size_comparisons
    paired = {
        f"{left} vs {right}": {
            "left": left,
            "right": right,
            **compare_rows(rows[left], rows[right]),
        }
        for left, right in comparisons
        if left in rows and right in rows
    }
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "suite": SUITE,
        "revision": SUITES[SUITE]["corpus_revision"],
        "corpus_sha256": digest,
        "problem_count": len(cases),
        "models": summaries,
        "uniform_baseline": baseline,
        "paired": paired,
        "excluded": excluded,
        "score": DECISION_SCORE_FORMULA,
        "limits": f"Public development corpus with {len({case.group for case in cases})} source groups, including ten JevBench family clusters. All 111 public hard cases are included without selection by model outcomes. These Q8 local results are not full-precision checkpoint scores. SemIf uses conditional option logits from the frozen Qwen instruction model, not a trained SemIf checkpoint. Laya keeps its native 512-token input and 192-token head limits, including truncation. No temperatures, thresholds, or labels were fitted to this corpus. Reliability bins use observed hard-label success or expected success under published gold distributions. They describe this sample, not a calibration guarantee. Native confidence fields have different definitions. These diagnostics use maximum option probability. Local hardware and energy cost are not measured. Local latency excludes model loading and HTTP transport. API latency includes network transport.",
    }
    (output / "decisions_v1_local_comparison.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    lines = [
        "# Decisions V1: API and local-model comparison",
        "",
        f"All runs use the same frozen {len(cases)}-case corpus (`{digest}`). Local runs use pinned Q8 packs and Kevala engine `{LOCAL_MANIFEST['engine_commit']}` on hardware WebGPU. Cross-request state caching is disabled. Each request contains one question. Ground truth stays in the evaluator.",
        "",
        "Score is `100 × (0.5 × label accuracy + 0.5 × (1 − Brier))`. Both components have equal weight. The weights were chosen after reviewing the initial results. Saved answers and the frozen corpus are unchanged.",
        "",
        f"Uniform probabilities have a probability component of {baseline['probability_score'] * 100:.2f}. Their blended score is {baseline['decision_score'] * 100:.2f} with the evaluator's deterministic tie handling. This is not random-choice accuracy.",
        "",
        "| Model | Valid | Score | Correct labels | Probability component (1 − Brier) | Brier improvement over uniform | Median inference/request time |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model, summary in sorted(
        summaries.items(), key=lambda item: -item[1]["decision_score"]
    ):
        skill = summary.get("brier_skill_vs_uniform")
        improvement = f"{skill:.1%}" if skill is not None else "n/a"
        lines.append(
            f"| {summary['display_name']} | {summary['valid']}/{len(cases)} | {100 * summary['decision_score']:.2f} | {round(summary['accuracy'] * summary['attempted'])}/{len(cases)} | {100 * summary['probability_score']:.2f} | {improvement} | {summary.get('latency_p50_seconds', 0):.3f}s |"
        )
    lines += [
        "",
        "## Corpus sources",
        "",
        "| Model | Source | Valid | Score | Label accuracy |",
        "|---|---|---:|---:|---:|",
    ]
    for summary in summaries.values():
        for origin, stats in summary.get("by_origin", {}).items():
            lines.append(
                f"| {summary['display_name']} | {origin} | {stats['valid']}/{stats['attempted']} | {100 * stats['decision_score']:.2f} | {stats['accuracy']:.1%} |"
            )
    lines += [
        "",
        "## Probability distributions",
        "",
        "Entropy is normalized by the option count. Values near 1 indicate broad distributions. Values near 0 indicate concentrated distributions. ECE uses ten fixed bins of maximum option probability and expected correctness for known gold distributions. Mean probability of truth refers to the modal gold label. These diagnostics use distribution probabilities, not each provider's separate confidence field.",
        "",
        "| Model | Mean probability of truth | Normalized entropy | Max probability on wrong answers | ECE | Predicate yes predictions |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for model, summary in summaries.items():
        d = summary["distribution"]
        if d:
            wrong = d["mean_max_probability_on_wrong_answers"]
            wrong_text = f"{wrong:.3f}" if wrong is not None else "n/a"
            lines.append(
                f"| {summary['display_name']} | {d['mean_truth_probability']:.3f} | {d['mean_normalized_entropy']:.3f} | {wrong_text} | {d['ece_10_bins']:.3f} | {d['predicate']['predicted_yes']}/{d['predicate']['count']} |"
            )
    lines += [
        "",
        f"Predicate modal ground truth contains {sum(case.expected is True for case in cases if case.question['type'] == 'predicate')} yes and {sum(case.expected is False for case in cases if case.question['type'] == 'predicate')} no labels. The JSON report includes probability histograms, reliability bins, option-position counts, category metrics, and paired bootstrap intervals over source groups.",
        "",
        "## Primitive scores",
        "",
        "| Model | Primitive | Cases | Score | Label accuracy |",
        "|---|---|---:|---:|---:|",
    ]
    for model, summary in summaries.items():
        for primitive, stats in summary["by_type"].items():
            score = f"{100 * stats['decision_score']:.2f}"
            lines.append(
                f"| {summary['display_name']} | {primitive} | {stats['attempted']} | {score} | {stats['accuracy']:.1%} |"
            )
    lines += [
        "",
        "## Model size comparisons",
        "",
        "Differences are the larger model minus the smaller model on matched cases. Higher accuracy and lower Brier are better. Intervals use a fixed-seed bootstrap over source groups.",
        "",
        "| Family | Matched cases | Accuracy difference (pp) | 95% interval (pp) | Brier difference | 95% interval |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for left, right in size_comparisons:
        comparison = paired.get(f"{left} vs {right}")
        if comparison and comparison["paired_valid"]:
            accuracy_low, accuracy_high = comparison["group_bootstrap_95_interval"]
            brier_low, brier_high = comparison["brier_group_bootstrap_95_interval"]
            lines.append(
                f"| {LOCAL_LABELS[left]} to {LOCAL_LABELS[right]} | {comparison['paired_valid']} | {100 * comparison['right_minus_left_accuracy']:+.1f} | [{100 * accuracy_low:+.1f}, {100 * accuracy_high:+.1f}] | {comparison['right_minus_left_brier']:+.4f} | [{brier_low:+.4f}, {brier_high:+.4f}] |"
            )
    lines += ["", "## Native context limits", ""]
    for model, summary in summaries.items():
        if "context_audit" in summary:
            a = summary["context_audit"]
            full = summary["full_native_input"]
            lines += [
                f"{summary['display_name']}: {a['any_truncated']}/{len(cases)} requests have native truncation ({a['state_truncated']} states, {a['instruction_truncated']} instructions, and {a['options_truncated']} option sets). {full['attempted']} requests preserve all input text. Their score is {100 * full['decision_score']:.2f}, with {full['accuracy']:.1%} label accuracy.",
                "",
            ]
            if a["any_truncated"]:
                primitive_counts = ", ".join(
                    f"{stats['attempted']} {kind}"
                    for kind, stats in full["by_type"].items()
                )
                lines += [
                    f"The complete-input subset contains {primitive_counts} cases. It has a different task mix and does not isolate the effect of context length.",
                    "",
                ]
    lines += ["## Limits", "", report["limits"], ""]
    (output / "decisions_v1_local_comparison.md").write_text("\n".join(lines))
    return report
