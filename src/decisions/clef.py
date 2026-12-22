"""Call hosted Cloudflare Clef or a revision-pinned local checkpoint."""

import hashlib
import json
import os
import re
import time
from pathlib import Path

import requests

from .adapters import (
    DecisionAdapter,
    DecisionProviderError,
    estimate_cost,
    normalize_answer,
)

CLEF_MODELS = {
    "clef": "Cloudflare/clef",
    "clef-flash": "Cloudflare/clef-flash",
}
CLEF_REVISION_PATTERN = re.compile(r"[0-9a-fA-F]{40}\Z")
CLEF_PRICING = (
    "Cloudflare Clef local inference cost is unmeasured; zero is a storage "
    "placeholder, not a price."
)
CLOUDFLARE_MODEL_PATHS = {
    "clef": "@cf/cloudflare/clef",
    "clef-flash": "@cf/cloudflare/clef-flash",
}
CLOUDFLARE_PRICING = {
    "clef": "Cloudflare Workers AI Clef published input-only rate as of 2026-10-13: $0.24/M tokens; no output-token rate.",
    "clef-flash": "Cloudflare Workers AI Clef Flash published input-only rate as of 2026-10-13: $0.038/M tokens; no output-token rate.",
}
CLOUDFLARE_BASE_URL = "https://api.cloudflare.com/client/v4/accounts"


def read_cloudflare_env_file(path):
    """Read plain KEY=value credentials without evaluating shell syntax."""
    values = {}
    allowed = {"CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"}
    for line_number, line in enumerate(
        Path(path).expanduser().read_text().splitlines(), 1
    ):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key, separator, value = stripped.partition("=")
        key = key.strip()
        if not separator or not key:
            raise ValueError(f"Invalid Cloudflare env file line {line_number}")
        if key not in allowed:
            continue
        value = value.strip()
        if value.startswith(("'", '"')):
            if len(value) < 2 or value[-1] != value[0]:
                raise ValueError(
                    f"Invalid quoted value on Cloudflare env file line {line_number}"
                )
            value = value[1:-1]
        if not value:
            raise ValueError(
                f"Empty credential on Cloudflare env file line {line_number}"
            )
        if key in values:
            raise ValueError(f"Duplicate {key} in Cloudflare env file")
        values[key] = value
    return values


def _cloudflare_credentials(api_token=None, account_id=None, env_file=None):
    file_values = read_cloudflare_env_file(env_file) if env_file else {}
    api_token = (
        api_token
        or os.environ.get("CLOUDFLARE_API_TOKEN")
        or file_values.get("CLOUDFLARE_API_TOKEN")
    )
    account_id = (
        account_id
        or os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        or file_values.get("CLOUDFLARE_ACCOUNT_ID")
    )
    if not api_token or not account_id:
        raise ValueError(
            "Cloudflare Workers AI requires CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID"
        )
    api_token, account_id = api_token.strip(), account_id.strip()
    if not re.fullmatch(r"[a-fA-F0-9]{32}", account_id):
        raise ValueError("CLOUDFLARE_ACCOUNT_ID must be a 32-character hex ID")
    return api_token, account_id


