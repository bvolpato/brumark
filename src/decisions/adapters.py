"""Translate one canonical rubric to each provider's native decision API."""

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import time

import requests

NATIVE_PROVIDERS = {
    "typesafe",
    "cloudflare",
    "cloudflare_workers_ai",
}


class DecisionProviderError(ValueError):
    """A provider rejected a request or returned an invalid typed answer."""

    def __init__(self, message, *, raw=None, elapsed=0, attempts=1):
        super().__init__(message)
        self.raw = raw
        self.elapsed = elapsed
        self.attempts = attempts


@dataclass(frozen=True)
class DecisionAnswer:
    value: str | float
    probabilities: dict[str, float]
    confidence: float | None
    raw: dict
    elapsed: float
    attempts: int
    cost: float
    pricing_basis: str


def unit_interval(value):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0 <= value <= 1
    ):
        raise DecisionProviderError(
            "Probability and confidence values must be finite numbers in [0, 1]"
        )
    return float(value)


def normalize_answer(case, body, provider, elapsed=0, attempts=1):
    kind = case.question["type"]
    if provider in NATIVE_PROVIDERS:
        if set(body["answers"]) != {case.id}:
            raise DecisionProviderError(
                "The response must contain exactly the requested question"
            )
        answer = body["answers"][case.id]
        actual_type = "predicate" if answer["type"] == "noul" else answer["type"]
    else:
        answers = body["answers"]
        if len(answers) != 1 or answers[0].get("name") != case.id:
            raise DecisionProviderError(
                "The response must contain exactly the requested question"
            )
        answer = answers[0]
        actual_type = answer["type"]
    if actual_type != kind:
        raise DecisionProviderError(
            "Answer type does not match the requested primitive"
        )
    confidence = unit_interval(answer["confidence"]) if "confidence" in answer else None
    if kind == "predicate":
        value = unit_interval(
            answer["noul"] if provider in NATIVE_PROVIDERS else answer["probability"]
        )
        probabilities = {"false": 1 - value, "true": value}
    else:
        source = answer["probabilities"]
        if provider == "openai" and len({str(item["value"]) for item in source}) != len(
            source
        ):
            raise DecisionProviderError("Probability entries must be unique")
        probabilities = (
            {str(key): unit_interval(value) for key, value in source.items()}
            if provider in NATIVE_PROVIDERS
            else {
                str(item["value"]): unit_interval(item["probability"])
                for item in source
            }
        )
        keys = (
            {choice["value"] for choice in case.question["choices"]}
            if kind == "choice"
            else {str(i) for i in range(len(case.question["levels"]))}
        )
        # Native responses can round every probability. Accept only bounded
        # provider-specific quantization error, then normalize the distribution.
        decimal_places = 4 if provider in {"cloudflare", "cloudflare_workers_ai"} else 2
        rounded = all(
            math.isclose(p, round(p, decimal_places), abs_tol=1e-12)
            for p in probabilities.values()
        )
        rounding_unit = 0.5 * 10**-decimal_places if rounded else 0.000001
        if set(probabilities) != keys or not math.isclose(
            sum(probabilities.values()), 1, abs_tol=rounding_unit * len(keys) + 1e-9
        ):
            raise DecisionProviderError(
                "The probability distribution must cover the rubric and sum to one"
            )
        raw_mean = (
            sum(int(key) * p for key, p in probabilities.items())
            if kind == "score"
            else None
        )
        total = sum(probabilities.values())
        probabilities = {key: value / total for key, value in probabilities.items()}
        value = answer["choice"] if kind == "choice" else answer["score"]
        if kind == "choice":
            if (
                value not in keys
                or probabilities[value] < max(probabilities.values()) - 0.001
            ):
                raise DecisionProviderError(
                    "Selected choice is not a highest-probability rubric option"
                )
        elif (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= len(keys) - 1
            or not math.isclose(
                value,
                raw_mean,
                abs_tol=rounding_unit * (sum(range(len(keys))) + 1) + 1e-9,
            )
        ):
            raise DecisionProviderError(
                "Score is not the probability-weighted level index"
            )
    cost, pricing_basis = estimate_cost(body, provider)
    return DecisionAnswer(
        value, probabilities, confidence, body, elapsed, attempts, cost, pricing_basis
    )


