"""Adapt Kevala's native probabilities to the frozen decision rubrics."""

import json
import math
from pathlib import Path
import time

import requests

from .adapters import (
    DecisionAdapter,
    DecisionAnswer,
    DecisionProviderError,
    unit_interval,
)

LOCAL_MANIFEST = json.loads(Path(__file__).with_name("local_models.json").read_text())
LOCAL_LABELS = {
    "kevala/laya-q8": "Laya 421M",
    "kevala/kev-0.8b-q8": "Kev 0.8B",
    "kevala/semif-qwen3.5-0.8b-q8": "SemIf 0.8B",
    "kevala/kev-4b-q8": "Kev 4B",
    "kevala/semif-qwen3.5-4b-q8": "SemIf 4B",
    "kevala/semif-qwen3.5-2b-q8": "SemIf 2B",
    "kevala/kev-9b-q8": "Kev 9B",
    "kevala/semif-qwen3.5-9b-q8": "SemIf 9B",
}
LOCAL_PRICING = "Local WebGPU inference. There is no API charge. Hardware and energy costs are not measured."


def normalize_local_answer(case, body, provider="kevala", elapsed=0, attempts=1):
    try:
        answers = body["answers"]
        if set(answers) != {case.id}:
            raise DecisionProviderError(
                "The response must contain exactly the requested question"
            )
        answer = answers[case.id]
        kind = case.question["type"]
        if answer["type"] != ("noul" if kind == "predicate" else kind):
            raise DecisionProviderError(
                "Answer type does not match the requested primitive"
            )
        keys = (
            ["false", "true"]
            if kind == "predicate"
            else (
                [choice["value"] for choice in case.question["choices"]]
                if kind == "choice"
                else [str(i) for i in range(len(case.question["levels"]))]
            )
        )
        raw = body.get("raw_probabilities", {}).get(case.id)
        if (
            body.get("model") in LOCAL_MANIFEST["models"]
            and body["model"] != "laya"
            and raw is None
        ):
            raise DecisionProviderError(
                "Kev and SemIf must supply full-precision raw probabilities"
            )
        if raw is not None:
            if not isinstance(raw, list) or len(raw) != len(keys):
                raise DecisionProviderError(
                    "Raw probabilities must cover every rubric option in order"
                )
            probabilities = dict(zip(keys, map(unit_interval, raw)))
            tolerance = 1e-6
        elif kind == "predicate":
            value = unit_interval(answer["noul"])
            probabilities = {"false": 1 - value, "true": value}
            tolerance = 1e-6
        else:
            probabilities = {
                key: unit_interval(value)
                for key, value in answer["probabilities"].items()
            }
            tolerance = 0.00005 * len(keys) + 1e-9
            if not all(
                math.isclose(p, round(p, 4), abs_tol=1e-12)
                for p in probabilities.values()
            ):
                tolerance = 1e-6
        total = sum(probabilities.values())
        if set(probabilities) != set(keys) or not math.isclose(
            total, 1, abs_tol=tolerance
        ):
            raise DecisionProviderError(
                "The probability distribution must cover the rubric and sum to one"
            )
        probabilities = {key: p / total for key, p in probabilities.items()}
        best = max(probabilities, key=probabilities.get)
        if kind == "predicate":
            value = probabilities["true"]
        elif kind == "choice":
            value = answer["choice"]
            if value not in keys or probabilities[value] < probabilities[best] - 0.0001:
                raise DecisionProviderError(
                    "Selected choice is not a highest-probability rubric option"
                )
        else:
            value = sum(int(key) * p for key, p in probabilities.items())
        confidence = (
            unit_interval(answer["confidence"]) if "confidence" in answer else None
        )
        return DecisionAnswer(
            value, probabilities, confidence, body, elapsed, attempts, 0, LOCAL_PRICING
        )
    except (KeyError, TypeError, AttributeError) as error:
        raise DecisionProviderError(
            f"Invalid local answer: {error}",
            raw=body,
            elapsed=elapsed,
            attempts=attempts,
        ) from error


class LocalDecisionAdapter:
    provider = "kevala"
    normalize = staticmethod(normalize_local_answer)

    def __init__(self, name, endpoint="http://127.0.0.1:8766", timeout=620):
        if name not in LOCAL_MANIFEST["models"]:
            raise ValueError(f"Unknown local decision model: {name}")
        self.api_model = name
        self.model = f"kevala/{name}-q8"
        self.base_url = endpoint.rstrip("/")
        self.endpoint = f"{self.base_url}/v1/decisions"
        self.timeout = timeout
        response = requests.get(f"{self.base_url}/manifest", timeout=30)
        response.raise_for_status()
        manifest = response.json()
        if (
            manifest["engine_commit"] != LOCAL_MANIFEST["engine_commit"]
            or manifest["models"] != LOCAL_MANIFEST["models"]
        ):
            raise ValueError(
                "The local server does not use the pinned model packs and engine"
            )
        loaded = requests.post(
            f"{self.base_url}/v1/models/{name}/load", timeout=timeout
        )
        loaded.raise_for_status()
        runtime = loaded.json()["runtime"]
        if runtime.get("backend") != "webgpu":
            raise ValueError("The local server must use hardware WebGPU")
        self.run_settings = {
            "local_inference": {
                "engine_commit": manifest["engine_commit"],
                "engine_files_sha256": manifest["engine_files_sha256"],
                "model": manifest["models"][name],
                "platform": manifest["platform"],
                "machine": manifest["machine"],
                "runtime": runtime,
                "cross_request_state_cache": False,
                "latency_scope": "Resident-model inference; download, loading, and HTTP transport excluded",
                "probability_precision": (
                    "native four decimals" if name == "laya" else "full float32 readout"
                ),
                "pricing_basis": LOCAL_PRICING,
            }
        }

    def payload(self, case):
        return DecisionAdapter.payload(self, case)

    @staticmethod
    def estimate_cost(body):
        return 0, LOCAL_PRICING

    def evaluate(self, case):
        started = time.perf_counter()
        response = requests.post(
            self.endpoint, json=self.payload(case), timeout=self.timeout
        )
        body = response.json()
        elapsed = time.perf_counter() - started
        if not response.ok or body.get("error"):
            raise DecisionProviderError(
                f"Local worker HTTP {response.status_code}: {body.get('error')}",
                raw=body,
                elapsed=elapsed,
            )
        if (
            body.get("model") != self.api_model
            or body.get("runtime", {}).get("backend") != "webgpu"
        ):
            raise DecisionProviderError(
                "Unexpected local model or runtime", raw=body, elapsed=elapsed
            )
        inference_seconds = body.get("inference_seconds")
        if (
            not isinstance(inference_seconds, (float, int))
            or not 0 < inference_seconds <= elapsed + 1
        ):
            raise DecisionProviderError(
                "Invalid local inference timing", raw=body, elapsed=elapsed
            )
        body["http_seconds"] = elapsed
        body["runtime"] = {
            key: body["runtime"].get(key)
            for key in ("arch", "backend", "gpu", "stateCache")
        }
        return self.normalize(case, body, self.provider, inference_seconds)