class ClefDecisionAdapter:
    """Verify the local server identity before a Decisions V1 run is reserved."""

    provider = "cloudflare"

    def __init__(
        self,
        model,
        revision,
        *,
        endpoint="http://127.0.0.1:8768",
        quantization="nf4",
        timeout=60,
    ):
        if model not in CLEF_MODELS:
            raise ValueError(f"Unknown Cloudflare Clef model: {model}")
        if quantization not in {"nf4", "bf16"}:
            raise ValueError("Clef quantization must be nf4 or bf16")
        if not isinstance(revision, str) or not CLEF_REVISION_PATTERN.fullmatch(
            revision
        ):
            raise ValueError("--clef-revision must be a 40-character commit hash")

        self.api_model = CLEF_MODELS[model]
        self.response_model = self.api_model
        model_suffix = f":{quantization}"
        self.model = f"cloudflare/{model}{model_suffix}"
        self.quantization = quantization
        self.pinned_revision = revision.lower()
        self.base_url = endpoint.rstrip("/")
        self.health_endpoint = f"{self.base_url}/health"
        self.endpoint = f"{self.base_url}/v1/systemone"
        self.timeout = timeout

        health = self._read_health()
        self.run_settings = {
            "local_inference": {
                "model": health["model"],
                "revision": health["revision"],
                "pinned_revision": self.pinned_revision,
                "quantization": health["quantization"],
                "max_length": health["max_length"],
                "gpu": health["gpu"],
                "runtime": health["runtime"],
                "probability_precision": "native four decimal places",
                "pricing_basis": CLEF_PRICING,
            },
            "pricing_basis": CLEF_PRICING,
        }

    def _read_health(self):
        try:
            response = requests.get(self.health_endpoint, timeout=10)
        except requests.RequestException as error:
            raise ValueError(
                f"Could not reach the local Clef health endpoint: {type(error).__name__}"
            ) from error
        if not response.ok:
            raise ValueError(f"Clef health returned HTTP {response.status_code}")
        try:
            health = response.json()
        except ValueError as error:
            raise ValueError("Clef health did not return valid JSON") from error
        if not isinstance(health, dict):
            raise ValueError("Clef health must be a JSON object")
        if health.get("status") != "ok":
            raise ValueError("The local Clef server is not healthy")
        if health.get("model") != self.api_model:
            raise ValueError("Clef health model does not match the requested model")
        actual_revision = health.get("revision")
        if (
            not isinstance(actual_revision, str)
            or not CLEF_REVISION_PATTERN.fullmatch(actual_revision)
            or actual_revision.lower() != self.pinned_revision
        ):
            raise ValueError("Clef health revision does not match --clef-revision")
        if health.get("quantization") != self.quantization:
            raise ValueError(
                "Clef health quantization does not match --clef-quantization"
            )
        max_length = health.get("max_length")
        if (
            isinstance(max_length, bool)
            or not isinstance(max_length, int)
            or max_length <= 0
        ):
            raise ValueError("Clef health max_length must be a positive integer")
        for key in ("gpu", "runtime"):
            if key not in health or health[key] in (None, "", {}, []):
                raise ValueError(f"Clef health is missing its {key} details")
        return {
            key: health[key]
            for key in (
                "model",
                "revision",
                "quantization",
                "max_length",
                "gpu",
                "runtime",
            )
        }

    def payload(self, case):
        return DecisionAdapter.payload(self, case)

    def validate_continuation(self, previous_metadata):
        previous = previous_metadata.get("local_inference")
        if not isinstance(previous, dict):
            raise ValueError(
                "Cannot continue Clef without saved local inference identity"
            )
        current = self.run_settings["local_inference"]
        for key in ("model", "quantization"):
            if previous.get(key) != current[key]:
                raise ValueError(
                    f"Cannot continue Clef: saved {key} does not match the live identity"
                )
        for key in ("revision", "pinned_revision"):
            old_revision = previous.get(key)
            current_revision = current[key]
            if (
                not isinstance(old_revision, str)
                or not isinstance(current_revision, str)
                or old_revision.lower() != current_revision.lower()
            ):
                raise ValueError(
                    "Cannot continue Clef: saved revision does not match the live identity"
                )

    def _validate_response_identity(self, body):
        if not isinstance(body, dict) or body.get("model") != self.response_model:
            raise DecisionProviderError(
                "Response model does not match the pinned model",
                raw=body if isinstance(body, dict) else None,
            )
        inference = body.get("inference")
        if (
            not isinstance(inference, dict)
            or not isinstance(inference.get("revision"), str)
            or inference["revision"].lower() != self.pinned_revision
            or inference.get("quantization") != self.quantization
            or inference.get("input_truncated") is not False
        ):
            raise DecisionProviderError(
                "Response inference identity does not match the pinned Clef runtime",
                raw=body,
            )

    def normalize(self, case, body, provider=None, elapsed=0, attempts=1):
        self._validate_response_identity(body)
        if provider not in (None, self.provider):
            raise DecisionProviderError("Response provider does not match Clef")
        return normalize_answer(
            case, body, self.provider, elapsed=elapsed, attempts=attempts
        )

    @staticmethod
    def estimate_cost(body):
        return estimate_cost(body, "cloudflare")

    def evaluate(self, case):
        started = time.perf_counter()
        response = requests.post(
            self.endpoint, json=self.payload(case), timeout=self.timeout
        )
        elapsed = time.perf_counter() - started
        try:
            body = response.json()
        except ValueError as error:
            raise DecisionProviderError(
                "Local Clef returned invalid JSON",
                elapsed=elapsed,
            ) from error
        if not response.ok:
            detail = (
                body.get("error", response.text[:500])
                if isinstance(body, dict)
                else response.text[:500]
            )
            raise DecisionProviderError(
                f"Local Clef HTTP {response.status_code}: {detail}",
                raw=body if isinstance(body, dict) else None,
                elapsed=elapsed,
            )
        try:
            return self.normalize(case, body, self.provider, elapsed, 1)
        except DecisionProviderError as error:
            error.raw = body
            error.elapsed = elapsed
            raise
        except (KeyError, TypeError, IndexError) as error:
            raise DecisionProviderError(
                f"Malformed provider response: {type(error).__name__}",
                raw=body,
                elapsed=elapsed,
            ) from error