def estimate_cost(body, provider):
    usage = body.get("usage", {})
    input_tokens, output_tokens = (
        usage.get("input_tokens", 0),
        usage.get("output_tokens", 0),
    )
    if provider == "cloudflare":
        return (
            0.0,
            "Cloudflare Clef local inference cost is unmeasured; zero is a storage placeholder, not a price.",
        )
    if provider == "cloudflare_workers_ai":
        model = body.get("model")
        rates = {"clef": 0.24, "clef-flash": 0.038}
        if model not in rates:
            return (
                0.0,
                "Cloudflare Workers AI model rate is unknown; cost is unmeasured.",
            )
        tokens = usage.get("input_tokens", 0)
        if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens < 0:
            tokens = 0
        cost = tokens * rates[model] / 1_000_000
        pricing_basis = (
            f"Cloudflare Workers AI {model} published input-only rate as of "
            f"2026-10-13: ${rates[model]:g}/M tokens"
        )
        return cost, pricing_basis
    if provider == "typesafe":
        cost = input_tokens * 0.042 / 1_000_000
        pricing_basis = "TypeSafe Jev 1.13 published input-only rate: $0.042/M tokens"
    else:
        details = usage.get("input_tokens_details", {})
        cached, written = (
            details.get("cached_tokens", 0),
            details.get("cache_write_tokens", 0),
        )
        cost = (
            max(0, input_tokens - cached - written) * 0.10
            + cached * 0.01
            + written * 0.125
            + output_tokens * 0.50
        ) / 1_000_000
        pricing_basis = "Estimate using GPT-6 Luna text rates. Decisions endpoint rates are unverified."
    return cost, pricing_basis


class DecisionAdapter:
    def __init__(
        self, provider, api_key=None, key_file=None, timeout=60, max_attempts=4
    ):
        if provider not in {"typesafe", "openai"}:
            raise ValueError(f"Unknown decision provider: {provider}")
        self.provider = provider
        self.api_model = "jev-1.13.0" if provider == "typesafe" else "gpt-6-luna"
        self.response_model = self.api_model
        self.model = f"{provider}/{self.api_model}"
        self.endpoint = (
            "https://api.typesafe.ai/v1/systemone"
            if provider == "typesafe"
            else "https://api.openai.com/v1/decisions"
        )
        variable = "TYPESAFE_API_KEY" if provider == "typesafe" else "OPENAI_API_KEY"
        self.api_key = api_key or os.environ.get(variable)
        if not self.api_key and key_file:
            self.api_key = Path(key_file).expanduser().read_text().strip()
        if not self.api_key:
            raise ValueError(f"Missing {variable} or provider key file")
        self.timeout = timeout
        self.max_attempts = max_attempts

    def payload(self, case):
        question = case.question
        kind = question["type"]
        state = (
            case.state
            if isinstance(case.state, str)
            else json.dumps(case.state, sort_keys=True)
        )
        if self.provider == "openai":
            return {
                "model": self.api_model,
                "input": state,
                "questions": [{**question, "name": case.id}],
            }
        translated = {
            "type": "noul" if kind == "predicate" else kind,
            "instructions": question["instructions"],
        }
        if kind == "choice":
            translated["criteria"] = {
                choice["value"]: choice.get("description")
                for choice in question["choices"]
            }
        elif kind == "score":
            translated["criteria"] = [
                f"{level['label']}: {level['description']}"
                for level in question["levels"]
            ]
        return {
            "model": self.api_model,
            "state": state,
            "questions": {case.id: translated},
        }

    def request_headers(self):
        return {"Authorization": f"Bearer {self.api_key}"}

    def evaluate(self, case):
        started = time.perf_counter()
        for attempt in range(1, self.max_attempts + 1):
            response = requests.post(
                self.endpoint,
                json=self.payload(case),
                headers=self.request_headers(),
                timeout=self.timeout,
            )
            if response.status_code in {429, 529, 503} and attempt < self.max_attempts:
                try:
                    delay = float(
                        response.headers.get("retry-after", min(2**attempt, 30))
                    )
                except ValueError:
                    delay = min(2**attempt, 30)
                time.sleep(max(0, min(delay, 60)))
                continue
            if not response.ok:
                raise DecisionProviderError(
                    f"Provider HTTP {response.status_code}: {response.text[:500]}",
                    elapsed=time.perf_counter() - started,
                    attempts=attempt,
                )
            body = None
            try:
                body = response.json()
                if body.get("model") != self.response_model:
                    raise DecisionProviderError(
                        "Response model does not match the pinned model"
                    )
                return normalize_answer(
                    case, body, self.provider, time.perf_counter() - started, attempt
                )
            except DecisionProviderError as error:
                error.raw = body
                error.elapsed = time.perf_counter() - started
                error.attempts = attempt
                raise
            except (KeyError, TypeError, IndexError) as error:
                raise DecisionProviderError(
                    f"Malformed provider response: {type(error).__name__}",
                    raw=body,
                    elapsed=time.perf_counter() - started,
                    attempts=attempt,
                ) from error
        raise DecisionProviderError("Provider retry budget exhausted")
