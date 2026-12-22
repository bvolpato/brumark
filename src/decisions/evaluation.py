"""Deterministic label scoring and probability-quality metrics."""

import math
from statistics import mean, median

DECISION_SCORE_FORMULA = (
    "100 * (0.5 * label accuracy + 0.5 * (1 - normalized Brier loss))"
)


def decision_score(metrics):
    """Blend label correctness and probability quality with equal weights."""
    if not metrics:
        return 0
    return 0.5 * (metrics["correct"] + metrics["probability_score"])


def score_answer(case, answer):
    kind = case.question["type"]
    probabilities = answer.probabilities
    target = case.target_probabilities
    metrics = {}
    if kind == "predicate":
        predicted = answer.value >= 0.5
        metrics["brier"] = (
            answer.value**2 - 2 * answer.value * target["true"] + target["true"]
        )
    elif kind == "choice":
        predicted = answer.value
        metrics["brier"] = (
            sum(
                p**2 - 2 * p * target[key] + target[key]
                for key, p in probabilities.items()
            )
            / 2
        )
    else:
        # Class accuracy uses the most probable level, never a rounded mean.
        predicted = int(max(probabilities, key=probabilities.get))
        size = len(probabilities)
        target_mean = sum(int(key) * p for key, p in target.items())
        metrics["normalized_mae"] = abs(answer.value - target_mean) / (size - 1)
        metrics["rps"] = mean(
            sum(probabilities[str(i)] for i in range(k + 1)) ** 2
            - 2
            * sum(probabilities[str(i)] for i in range(k + 1))
            * sum(target[str(i)] for i in range(k + 1))
            + sum(target[str(i)] for i in range(k + 1))
            for k in range(size - 1)
        )
        metrics["brier"] = (
            sum(
                p**2 - 2 * p * target[key] + target[key]
                for key, p in probabilities.items()
            )
            / 2
        )
    passed = predicted == case.expected
    metrics.update(
        correct=int(passed),
        log_loss=-sum(
            p * math.log(max(probabilities[key], 1e-15)) for key, p in target.items()
        ),
        predicted=predicted,
        expected=case.expected,
        value=answer.value,
        probabilities=probabilities,
        confidence=answer.confidence,
        probability_score=1 - metrics["brier"],
    )
    if case.expected_probabilities is not None:
        metrics["expected_probabilities"] = target
        metrics["brier_regret"] = (
            sum((probabilities[key] - p) ** 2 for key, p in target.items()) / 2
        )
        metrics["irreducible_brier"] = (1 - sum(p**2 for p in target.values())) / 2
    metrics["decision_score"] = decision_score(metrics)
    return passed, metrics


def aggregate_results(rows):
    result = {
        "attempted": len(rows),
        "valid": sum(row.get("metrics") is not None for row in rows),
        "accuracy": (
            mean((row.get("metrics") or {}).get("correct", 0) for row in rows)
            if rows
            else 0
        ),
    }
    valid_metrics = [row["metrics"] for row in rows if row.get("metrics") is not None]
    result["brier"] = (
        mean(item["brier"] for item in valid_metrics) if valid_metrics else None
    )
    result["probability_score"] = (
        mean((row.get("metrics") or {}).get("probability_score", 0) for row in rows)
        if rows
        else 0
    )
    result["decision_score"] = (
        mean(decision_score(row.get("metrics")) for row in rows) if rows else 0
    )
    fields = ["type", "category"]
    if rows and all("origin" in row for row in rows):
        fields.append("origin")
    for field in fields:
        groups = {}
        for key in sorted({row[field] for row in rows}):
            subset = [row for row in rows if row[field] == key]
            valid = [row["metrics"] for row in subset if row.get("metrics") is not None]
            groups[key] = {
                "attempted": len(subset),
                "valid": len(valid),
                "accuracy": sum(item["correct"] for item in valid) / len(subset),
                "probability_score": sum(item["probability_score"] for item in valid)
                / len(subset),
                "decision_score": sum(decision_score(item) for item in valid)
                / len(subset),
            }
            for metric in (
                "brier",
                "brier_regret",
                "irreducible_brier",
                "normalized_mae",
                "rps",
                "log_loss",
            ):
                values = [item[metric] for item in valid if metric in item]
                if values:
                    groups[key][metric] = mean(values)
        result[f"by_{field}"] = groups
    latencies = sorted(row["elapsed"] for row in rows if row.get("metrics") is not None)
    if latencies:
        result["latency_p50_seconds"] = median(latencies)
        result["latency_p95_seconds"] = latencies[
            min(len(latencies) - 1, math.ceil(len(latencies) * 0.95) - 1)
        ]
    result["estimated_cost_usd"] = sum(row.get("cost", 0) for row in rows)
    return result