class CloudflareWorkersAIDecisionAdapter:
    """Call Cloudflare's hosted Workers AI Clef native decision endpoint."""

    provider = "cloudflare_workers_ai"

    def __init__(
        self,
        model,
        *,
        api_token=None,
        account_id=None,
        env_file=None,
        timeout=60,
        max_attempts=3,
    ):
        if model not in CLOUDFLARE_MODEL_PATHS:
            raise ValueError(f"Unknown Cloudflare Clef model: {model}")
        if not 1 <= max_attempts <= 5:
            raise ValueError("Cloudflare retry budget must be between one and five")
        self.api_token, self.account_id = _cloudflare_credentials(
            api_token, account_id, env_file
        )
        self.model_selector = model
        self.api_model = CLOUDFLARE_MODEL_PATHS[model]
        self.response_model = model
        self.model = f"cloudflare/{model}"
        self.endpoint = (
            f"{CLOUDFLARE_BASE_URL}/{self.account_id}/ai/run/{self.api_model}"
        )
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.account_fingerprint = hashlib.sha256(
            self.account_id.encode("utf-8")
        ).hexdigest()
        self.run_settings = {
            "endpoint": f"{CLOUDFLARE_BASE_URL}/{{account_id}}/ai/run/{self.api_model}",
            "hosted_inference": {
                "transport": self.provider,
                "model_alias": self.model_selector,
                "account_fingerprint_sha256": self.account_fingerprint,
                "model_identity_limit": "Cloudflare hosted model aliases may change; the API does not expose an immutable weights revision.",
                "probability_precision": "native four decimal places",
            },
            "model_identity_limit": "Cloudflare hosted model aliases may change; the API does not expose an immutable weights revision.",
            "pricing_basis": CLOUDFLARE_PRICING[model],
        }

    def payload(self, case):
        payload = DecisionAdapter.payload(self, case)
        payload["model"] = self.model_selector
        return payload

    def request_headers(self):
        return {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    def validate_continuation(self, previous_metadata):
        previous = previous_metadata.get("hosted_inference")
        if not isinstance(previous, dict):
            raise ValueError(
                "Cannot continue hosted Clef without saved Cloudflare inference identity"
            )
        current = self.run_settings["hosted_inference"]
        for key in ("transport", "model_alias", "account_fingerprint_sha256"):
            if previous.get(key) != current[key]:
                raise ValueError(
                    f"Cannot continue hosted Clef: saved {key} does not match the current endpoint identity"
                )

    @staticmethod
    def estimate_cost(body):
        return estimate_cost(body, "cloudflare_workers_ai")

    def _safe_response(self, body):
        def redact(value):
            if isinstance(value, str):
                return value.replace(self.api_token, "[REDACTED]")
            if isinstance(value, list):
                return [redact(item) for item in value]
            if isinstance(value, dict):
                return {key: redact(item) for key, item in value.items()}
            return value

        return redact(body) if isinstance(body, dict) else {}

    @staticmethod
    def _error_detail(body):
        errors = body.get("errors", []) if isinstance(body, dict) else []
        messages = body.get("messages", []) if isinstance(body, dict) else []
        entries = [*errors, *messages]
        details = []
        for item in entries:
            if isinstance(item, dict):
                code = item.get("code")
                message = item.get("message")
                if message:
                    details.append(
                        f"code {code}: {message}" if code is not None else str(message)
                    )
        return "; ".join(details)[:500]

    @staticmethod
    def _is_quota_error(body):
        errors = body.get("errors", []) if isinstance(body, dict) else []
        return any(
            isinstance(item, dict) and str(item.get("code")) == "3036"
            for item in errors
        )

    def normalize(self, case, body, provider=None, elapsed=0, attempts=1):
        if provider not in (None, self.provider):
            raise DecisionProviderError("Response provider does not match Cloudflare")
        if not isinstance(body, dict) or body.get("model") != self.response_model:
            raise DecisionProviderError(
                "Response model does not match the requested Cloudflare alias",
                raw=body if isinstance(body, dict) else None,
            )
        provenance = body.get("cloudflare_response")
        if not isinstance(provenance, dict) or provenance.get("success") is not True:
            raise DecisionProviderError(
                "Cloudflare response provenance is missing or unsuccessful",
                raw=body,
            )

        return normalize_answer(
            case, body, self.provider, elapsed=elapsed, attempts=attempts
        )

    def evaluate(self, case):
        started = time.perf_counter()
        for attempt in range(1, self.max_attempts + 1):
            payload = self.payload(case)
            payload_size = len(
                json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(
                    "utf-8"
                )
            )
            if payload_size > 23_552:
                raise DecisionProviderError(
                    "Cloudflare Workers AI request exceeds the conservative 23,552-byte payload limit",
                    elapsed=time.perf_counter() - started,
                    attempts=attempt - 1,
                )
            try:
                response = requests.post(
                    self.endpoint,
                    json=payload,
                    headers=self.request_headers(),
                    timeout=self.timeout,
                )
            except requests.RequestException as error:
                raise DecisionProviderError(
                    f"Cloudflare Workers AI request failed: {type(error).__name__}",
                    elapsed=time.perf_counter() - started,
                    attempts=attempt,
                ) from error
            try:
                envelope = response.json()
            except ValueError as error:
                raise DecisionProviderError(
                    "Cloudflare Workers AI returned invalid JSON",
                    elapsed=time.perf_counter() - started,
                    attempts=attempt,
                ) from error
            safe_envelope = self._safe_response(envelope)
            retryable = response.status_code in {429, 503, 529}
            if (
                retryable
                and attempt < self.max_attempts
                and not self._is_quota_error(envelope)
            ):
                try:
                    delay = float(
                        response.headers.get("retry-after", min(2**attempt, 8))
                    )
                except (AttributeError, TypeError, ValueError):
                    delay = min(2**attempt, 8)
                time.sleep(max(0, min(delay, 8)))
                continue
            if (
                not response.ok
                or not isinstance(envelope, dict)
                or envelope.get("success") is not True
            ):
                detail = self._error_detail(safe_envelope)
                if self._is_quota_error(safe_envelope):
                    message = "Cloudflare Workers AI daily free-quota limit (code 3036)"
                else:
                    message = f"Cloudflare Workers AI HTTP {response.status_code}"
                if detail:
                    message = f"{message}: {detail}"
                raise DecisionProviderError(
                    message,
                    raw=safe_envelope,
                    elapsed=time.perf_counter() - started,
                    attempts=attempt,
                )
            result = safe_envelope.get("result")
            if not isinstance(result, dict):
                raise DecisionProviderError(
                    "Cloudflare Workers AI response is missing its result object",
                    raw=safe_envelope,
                    elapsed=time.perf_counter() - started,
                    attempts=attempt,
                )
            # Retain the unwrapped native result for continuation and attach
            # only the provider's response-side envelope metadata.
            body = {
                **result,
                "cloudflare_response": {
                    "success": safe_envelope.get("success"),
                    "errors": safe_envelope.get("errors", []),
                    "messages": safe_envelope.get("messages", []),
                },
            }
            elapsed = time.perf_counter() - started
            try:
                return self.normalize(case, body, self.provider, elapsed, attempt)
            except DecisionProviderError as error:
                error.raw = body
                error.elapsed = elapsed
                error.attempts = attempt
                raise
            except (KeyError, TypeError, IndexError) as error:
                raise DecisionProviderError(
                    f"Malformed Cloudflare Workers AI response: {type(error).__name__}",
                    raw=body,
                    elapsed=elapsed,
                    attempts=attempt,
                ) from error
        raise DecisionProviderError("Cloudflare Workers AI retry budget exhausted")
