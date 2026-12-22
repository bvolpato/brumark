"""LLM client for interacting with OpenAI-compatible chat APIs."""

import os
import re
import socket
import time
import json
import random
import threading
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Optional, Dict, Any, Union, List
import requests
from anthropic.lib.credentials import CredentialsFile
from httpx2 import Timeout
from urllib3.connection import HTTPConnection
from urllib3.exceptions import ConnectTimeoutError, NewConnectionError
import google.auth
from google.auth.transport.requests import AuthorizedSession
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from openai import APIConnectionError, APIError, APIStatusError, APITimeoutError, OpenAI

from .benchmark_policy import VERTEX_BENCHMARK_MODELS
from .benchmark_version import CURRENT_BENCHMARK_VERSION
from .codex_oauth import codex_headers, get_codex_access_token, stream_codex_response
from .pricing import estimate_usage_cost, load_model_pricing_data


class ModelNotFoundError(Exception):
    """Raised when a model does not exist on the API."""


class ProviderQuotaError(Exception):
    """Raised when provider account quota or balance is exhausted."""


class IncompleteResponseError(Exception):
    """Raised when provider ends response before emitting complete output."""

    def __init__(
        self,
        reason: str,
        usage: Optional[Dict[str, Any]] = None,
        content: str = "",
        tool_calls: Optional[List[Dict[str, Any]]] = None,
    ):
        super().__init__(f"Model API returned incomplete output: {reason}")
        self.reason = reason
        self.usage = usage or {}
        self.content = content
        self.tool_calls = tool_calls or []


class _OpenAIOverloadError(IncompleteResponseError):
    """OpenAI explicitly rejected this request without reported output or usage."""

    def __init__(self, reason: str, retry_after: str | None = None):
        super().__init__(reason)
        self.retry_after = retry_after


# OpenRouter model names that should be routed directly through Fireworks.
FIREWORKS_MODELS = {
    "moonshotai/kimi-k2.5": "accounts/fireworks/models/kimi-k2p5",
    "moonshotai/kimi-k2.6": "accounts/fireworks/routers/kimi-k2p6-turbo",
    "qwen/qwen3.6-plus": "accounts/fireworks/models/qwen3p6-plus",
    "minimax/minimax-m2.7": "accounts/fireworks/models/minimax-m2p7",
    "z-ai/glm-5.1": "accounts/fireworks/models/glm-5p1",
    "deepseek/deepseek-v4-pro": "accounts/fireworks/models/deepseek-v4-pro",
    "minimax/minimax-m2.5": "accounts/fireworks/models/minimax-m2p5",
}

FIREWORKS_API_KEY_ENV_BY_MODEL = {
    "moonshotai/kimi-k2.6": ("FIREWORKS_FIREPASS_KEY",),
}

ANTHROPIC_REASONING_EFFORTS = ("low", "medium", "high", "xhigh", "max")
GPT_5_MINI_REASONING_EFFORTS = ("minimal", "low", "medium", "high")
GPT_54_MINI_REASONING_EFFORTS = ("none", "low", "medium", "high", "xhigh")
GPT_54_NANO_REASONING_EFFORTS = ("none", "low", "medium", "high", "xhigh")
GPT_6_REASONING_EFFORTS = ("none", "low", "medium", "high", "xhigh", "max")
OPENAI_GPT_6_REASONING_MODELS = {
    f"openai/{model}:{effort}": model
    for model in ("gpt-6-sol", "gpt-6-luna")
    for effort in GPT_6_REASONING_EFFORTS
}
OPENAI_PUBLIC_REASONING_EFFORTS_BY_MODEL = {
    "gpt-6.1-sol": ("low", "medium", "high", "xhigh", "max"),
    "gpt-6.1-terra": ("none", "low", "medium", "high", "xhigh", "max"),
    "gpt-6.2-astra": ("low", "medium", "high", "xhigh", "max"),
    "gpt-6.2-sol": ("low", "medium", "high", "xhigh", "max"),
}
OPENAI_PUBLIC_REASONING_MODELS = {
    f"openai/{model}:{effort}": model
    for model, efforts in OPENAI_PUBLIC_REASONING_EFFORTS_BY_MODEL.items()
    for effort in efforts
}
CODEX_GPT_54_REASONING_EFFORTS = ("low", "medium", "high", "xhigh")
CODEX_GPT_54_MINI_REASONING_EFFORTS = ("low", "medium", "high", "xhigh")
CODEX_GPT_55_REASONING_EFFORTS = ("low", "medium", "high", "xhigh")
XAI_REASONING_EFFORTS = (
    "minimal",
    "low",
    "medium",
    "high",
    "xhigh",
    "max",
)
XAI_GROK_47_REASONING_EFFORTS = ("low", "medium", "high", "xhigh")
XAI_GROK_46_REASONING_EFFORTS = ("low", "medium", "high", "xhigh")
META_MUSE_11_REASONING_EFFORTS = ("minimal", "low", "medium", "high", "xhigh")
META_MUSE_13_REASONING_EFFORTS = ("low", "medium", "high", "xhigh")
TENCENT_HY3_REASONING_EFFORTS = ("low", "high")
DEEPSEEK_V4_REASONING_EFFORTS = ("low", "high", "max")
DEEPSEEK_V4_REASONING_MODELS = {
    **{
        f"deepseek/deepseek-v4-flash-0731:{effort}": "deepseek/deepseek-v4-flash-0731"
        for effort in DEEPSEEK_V4_REASONING_EFFORTS
    },
    **{
        f"deepseek/deepseek-v4-pro-0813:{effort}": "deepseek/deepseek-v4-pro-0813"
        for effort in DEEPSEEK_V4_REASONING_EFFORTS
    },
    **{
        f"deepseek/deepseek-v4.1-flash:{effort}": "deepseek/deepseek-v4.1-flash"
        for effort in DEEPSEEK_V4_REASONING_EFFORTS
    },
}
OPENROUTER_JUDGE_MODELS = {
    "openrouter/openai/gpt-6-luna:low": "openai/gpt-6-luna",
}
BASETEN_DIRECT_BASE_URL = "https://inference.baseten.co/v1"
BASETEN_API_KEY_ENV = "BASETEN_API_KEY"
BASETEN_DIRECT_MODELS = {
    "baseten/deepseek-ai/DeepSeek-V4.1-Flash:max": "deepseek-ai/DeepSeek-V4.1-Flash",
    "baseten/zai-org/GLM-5.3:max": "zai-org/GLM-5.3",
    "baseten/zai-org/GLM-5.3-Flash:max": "zai-org/GLM-5.3-Flash",
}
BASETEN_DIRECT_MAX_OUTPUT_TOKENS = 32_768
GEMINI_THINKING_LEVELS = {
    alias: alias.rsplit(":", 1)[1].upper()
    for alias in (
        *(
            f"google/{model}:{effort}"
            for model in ("gemini-4-neon", "gemini-4-carbon", "gemini-4-argon")
            for effort in ("low", "medium", "high")
        ),
        *VERTEX_BENCHMARK_MODELS,
    )
}
GEMINI_CHAT_MODELS = frozenset(VERTEX_BENCHMARK_MODELS)
VERTEX_SINGLE_SEGMENT_TOKENS = 65_536
ANTHROPIC_MODELS = {
    **{
        f"anthropic/sonnet-5:{effort}": "claude-sonnet-5"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"anthropic/opus-5:{effort}": "claude-opus-5"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"anthropic/sonnet-5.5:{effort}": "claude-sonnet-5-5"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"anthropic/opus-5.5:{effort}": "claude-opus-5-5"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"anthropic/mythos-5.2:{effort}": "claude-mythos-5-2"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"anthropic/fable-5.2:{effort}": "claude-fable-5-2"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"anthropic/haiku-5.5:{effort}": "claude-haiku-5-5"
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    "anthropic/haiku-4.5": "claude-haiku-4-5",
}
# Haiku 4.5 rejects adaptive thinking and output_config.effort, so its payload sends neither.
ANTHROPIC_MODELS_WITHOUT_THINKING_CONTROLS = frozenset({"anthropic/haiku-4.5"})

OPENAI_RESPONSES_MODELS = {
    **{
        f"openai/gpt-5-mini:{effort}": "gpt-5-mini"
        for effort in GPT_5_MINI_REASONING_EFFORTS
    },
    "openai/gpt-5.4": "gpt-5.4",
    **{
        f"openai/gpt-5.4-mini:{effort}": "gpt-5.4-mini"
        for effort in GPT_54_MINI_REASONING_EFFORTS
    },
    **{
        f"openai/gpt-5.4-nano:{effort}": "gpt-5.4-nano"
        for effort in GPT_54_NANO_REASONING_EFFORTS
    },
    "openai/gpt-5.5": "gpt-5.5",
    "openai/gpt-6.1-sol": "gpt-6.1-sol",
    "openai/gpt-6.1-terra": "gpt-6.1-terra",
    **OPENAI_PUBLIC_REASONING_MODELS,
    **OPENAI_GPT_6_REASONING_MODELS,
    **{
        f"openai/{model}:{effort}": model
        for model in ("gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna")
        for effort in ("low", "medium", "high", "xhigh", "max")
    },
}
CODEX_RESPONSES_MODELS = {
    **{
        f"codex/gpt-5.4:{effort}": "gpt-5.4"
        for effort in CODEX_GPT_54_REASONING_EFFORTS
    },
    **{
        f"codex/gpt-5.4-mini:{effort}": "gpt-5.4-mini"
        for effort in CODEX_GPT_54_MINI_REASONING_EFFORTS
    },
    **{
        f"codex/gpt-5.5:{effort}": "gpt-5.5"
        for effort in CODEX_GPT_55_REASONING_EFFORTS
    },
    "codex/gpt-5.6-luna:low": "gpt-5.6-luna",
    "codex/gpt-6-luna:low": "gpt-6-luna",
}
XAI_RESPONSES_MODELS = {
    "xai/grok-4.7": "grok-4.7",
    **{f"xai/grok-4.7:{effort}": "grok-4.7" for effort in XAI_GROK_47_REASONING_EFFORTS},
    "xai/grok-4.6": "grok-4.6",
    **{f"xai/grok-4.6:{effort}": "grok-4.6" for effort in XAI_GROK_46_REASONING_EFFORTS},
    "xai/grok-4.5": "grok-4.5",
    **{f"xai/grok-4.5:{effort}": "grok-4.5" for effort in XAI_REASONING_EFFORTS},
    "xai/grok-4.20": "grok-4.20",
    "xai/grok-4.3": "grok-4.3",
}
META_RESPONSES_MODELS = {
    **{
        f"meta/muse-spark-1.1:{effort}": "muse-spark-1.1"
        for effort in META_MUSE_11_REASONING_EFFORTS
    },
    **{
        f"meta/muse-spark-1.3:{effort}": "muse-spark-1.3-contributor"
        for effort in META_MUSE_13_REASONING_EFFORTS
    },
}
CODE_INTERPRETER_SUFFIX = ":code"
CODE_INTERPRETER_PTC_SUFFIX = ":code-ptc"
OPENAI_API_KEY_ENVS = ("OPENAI_API_KEY", "OPENAI_KEY")
ANTHROPIC_API_KEY_ENV = "ANTHROPIC_API_KEY"
XAI_API_KEY_ENV = "XAI_API_KEY"
OPENAI_RESPONSES_REASONING_EFFORTS = frozenset(
    {"none", "minimal", "low", "medium", "high", "xhigh", "max"}
)
FORCED_REASONING_EFFORT_BY_MODEL = {
    **{
        f"anthropic/{model}:{effort}": effort
        for model in (
            "sonnet-5",
            "opus-5",
            "sonnet-5.5",
            "opus-5.5",
            "mythos-5.2",
            "fable-5.2",
            "haiku-5.5",
        )
        for effort in ANTHROPIC_REASONING_EFFORTS
    },
    **{
        f"openai/gpt-5-mini:{effort}": effort for effort in GPT_5_MINI_REASONING_EFFORTS
    },
    **{
        f"openai/gpt-5.4-mini:{effort}": effort
        for effort in GPT_54_MINI_REASONING_EFFORTS
    },
    **{f"codex/gpt-5.4:{effort}": effort for effort in CODEX_GPT_54_REASONING_EFFORTS},
    **{
        f"codex/gpt-5.4-mini:{effort}": effort
        for effort in CODEX_GPT_54_MINI_REASONING_EFFORTS
    },
    **{f"codex/gpt-5.5:{effort}": effort for effort in CODEX_GPT_55_REASONING_EFFORTS},
    "codex/gpt-5.6-luna:low": "low",
    "codex/gpt-6-luna:low": "low",
    **{f"xai/grok-4.7:{effort}": effort for effort in XAI_GROK_47_REASONING_EFFORTS},
    **{f"xai/grok-4.6:{effort}": effort for effort in XAI_GROK_46_REASONING_EFFORTS},
    **{f"xai/grok-4.5:{effort}": effort for effort in XAI_REASONING_EFFORTS},
    **{
        f"meta/muse-spark-1.1:{effort}": effort
        for effort in META_MUSE_11_REASONING_EFFORTS
    },
    **{
        f"meta/muse-spark-1.3:{effort}": effort
        for effort in META_MUSE_13_REASONING_EFFORTS
    },
    **{
        f"openai/gpt-5.4-nano:{effort}": effort
        for effort in GPT_54_NANO_REASONING_EFFORTS
    },
    **{model: model.rsplit(":", 1)[1] for model in DEEPSEEK_V4_REASONING_MODELS},
    **{model: model.rsplit(":", 1)[1] for model in OPENROUTER_JUDGE_MODELS},
    **{model: model.rsplit(":", 1)[1] for model in BASETEN_DIRECT_MODELS},
    **{
        model: model.rsplit(":", 1)[1]
        for model in OPENAI_GPT_6_REASONING_MODELS
    },
    **{model: model.rsplit(":", 1)[1] for model in OPENAI_PUBLIC_REASONING_MODELS},
    **{model: model.rsplit(":", 1)[1] for model in GEMINI_THINKING_LEVELS},
    **{
        f"openai/{model}:{effort}": effort
        for model in ("gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna")
        for effort in ("low", "medium", "high", "xhigh", "max")
    },
    "tencent/hy3:free": "none",
    **{f"tencent/hy3:{effort}": effort for effort in TENCENT_HY3_REASONING_EFFORTS},
}
MAX_OUTPUT_TOKENS_BY_MODEL = {
    **{model: 128_000 for model in FORCED_REASONING_EFFORT_BY_MODEL},
    **{model: 65_536 for model in GEMINI_CHAT_MODELS},
    **{
        model: 32_000
        for model, api_model in META_RESPONSES_MODELS.items()
        if api_model == "muse-spark-1.3-contributor"
    },
    **{model: BASETEN_DIRECT_MAX_OUTPUT_TOKENS for model in BASETEN_DIRECT_MODELS},
    "anthropic/haiku-4.5": 64_000,
    **{
        alias: limit
        for model, limit in {
            "cohere/north-mini-code": 64_000,
            "dots-studio/dots-3-note-preview": 460_800,
            "google/gemma-4-26b-a4b-it": 32_768,
            "google/gemma-4-31b-it": 32_768,
            "liquid/lfm-2.5-2.6b": 8_192,
            "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": 65_536,
            "nvidia/nemotron-3-ultra-550b-a55b": 65_536,
            "nvidia/nemotron-3.5-lightning": 65_536,
            "nvidia/nemotron-3.5-super-vl": 131_072,
            "recursive/flint-v1.0": 235_929,
            "xingchen-agi/xing4.0-29b-a4b": 235_929,
        }.items()
        for alias in (model, f"{model}:free")
    },
}
DEFAULT_OPENAI_RESPONSES_REASONING_EFFORT = "xhigh"
DEFAULT_OPENAI_RESPONSES_PROMPT_CACHE_KEY = f"brumark-{CURRENT_BENCHMARK_VERSION}"
DEFAULT_OPENAI_RESPONSES_PROMPT_CACHE_RETENTION = "24h"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
XAI_BASE_URL = "https://api.x.ai/v1"
META_RESPONSES_BASE_URL = "https://api.meta.ai/v1"
FIREWORKS_BASE_URL = "https://api.fireworks.ai/inference/v1"
ANTHROPIC_BASE_URL = "https://api.anthropic.com/v1"
CEREBRAS_BASE_URL = "https://api.cerebras.ai/v1"
STREAM_IDLE_TIMEOUT_SECONDS = 600
GEMINI_ARGON_STREAM_IDLE_TIMEOUT_SECONDS = 1800
ANTHROPIC_VERSION = "2023-06-01"
ANTHROPIC_OAUTH_BETA = "oauth-2025-04-20"
ANTHROPIC_TASK_BUDGET_BETA = "task-budgets-2026-03-13"
ANTHROPIC_TASK_BUDGET_MIN_TOKENS = 20_000
CHAT_STREAM_ADMISSION_STATUS_CODES = frozenset({429, 503, 529})
CHAT_STREAM_ADMISSION_RETRIES = 8
ANTHROPIC_ADMISSION_STATUS_CODES = frozenset({429, 529})
ANTHROPIC_ADMISSION_RETRIES = 8
OPENAI_OVERLOAD_RETRIES = 8
# Wait this long in total for the network to return before a request fails.
NETWORK_RETRY_BUDGET_SECONDS = 1800
NETWORK_RETRY_INITIAL_WAIT_SECONDS = 5
NETWORK_RETRY_MAX_WAIT_SECONDS = 60
GEMINI_API_KEY_ENV = "GEMINI_API_KEY"
CEREBRAS_API_KEY_ENV = "CEREBRAS_API_KEY"
META_MODEL_API_KEY_ENV = "META_MODEL_API_KEY"
DEFAULT_SERVICE_TIER = "flex"
OPENROUTER_FREE_MODEL_ALIASES: frozenset[str] = frozenset()
TENCENT_HY3_API_MODEL = "tencent/hy3:free"
TENCENT_HY3_REASONING_MODELS = frozenset(
    f"tencent/hy3:{effort}" for effort in TENCENT_HY3_REASONING_EFFORTS
)
OPENROUTER_REASONING_MODELS = frozenset(
    {
        "deepseek/deepseek-v4-flash",
        "deepseek/deepseek-v4-pro",
        *DEEPSEEK_V4_REASONING_MODELS,
        *OPENROUTER_JUDGE_MODELS,
        *TENCENT_HY3_REASONING_MODELS,
    }
)
CEREBRAS_REASONING_MODELS = frozenset({"cerebras/gemma-4-31b"})
CEREBRAS_RATE_LIMIT_RETRIES = 3
CEREBRAS_REASONING_EFFORT_BY_REQUEST = {
    "none": "none",
    "minimal": "low",
    "low": "low",
    "medium": "medium",
    "high": "high",
    "xhigh": "high",
    "max": "high",
}
_DISABLED_API_KEYS: dict[str, dict[str, str]] = {}
_KEY_DISABLE_STATUS_CODES = {401, 403, 429}
_KEY_DISABLE_MESSAGE_PATTERNS = (
    "api key not valid",
    "api_key_invalid",
    "api key expired",
    "invalid api key",
    "invalid key",
    "unauthorized",
    "permission denied",
    "forbidden",
    "quota exceeded",
    "quota_exceeded",
    "resource exhausted",
    "resource_exhausted",
    "rate limit",
    "rate_limit",
    "too many requests",
    "billing",
    "credit",
    "insufficient",
)

_TRANSIENT_ERROR_MESSAGE_PATTERNS = (
    "deadline_exceeded",
    "deadline exceeded",
    "deadline expired",
    "service unavailable",
    "temporarily unavailable",
    "high demand",
    "upstream error",
    "internal error",
    "cancelled",
)
_OPENAI_RATE_LIMIT_HEADERS = (
    "retry-after",
    "x-request-id",
    "x-ratelimit-limit-requests",
    "x-ratelimit-remaining-requests",
    "x-ratelimit-reset-requests",
    "x-ratelimit-limit-tokens",
    "x-ratelimit-remaining-tokens",
    "x-ratelimit-reset-tokens",
)


def _load_local_env() -> None:
    """Load repo .env values without overriding the process environment."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


def _first_env_value(names: tuple[str, ...]) -> tuple[Optional[str], Optional[str]]:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value, name
    return None, None


def _csv_keys(raw: str) -> list[str]:
    return [key.strip() for key in raw.split(",") if key.strip()]


def _pick_key_from_csv(raw: str, env_name: str) -> str:
    keys = [key.strip() for key in raw.split(",") if key.strip()]
    if not keys:
        raise ValueError(f"API key must be provided or set in {env_name} env var")
    return random.choice(keys)


def _disabled_keys(env_name: str) -> dict[str, str]:
    return _DISABLED_API_KEYS.setdefault(env_name, {})


def _available_keys_from_env(env_name: str, raw: Optional[str] = None) -> list[str]:
    if raw is None:
        raw = os.environ.get(env_name, "")
    keys = _csv_keys(raw)
    disabled = _disabled_keys(env_name)
    return [key for key in keys if key not in disabled]


def _pick_session_key_from_env(env_name: str, raw: Optional[str] = None) -> str:
    if raw is None:
        raw = os.environ.get(env_name, "")
    keys = _csv_keys(raw)
    if not keys:
        raise ValueError(f"API key must be provided or set in {env_name} env var")

    available = _available_keys_from_env(env_name, raw)
    if not available:
        disabled = _disabled_keys(env_name)
        reasons = "; ".join(
            f"key {keys.index(key) + 1}: {reason}"
            for key, reason in disabled.items()
            if key in keys
        )
        raise ValueError(
            f"All {len(keys)} key(s) in {env_name} were disabled for this session"
            + (f": {reasons}" if reasons else "")
        )

    return random.choice(available)


def _pick_openrouter_key(api_key: Optional[str]) -> str:
    raw = api_key or os.environ.get("OPENROUTER_API_KEY", "")
    return _pick_session_key_from_env("OPENROUTER_API_KEY", raw)


def _pick_openai_key() -> tuple[str, str]:
    for env_name in OPENAI_API_KEY_ENVS:
        if _csv_keys(os.environ.get(env_name, "")):
            return _pick_session_key_from_env(env_name), env_name
    expected = " or ".join(OPENAI_API_KEY_ENVS)
    raise ValueError(f"Direct OpenAI Responses API requires {expected} env var")


class _KeepAliveHTTPAdapter(requests.adapters.HTTPAdapter):
    @staticmethod
    def _socket_options():
        options = list(HTTPConnection.default_socket_options)
        options.append((socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1))
        idle_option = getattr(socket, "TCP_KEEPIDLE", None) or getattr(
            socket, "TCP_KEEPALIVE", None
        )
        if idle_option is not None:
            options.append((socket.IPPROTO_TCP, idle_option, 15))
        return options

    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        pool_kwargs.setdefault("socket_options", self._socket_options())
        return super().init_poolmanager(connections, maxsize, block=block, **pool_kwargs)

    def proxy_manager_for(self, proxy, **proxy_kwargs):
        proxy_kwargs.setdefault("socket_options", self._socket_options())
        return super().proxy_manager_for(proxy, **proxy_kwargs)


class AnthropicProfileCredentials:
    """Read the Anthropic profile that Claude Code and the Anthropic SDKs share.

    The SDK provider reads the credentials file on each call and refreshes only
    an expired token. A token that Claude Code refreshes is used here too.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._provider: Any = None

    @staticmethod
    def available() -> bool:
        return CredentialsFile().config_path.is_file()

    def headers(self) -> Dict[str, str]:
        with self._lock:
            if self._provider is None:
                provider = CredentialsFile()
                provider.bind_base_url(ANTHROPIC_BASE_URL.removesuffix("/v1"))
                self._provider = provider
            token = self._provider().token
            return {
                **self._provider.extra_headers(),
                "Authorization": f"Bearer {token}",
            }


_ANTHROPIC_PROFILE = AnthropicProfileCredentials()


def _xai_reasoning_suffix(model: str) -> Optional[str]:
    if not model.startswith("xai/"):
        return None
    _base, separator, suffix = model.removeprefix("xai/").rpartition(":")
    if separator and suffix in OPENAI_RESPONSES_REASONING_EFFORTS:
        return suffix
    return None


def _xai_api_model_name(model: str) -> str:
    api_model = model.removeprefix("xai/")
    base, separator, suffix = api_model.rpartition(":")
    if separator and suffix in OPENAI_RESPONSES_REASONING_EFFORTS:
        return base
    return api_model


def _disable_session_key(env_name: str, key: str, reason: str) -> None:
    disabled = _disabled_keys(env_name)
    if key in disabled:
        return

    disabled[key] = reason
    keys = _csv_keys(os.environ.get(env_name, ""))
    key_index = keys.index(key) + 1 if key in keys else "?"
    eligible = len([item for item in keys if item not in disabled])
    print(
        f"Disabled {env_name} key {key_index}/{len(keys) or '?'} for this session: "
        f"{reason[:160]} ({eligible} eligible left)"
    )


def _is_session_key_error(exc: BaseException) -> bool:
    code = getattr(exc, "code", None)
    try:
        status_code = int(code) if code is not None else None
        if status_code in {499, 500, 502, 503, 504}:
            return False
        if status_code in _KEY_DISABLE_STATUS_CODES:
            return True
    except (TypeError, ValueError):
        pass

    message = str(exc).lower()
    if any(pattern in message for pattern in _TRANSIENT_ERROR_MESSAGE_PATTERNS):
        return False
    return any(pattern in message for pattern in _KEY_DISABLE_MESSAGE_PATTERNS)


def _reset_disabled_api_keys_for_tests() -> None:
    _DISABLED_API_KEYS.clear()


def normalize_model_name(model: str) -> str:
    """Strip OpenRouter :free suffix and provider prefixes to get a canonical model ID.

    OpenRouter appends ':free' to free-tier models. When a model is promoted to paid,
    the ':free' variant is removed. Normalizing ensures the same model is grouped
    consistently regardless of tier changes.
    """
    return model.removesuffix(":free")


def reasoning_effort_for_model(
    model: str, requested_effort: Optional[str]
) -> Optional[str]:
    if model in CEREBRAS_REASONING_MODELS:
        if requested_effort is None:
            return None
        return CEREBRAS_REASONING_EFFORT_BY_REQUEST[requested_effort]
    if model.startswith("xai/"):
        suffix = _xai_reasoning_suffix(model)
        if suffix == "none" or requested_effort == "none":
            raise ValueError(
                "xAI Responses models do not support reasoning effort 'none'"
            )
        if suffix in XAI_REASONING_EFFORTS:
            return suffix
    return FORCED_REASONING_EFFORT_BY_MODEL.get(model, requested_effort)


def temperature_for_model(model: str, requested_temperature: float) -> float:
    return 1.0 if model in ANTHROPIC_MODELS else requested_temperature


def max_output_tokens_for_model(model: str, requested_tokens: int) -> int:
    model_limit = MAX_OUTPUT_TOKENS_BY_MODEL.get(model)
    return min(requested_tokens, model_limit) if model_limit else requested_tokens


def is_code_interpreter_model(model: str) -> bool:
    return model.endswith((CODE_INTERPRETER_SUFFIX, CODE_INTERPRETER_PTC_SUFFIX))


def is_programmatic_tool_calling_model(model: str) -> bool:
    return model.endswith(CODE_INTERPRETER_PTC_SUFFIX)


def is_connection_setup_error(error: BaseException) -> bool:
    """Return true when a request failed before a connection was established.

    DNS failures, refused connections, and connect timeouts mean the provider
    never received the request. A connection that drops after the request was
    sent is not included, because generation can already be billed.
    """
    if isinstance(error, requests.exceptions.ConnectTimeout):
        return True
    if not isinstance(error, requests.exceptions.ConnectionError):
        return False
    reason = getattr(error.args[0] if error.args else None, "reason", None)
    return isinstance(reason, (NewConnectionError, ConnectTimeoutError))


def is_openrouter_free_model(model: str) -> bool:
    return (
        model.endswith(":free")
        or model in OPENROUTER_FREE_MODEL_ALIASES
        or model in TENCENT_HY3_REASONING_MODELS
    )


def _gemini_model_name(model: str) -> str:
    api_model = model.removeprefix("google/")
    return normalize_model_name(api_model)


def _is_openai_model_not_found(error: Exception) -> bool:
    if getattr(error, "status_code", None) != 404:
        return False
    body = getattr(error, "body", None)
    if isinstance(body, dict):
        code = str(body.get("code") or "").lower()
        message = str(body.get("message") or "").lower()
    else:
        code = str(getattr(error, "code", "") or "").lower()
        message = str(error).lower()
    return code == "model_not_found" or ("model" in message and "not found" in message)


def _openai_error_details(error: Exception) -> dict[str, Any]:
    response = getattr(error, "response", None)
    raw_headers = getattr(response, "headers", None)
    if raw_headers is None:
        raw_headers = getattr(error, "headers", None)
    headers: dict[str, str] = {}
    if raw_headers is not None:
        normalized = {
            str(key).lower(): str(value) for key, value in raw_headers.items()
        }
        headers = {
            name: normalized[name]
            for name in _OPENAI_RATE_LIMIT_HEADERS
            if name in normalized
        }

    body = getattr(error, "body", None)
    code = getattr(error, "code", None)
    if isinstance(body, dict):
        body_error = body.get("error")
        if isinstance(body_error, dict):
            code = code or body_error.get("code")
        else:
            code = code or body.get("code")

    request_id = getattr(error, "request_id", None) or headers.get("x-request-id")
    return {
        "status": getattr(error, "status_code", None),
        "code": code,
        "request_id": request_id,
        "headers": headers,
        "body": body if body is not None else str(error),
    }


def _format_openai_error(error: Exception) -> str:
    return json.dumps(
        _openai_error_details(error),
        default=str,
        sort_keys=True,
    )


def _is_openai_overload(error) -> bool:
    code = getattr(error, "code", None)
    message = getattr(error, "message", None)
    body = getattr(error, "body", None)
    if isinstance(body, dict):
        details = body.get("error", body)
        if isinstance(details, dict):
            code = details.get("code") or code
            message = details.get("message") or message
    message = str(message).lower()
    return code == "server_is_overloaded" or (
        code in (None, "service_unavailable")
        and message.startswith(
            ("our servers are currently overloaded", "the server is overloaded")
        )
    )


def _openai_item_has_output(item) -> bool:
    if getattr(item, "type", None) == "reasoning":
        # A terminal overload can contain reasoning IDs with no text or usage.
        return any(
            getattr(item, key, None)
            for key in ("summary", "content", "encrypted_content")
        )
    if getattr(item, "type", None) == "message":
        return bool(getattr(item, "content", None))
    # Tool invocations count even when their arguments are empty.
    return True


def _openai_reported_work(response) -> bool:
    usage = getattr(response, "usage", None)
    return bool(
        any(
            _openai_item_has_output(item)
            for item in getattr(response, "output", None) or []
        )
        or getattr(response, "output_text", None)
        or any(
            getattr(usage, key, 0)
            for key in ("total_tokens", "input_tokens", "output_tokens")
        )
    )


def _openai_failed_reason(response) -> str:
    error = getattr(response, "error", None)
    return (
        f"OpenAI provider {response.status}: {getattr(error, 'code', None)}: "
        f"{getattr(error, 'message', 'unknown error')}"
    )


def _retry_after_seconds(value: str | None) -> float:
    if not value:
        return 0
    try:
        return max(0, float(value))
    except ValueError:
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 0


def _resolve_provider(
    model: str,
    openrouter_api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Determine provider config from a model name."""
    _load_local_env()

    if model in VERTEX_BENCHMARK_MODELS:
        project = os.environ.get("GOOGLE_CLOUD_PROJECT")
        if not project:
            raise ValueError(f"Set GOOGLE_CLOUD_PROJECT to the Vertex project for {model}")
        credentials, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        return {
            "provider": "vertex",
            "base_url": f"https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/endpoints/openapi",
            "credentials": credentials,
            "project": project,
            "api_key": None,
            "api_key_env": None,
            "api_model": model.rsplit(":", 1)[0],
        }

    if model in BASETEN_DIRECT_MODELS:
        api_key, env_name = _first_env_value((BASETEN_API_KEY_ENV,))
        if not api_key:
            raise ValueError(
                f"Model '{model}' is served by Baseten Model APIs and requires "
                f"{BASETEN_API_KEY_ENV} to be set in .env"
            )
        return {
            "provider": "baseten",
            "base_url": BASETEN_DIRECT_BASE_URL,
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": BASETEN_DIRECT_MODELS[model],
        }

    if model.startswith("google/") and not model.endswith(":free"):
        return {
            "provider": "gemini",
            "base_url": None,
            "api_key": _pick_session_key_from_env(GEMINI_API_KEY_ENV),
            "api_key_env": GEMINI_API_KEY_ENV,
            "api_model": _gemini_model_name(model),
        }

    if model in OPENROUTER_REASONING_MODELS:
        return {
            "provider": "openrouter",
            "base_url": OPENROUTER_BASE_URL,
            "api_key": _pick_openrouter_key(openrouter_api_key),
            "api_key_env": "OPENROUTER_API_KEY",
            "api_model": (
                TENCENT_HY3_API_MODEL
                if model in TENCENT_HY3_REASONING_MODELS
                else DEEPSEEK_V4_REASONING_MODELS.get(
                    model, OPENROUTER_JUDGE_MODELS.get(model, model)
                )
            ),
        }

    if model in FIREWORKS_MODELS:
        env_names = FIREWORKS_API_KEY_ENV_BY_MODEL.get(model, ("FIREWORKS_API_KEY",))
        api_key, env_name = _first_env_value(env_names)
        if not api_key:
            expected = " or ".join(env_names)
            raise ValueError(
                f"Model '{model}' is mapped to Fireworks and requires {expected} "
                "to be set in .env"
            )
        return {
            "provider": "fireworks",
            "base_url": FIREWORKS_BASE_URL,
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": FIREWORKS_MODELS[model],
        }

    if model in ANTHROPIC_MODELS:
        # Same precedence as the Anthropic SDKs: an API key wins over the profile.
        if openrouter_api_key:
            api_key, env_name = openrouter_api_key, "api_key override"
        elif (
            not os.environ.get(ANTHROPIC_API_KEY_ENV, "").strip()
            and _ANTHROPIC_PROFILE.available()
        ):
            api_key, env_name = None, None
        else:
            api_key = _pick_session_key_from_env(ANTHROPIC_API_KEY_ENV)
            env_name = ANTHROPIC_API_KEY_ENV
        return {
            "provider": "anthropic",
            "base_url": ANTHROPIC_BASE_URL,
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": ANTHROPIC_MODELS[model],
        }

    base_openai_model = (
        model.removesuffix(CODE_INTERPRETER_PTC_SUFFIX).removesuffix(
            CODE_INTERPRETER_SUFFIX
        )
        if is_code_interpreter_model(model)
        else model
    )
    if base_openai_model in OPENAI_RESPONSES_MODELS:
        if openrouter_api_key:
            api_key, env_name = openrouter_api_key, "api_key override"
        else:
            api_key, env_name = _pick_openai_key()
        return {
            "provider": "openai_responses",
            "base_url": None,
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": OPENAI_RESPONSES_MODELS[base_openai_model],
        }

    if model in CODEX_RESPONSES_MODELS:
        return {
            "provider": "codex_responses",
            "base_url": None,
            "api_key": None,
            "api_key_env": None,
            "api_model": CODEX_RESPONSES_MODELS[model],
        }

    if model.startswith("xai/"):
        if openrouter_api_key:
            api_key, env_name = openrouter_api_key, "api_key override"
        else:
            api_key = _pick_session_key_from_env(XAI_API_KEY_ENV)
            env_name = XAI_API_KEY_ENV
        return {
            "provider": "xai_responses",
            "base_url": os.environ.get("XAI_BASE_URL", XAI_BASE_URL).rstrip("/"),
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": _xai_api_model_name(model),
        }

    if model in META_RESPONSES_MODELS:
        if openrouter_api_key:
            api_key, env_name = openrouter_api_key, "api_key override"
        else:
            api_key = _pick_session_key_from_env(META_MODEL_API_KEY_ENV)
            env_name = META_MODEL_API_KEY_ENV
        return {
            "provider": "meta_responses",
            "base_url": META_RESPONSES_BASE_URL,
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": META_RESPONSES_MODELS[model],
        }

    if model.startswith("cerebras/"):
        if openrouter_api_key:
            api_key, env_name = openrouter_api_key, "api_key override"
        else:
            api_key = _pick_session_key_from_env(CEREBRAS_API_KEY_ENV)
            env_name = CEREBRAS_API_KEY_ENV
        return {
            "provider": "cerebras",
            "base_url": CEREBRAS_BASE_URL,
            "api_key": api_key,
            "api_key_env": env_name,
            "api_model": model.removeprefix("cerebras/"),
        }

    return {
        "provider": "openrouter",
        "base_url": OPENROUTER_BASE_URL,
        "api_key": _pick_openrouter_key(openrouter_api_key),
        "api_key_env": "OPENROUTER_API_KEY",
        "api_model": model,
    }


class OpenRouterClient:
    """Client for OpenRouter or direct OpenAI-compatible provider APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "moonshotai/kimi-k2.5",
        base_url: Optional[str] = None,
        timeout: Optional[int] = 60,
        max_retries: int = 10,
        initial_backoff: float = 3.0,
        max_backoff: float = 120.0,
        backoff_multiplier: float = 2.0,
        reasoning_effort: Optional[str] = DEFAULT_OPENAI_RESPONSES_REASONING_EFFORT,
        anthropic_task_budget: Optional[int] = None,
        openai_background: Optional[bool] = None,
    ):
        """Initialize chat client.

        Args:
            api_key: OpenRouter API key (defaults to OPENROUTER_API_KEY env var)
            model: Model identifier
            base_url: Optional base URL override for non-routed models
            timeout: Request timeout in seconds, or None for no read deadline
            max_retries: Maximum number of retries on failure
            initial_backoff: Initial backoff time in seconds
            max_backoff: Maximum backoff time in seconds
            backoff_multiplier: Multiplier for exponential backoff
            reasoning_effort: OpenAI Responses reasoning effort, or None to omit it
            anthropic_task_budget: Model-visible advisory token budget
            openai_background: Use background submission and polling. Defaults
                to True for direct OpenAI requests without a read deadline.
        """
        reasoning_effort = reasoning_effort_for_model(model, reasoning_effort)
        if (
            reasoning_effort is not None
            and reasoning_effort not in OPENAI_RESPONSES_REASONING_EFFORTS
        ):
            raise ValueError(
                f"Unsupported OpenAI Responses reasoning effort: {reasoning_effort}"
            )

        self._openrouter_api_key = api_key
        self._base_url_override = base_url
        self.reasoning_effort = reasoning_effort
        if anthropic_task_budget is not None:
            if model not in ANTHROPIC_MODELS:
                raise ValueError(
                    "Anthropic task budget can only be used with direct Anthropic models"
                )
            if anthropic_task_budget < ANTHROPIC_TASK_BUDGET_MIN_TOKENS:
                raise ValueError(
                    "Anthropic task budget must be at least "
                    f"{ANTHROPIC_TASK_BUDGET_MIN_TOKENS} tokens"
                )
        self.anthropic_task_budget = anthropic_task_budget
        self._configure_provider(model)
        self.timeout = timeout
        self.openai_background = (
            self.provider == "openai_responses" and timeout is None
            if openai_background is None
            else openai_background
        )
        if self.openai_background and self.provider != "openai_responses":
            raise ValueError("Background responses require a direct OpenAI model")
        self.max_retries = max_retries
        self.initial_backoff = initial_backoff
        self.max_backoff = max_backoff
        self.backoff_multiplier = backoff_multiplier

        # Load model pricing data exactly once per instance
        self.model_pricing_data = {}
        try:
            self.model_pricing_data = load_model_pricing_data()
        except Exception as e:
            print(f"Warning: Failed to load model pricing data: {e}")

    def _configure_provider(self, model: str) -> None:
        provider_config = _resolve_provider(model, self._openrouter_api_key)
        self.model = model
        self.provider = provider_config["provider"]
        self.code_interpreter = is_code_interpreter_model(model)
        self.programmatic_tool_calling = is_programmatic_tool_calling_model(model)
        self.api_key_env = provider_config["api_key_env"]
        self.api_model = provider_config["api_model"]
        self.base_url = provider_config["base_url"]
        if self._base_url_override and self.provider != "vertex":
            self.base_url = self._base_url_override
        self.api_key = provider_config["api_key"]
        self._vertex_credentials = provider_config.get("credentials")
        self._vertex_project = provider_config.get("project")
        self._gemini_client = None
        self._openai_client = None

    def _rotate_provider_key(self, reason: str) -> bool:
        """Disable current key for this process and switch to another eligible key."""
        if not self.api_key_env:
            return False
        _disable_session_key(self.api_key_env, self.api_key, reason)
        try:
            self.api_key = _pick_session_key_from_env(self.api_key_env)
        except ValueError:
            return False
        self._gemini_client = None
        self._openai_client = None
        return True

    def _make_payload(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        **kwargs,
    ) -> Dict[str, Any]:
        reasoning_effort = kwargs.pop("reasoning_effort", self.reasoning_effort)
        response_format = kwargs.pop("response_format", None)
        payload = {
            "model": self.api_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if self.model in GEMINI_CHAT_MODELS:
            payload.pop("temperature")
        if self.provider == "openrouter" and not is_openrouter_free_model(
            self.api_model
        ):
            payload["service_tier"] = "flex"
        if (
            self.provider == "openrouter"
            and self.model in OPENROUTER_REASONING_MODELS
            and reasoning_effort is not None
        ):
            payload["reasoning"] = {
                "enabled": True,
                "effort": reasoning_effort,
            }
        if self.provider == "cerebras" and reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort
            if reasoning_effort != "none":
                payload["reasoning_format"] = "parsed"
        if self.provider == "cerebras":
            response_format = self._cerebras_response_format(response_format)
        if self.model in GEMINI_THINKING_LEVELS:
            level = GEMINI_THINKING_LEVELS[self.model]
            payload["extra_body"] = {
                "google": {
                    "thinking_config": {"thinking_level": level, "include_thoughts": True}
                }
            }
        elif self.provider == "baseten" and reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort
        if response_format is not None:
            payload["response_format"] = response_format
        payload.update(kwargs)
        if self.provider in ("baseten", "vertex"):
            payload["stream"] = self.model != "google/gemini-4-argon:high"
            if payload["stream"]:
                payload["stream_options"] = {"include_usage": True}
            else:
                payload.pop("stream_options", None)
        return payload

    @staticmethod
    def _with_assistant_prefill(
        messages: List[Dict[str, Any]],
        assistant_prefill: Optional[str],
    ) -> List[Dict[str, Any]]:
        if not assistant_prefill:
            return messages

        request_messages = [dict(message) for message in messages]
        request_messages.append({"role": "assistant", "content": assistant_prefill})
        return request_messages

    @staticmethod
    def _apply_assistant_prefill(
        result: Union[str, Dict[str, Any]],
        assistant_prefill: Optional[str],
    ) -> Union[str, Dict[str, Any]]:
        if not assistant_prefill:
            return result

        def join_prefill(content: Any) -> str:
            text = "" if content is None else str(content)
            if text.startswith(assistant_prefill):
                return text
            if text.lstrip().startswith(assistant_prefill.rstrip()):
                return text
            return f"{assistant_prefill}{text}"

        if isinstance(result, dict):
            result = dict(result)
            result["content"] = join_prefill(result.get("content", ""))
            return result
        return join_prefill(result)

    def _get_gemini_client(self):
        if self._gemini_client is None:
            self._gemini_client = genai.Client(
                api_key=self.api_key,
                http_options=genai_types.HttpOptions(
                    timeout=self.timeout * 1000 if self.timeout is not None else None
                ),
            )
        return self._gemini_client

    def _get_openai_client(self):
        if self._openai_client is None:
            kwargs = {
                "api_key": self.api_key,
                # Keep connection setup bounded without limiting model thinking.
                "timeout": (
                    self.timeout
                    if self.timeout is not None
                    else Timeout(None, connect=30, write=30, pool=30)
                ),
                "max_retries": 0,
            }
            if self.base_url:
                kwargs["base_url"] = self.base_url
            self._openai_client = OpenAI(**kwargs)
        return self._openai_client

    @staticmethod
    def _message_content_to_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            text_parts = []
            for part in content:
                if isinstance(part, dict):
                    if part.get("type") == "text":
                        text_parts.append(str(part.get("text", "")))
                    elif "text" in part:
                        text_parts.append(str(part["text"]))
                else:
                    text_parts.append(str(part))
            return "\n".join(text for text in text_parts if text)
        if content is None:
            return ""
        return str(content)

    @classmethod
    def _messages_to_gemini(
        cls, messages: List[Dict[str, Any]]
    ) -> tuple[list[genai_types.Content], Optional[str]]:
        contents = []
        system_parts = []

        for message in messages:
            role = message.get("role", "user")
            text = cls._message_content_to_text(message.get("content"))

            if role == "system":
                if text:
                    system_parts.append(text)
                continue

            if role == "assistant":
                parts = []
                if text:
                    parts.append(genai_types.Part.from_text(text=text))
                for tool_call in message.get("tool_calls", []) or []:
                    gemini_part = tool_call.get("_gemini_part")
                    if gemini_part is not None:
                        parts.append(gemini_part)
                        continue

                    function = tool_call.get("function", {})
                    try:
                        args = json.loads(function.get("arguments") or "{}")
                    except (TypeError, json.JSONDecodeError):
                        args = {}
                    parts.append(
                        genai_types.Part(
                            function_call=genai_types.FunctionCall(
                                id=tool_call.get("id"),
                                name=function.get("name"),
                                args=args,
                            )
                        )
                    )
                if parts:
                    contents.append(genai_types.Content(role="model", parts=parts))
                continue

            if role == "tool":
                response = {"result": text}
                contents.append(
                    genai_types.Content(
                        role="user",
                        parts=[
                            genai_types.Part(
                                function_response=genai_types.FunctionResponse(
                                    id=message.get("tool_call_id"),
                                    name=message.get("name"),
                                    response=response,
                                )
                            )
                        ],
                    )
                )
                continue

            if text:
                contents.append(
                    genai_types.Content(
                        role="user",
                        parts=[genai_types.Part.from_text(text=text)],
                    )
                )

        return contents, "\n\n".join(system_parts) or None

    @staticmethod
    def _openai_tools_to_gemini(tools: Optional[list[Dict[str, Any]]]):
        if not tools:
            return None

        declarations = []
        for tool in tools:
            if tool.get("type") != "function":
                continue
            function = tool.get("function") or {}
            name = function.get("name")
            if not name:
                continue
            declarations.append(
                genai_types.FunctionDeclaration(
                    name=name,
                    description=function.get("description"),
                    parameters_json_schema=function.get("parameters") or {},
                )
            )

        if not declarations:
            return None
        return [genai_types.Tool(function_declarations=declarations)]

    @staticmethod
    def _openai_tools_to_responses(
        tools: Optional[list[Dict[str, Any]]],
        *,
        programmatic_tool_calling: bool = False,
    ) -> Optional[list[Dict[str, Any]]]:
        if not tools:
            return None

        converted = []
        for tool in tools:
            if tool.get("type") != "function":
                continue
            function = tool.get("function") or {}
            name = function.get("name")
            if not name:
                continue
            converted_tool = {
                "type": "function",
                "name": name,
                "description": function.get("description", ""),
                "parameters": function.get("parameters") or {},
                "strict": False,
            }
            if programmatic_tool_calling:
                converted_tool["allowed_callers"] = ["programmatic"]
            converted.append(converted_tool)
        return converted or None

    @staticmethod
    def _openai_tools_to_anthropic(
        tools: Optional[list[Dict[str, Any]]],
    ) -> Optional[list[Dict[str, Any]]]:
        if not tools:
            return None

        converted = []
        for tool in tools:
            if tool.get("type") != "function":
                continue
            function = tool.get("function") or {}
            name = function.get("name")
            if not name:
                continue
            converted.append(
                {
                    "name": name,
                    "description": function.get("description", ""),
                    "input_schema": function.get("parameters") or {},
                }
            )
        return converted or None

    @classmethod
    def _schema_without_array_bounds(cls, schema: Any) -> Any:
        if isinstance(schema, list):
            return [cls._schema_without_array_bounds(item) for item in schema]
        if not isinstance(schema, dict):
            return schema

        unsupported_array_bounds = (
            {"minItems", "maxItems"} if schema.get("type") == "array" else set()
        )
        return {
            key: cls._schema_without_array_bounds(value)
            for key, value in schema.items()
            if key not in unsupported_array_bounds
        }

    @classmethod
    def _anthropic_json_schema(cls, schema: Any) -> Any:
        return cls._schema_without_array_bounds(schema)

    @classmethod
    def _cerebras_response_format(
        cls, response_format: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        if not response_format or response_format.get("type") != "json_schema":
            return response_format

        converted = dict(response_format)
        json_schema = dict(response_format.get("json_schema") or {})
        schema = json_schema.get("schema")
        if schema:
            json_schema["schema"] = cls._schema_without_array_bounds(schema)
            converted["json_schema"] = json_schema
        return converted

    @classmethod
    def _messages_to_anthropic(
        cls, messages: List[Dict[str, Any]]
    ) -> tuple[list[Dict[str, Any]], Optional[str]]:
        converted = []
        system_parts = []

        for message in messages:
            role = message.get("role", "user")
            text = cls._message_content_to_text(message.get("content"))
            if role == "system":
                if text:
                    system_parts.append(text)
                continue

            if role == "tool":
                tool_result = {
                    "type": "tool_result",
                    "tool_use_id": message.get("tool_call_id"),
                    "content": text,
                }
                if (
                    converted
                    and converted[-1]["role"] == "user"
                    and isinstance(converted[-1]["content"], list)
                    and all(
                        block.get("type") == "tool_result"
                        for block in converted[-1]["content"]
                    )
                ):
                    converted[-1]["content"].append(tool_result)
                else:
                    converted.append({"role": "user", "content": [tool_result]})
                continue

            tool_calls = message.get("tool_calls", []) or []
            if role == "assistant" and tool_calls:
                previous_content = next(
                    (
                        tool_call.get("_anthropic_content")
                        for tool_call in tool_calls
                        if tool_call.get("_anthropic_content") is not None
                    ),
                    None,
                )
                if previous_content is not None:
                    converted.append({"role": "assistant", "content": previous_content})
                    continue

                content = []
                if text:
                    content.append({"type": "text", "text": text})
                for tool_call in tool_calls:
                    function = tool_call.get("function") or {}
                    try:
                        tool_input = json.loads(function.get("arguments") or "{}")
                    except (TypeError, json.JSONDecodeError):
                        tool_input = {}
                    content.append(
                        {
                            "type": "tool_use",
                            "id": tool_call.get("id"),
                            "name": function.get("name"),
                            "input": tool_input,
                        }
                    )
                converted.append({"role": "assistant", "content": content})
                continue

            if text:
                converted.append({"role": role, "content": text})

        return converted, "\n\n".join(system_parts) or None

    def _make_anthropic_payload(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        **kwargs,
    ) -> Dict[str, Any]:
        response_format = kwargs.pop("response_format", None)
        tools = self._openai_tools_to_anthropic(kwargs.pop("tools", None))
        reasoning_effort = kwargs.pop("reasoning_effort", self.reasoning_effort)
        anthropic_messages, system = self._messages_to_anthropic(messages)
        output_config = {}
        if (
            reasoning_effort is not None
            and self.model not in ANTHROPIC_MODELS_WITHOUT_THINKING_CONTROLS
        ):
            output_config["effort"] = reasoning_effort
        if self.anthropic_task_budget is not None:
            output_config["task_budget"] = {
                "type": "tokens",
                "total": self.anthropic_task_budget,
            }
        if response_format and response_format.get("type") == "json_schema":
            schema = (response_format.get("json_schema") or {}).get("schema")
            if schema:
                output_config["format"] = {
                    "type": "json_schema",
                    "schema": self._anthropic_json_schema(schema),
                }

        payload = {
            "model": self.api_model,
            "max_tokens": max_tokens,
            "messages": anthropic_messages,
            "temperature": temperature_for_model(self.model, temperature),
        }
        if self.model not in ANTHROPIC_MODELS_WITHOUT_THINKING_CONTROLS:
            payload["thinking"] = {"type": "adaptive"}
        if system:
            payload["system"] = system
        if output_config:
            payload["output_config"] = output_config
        if tools:
            payload["tools"] = tools
        return payload

    @staticmethod
    def _response_format_to_responses_text(
        response_format: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        if not response_format or response_format.get("type") != "json_schema":
            return None
        json_schema = response_format.get("json_schema") or {}
        schema = json_schema.get("schema")
        if not schema:
            return None
        return {
            "format": {
                "type": "json_schema",
                "name": json_schema.get("name", "response"),
                "strict": json_schema.get("strict", True),
                "schema": schema,
            }
        }

    @classmethod
    def _messages_to_openai_responses(cls, messages: List[Dict[str, Any]]) -> list[Any]:
        items = []
        for message in messages:
            role = message.get("role", "user")
            text = cls._message_content_to_text(message.get("content"))

            if role == "tool":
                output_item = {
                    "type": "function_call_output",
                    "call_id": message.get("tool_call_id"),
                    "output": text,
                }
                caller = message.get("_responses_caller")
                if caller is not None:
                    output_item["caller"] = caller
                items.append(output_item)
                continue

            tool_calls = message.get("tool_calls", []) or []
            if role == "assistant" and tool_calls:
                previous_output = next(
                    (
                        tool_call.get("_responses_output")
                        for tool_call in tool_calls
                        if tool_call.get("_responses_output") is not None
                    ),
                    None,
                )
                if previous_output is not None:
                    items.extend(previous_output)
                    continue

                if text:
                    items.append({"role": "assistant", "content": text})
                for tool_call in tool_calls:
                    function = tool_call.get("function") or {}
                    function_call = {
                        "type": "function_call",
                        "call_id": tool_call.get("id"),
                        "name": function.get("name"),
                        "arguments": function.get("arguments") or "{}",
                    }
                    caller = tool_call.get("_responses_caller")
                    if caller is not None:
                        function_call["caller"] = caller
                    items.append(function_call)
                continue

            if text:
                items.append({"role": role, "content": text})
        return items

    def _make_openai_responses_payload(
        self,
        messages: List[Dict[str, Any]],
        _temperature: float,
        max_tokens: int,
        **kwargs,
    ) -> Dict[str, Any]:
        response_format = kwargs.pop("response_format", None)
        tools = self._openai_tools_to_responses(
            kwargs.pop("tools", None),
            programmatic_tool_calling=self.programmatic_tool_calling,
        )
        if self.code_interpreter:
            code_interpreter = {
                "type": "code_interpreter",
                "container": {"type": "auto"},
            }
            if self.programmatic_tool_calling:
                code_interpreter["allowed_callers"] = ["programmatic"]
            tools = [*(tools or []), code_interpreter]
        if self.programmatic_tool_calling:
            tools = [*(tools or []), {"type": "programmatic_tool_calling"}]
        reasoning_effort = kwargs.pop("reasoning_effort", self.reasoning_effort)
        prompt_cache_key = kwargs.pop(
            "prompt_cache_key", DEFAULT_OPENAI_RESPONSES_PROMPT_CACHE_KEY
        )
        prompt_cache_retention = kwargs.pop(
            "prompt_cache_retention", DEFAULT_OPENAI_RESPONSES_PROMPT_CACHE_RETENTION
        )
        kwargs.pop("service_tier", None)

        include = ["reasoning.encrypted_content"]
        if self.code_interpreter:
            include.append("code_interpreter_call.outputs")
        payload = {
            "model": self.api_model,
            "input": self._messages_to_openai_responses(messages),
            "max_output_tokens": max_tokens,
            "store": False,
            "include": include,
        }
        if reasoning_effort is not None:
            payload["reasoning"] = {"effort": reasoning_effort}
        if prompt_cache_key is not None:
            payload["prompt_cache_key"] = prompt_cache_key
        if prompt_cache_retention is not None:
            payload["prompt_cache_retention"] = prompt_cache_retention
        if tools:
            payload["tools"] = tools
        text = self._response_format_to_responses_text(response_format)
        if text:
            payload["text"] = text
        for key in ("top_p", "parallel_tool_calls", "tool_choice"):
            if key in kwargs:
                payload[key] = kwargs[key]
        return payload

    @classmethod
    def _messages_to_codex_responses(
        cls, messages: List[Dict[str, Any]]
    ) -> tuple[str | None, list[Any]]:
        system_parts = []
        non_system_messages = []
        for message in messages:
            if message.get("role") == "system":
                text = cls._message_content_to_text(message.get("content"))
                if text:
                    system_parts.append(text)
            else:
                non_system_messages.append(message)
        return (
            "\n\n".join(system_parts) or None,
            cls._messages_to_openai_responses(non_system_messages),
        )

    def _make_codex_responses_payload(
        self,
        messages: List[Dict[str, Any]],
        _temperature: float,
        _max_tokens: int,
        **kwargs,
    ) -> Dict[str, Any]:
        response_format = kwargs.pop("response_format", None)
        tools = self._openai_tools_to_responses(kwargs.pop("tools", None))
        reasoning_effort = kwargs.pop("reasoning_effort", self.reasoning_effort)
        kwargs.pop("service_tier", None)
        kwargs.pop("prompt_cache_key", None)
        kwargs.pop("prompt_cache_retention", None)

        instructions, input_items = self._messages_to_codex_responses(messages)
        payload = {
            "model": self.api_model,
            "input": input_items,
            "store": False,
            "stream": True,
        }
        if instructions:
            payload["instructions"] = instructions
        if reasoning_effort is not None and reasoning_effort != "none":
            payload["reasoning"] = {"effort": reasoning_effort}
        if tools:
            payload["tools"] = tools
        text = self._response_format_to_responses_text(response_format)
        if text:
            payload["text"] = text
        for key in ("top_p", "parallel_tool_calls", "tool_choice"):
            if key in kwargs:
                payload[key] = kwargs[key]
        return payload

    def _make_xai_responses_payload(
        self,
        messages: List[Dict[str, Any]],
        _temperature: float,
        max_tokens: int,
        **kwargs,
    ) -> Dict[str, Any]:
        response_format = kwargs.pop("response_format", None)
        tools = self._openai_tools_to_responses(kwargs.pop("tools", None))
        reasoning_effort = kwargs.pop("reasoning_effort", self.reasoning_effort)
        kwargs.pop("service_tier", None)
        kwargs.pop("prompt_cache_key", None)
        kwargs.pop("prompt_cache_retention", None)

        instructions, input_items = self._messages_to_codex_responses(messages)
        payload: Dict[str, Any] = {
            "model": self.api_model,
            "input": input_items,
            "max_output_tokens": max_tokens,
            "store": False,
            "stream": False,
        }
        if instructions:
            payload["instructions"] = instructions
        if reasoning_effort == "none":
            raise ValueError(
                "xAI Responses models do not support reasoning effort 'none'"
            )
        if reasoning_effort is not None:
            payload["reasoning"] = {"effort": reasoning_effort}
        if tools:
            payload["tools"] = tools
        text = self._response_format_to_responses_text(response_format)
        if text:
            payload["text"] = text
        for key in ("top_p", "parallel_tool_calls", "tool_choice"):
            if key in kwargs:
                payload[key] = kwargs[key]
        return payload

    def _make_meta_responses_payload(
        self,
        messages: List[Dict[str, Any]],
        _temperature: float,
        max_tokens: int,
        **kwargs,
    ) -> Dict[str, Any]:
        response_format = kwargs.pop("response_format", None)
        tools = self._openai_tools_to_responses(kwargs.pop("tools", None))
        reasoning_effort = kwargs.pop("reasoning_effort", self.reasoning_effort)
        kwargs.pop("service_tier", None)
        kwargs.pop("prompt_cache_key", None)
        kwargs.pop("prompt_cache_retention", None)

        instructions, input_items = self._messages_to_codex_responses(messages)
        payload = {
            "model": self.api_model,
            "input": input_items,
            "max_output_tokens": max_tokens,
            "stream": True,
        }
        if instructions:
            payload["instructions"] = instructions
        if reasoning_effort is not None:
            payload["reasoning"] = {"effort": reasoning_effort}
        if self.api_model == "muse-spark-1.3-contributor":
            payload["temperature"] = 1
            payload["top_p"] = kwargs.pop("top_p", 1)
        if tools:
            payload["tools"] = tools
        text = self._response_format_to_responses_text(response_format)
        if text:
            payload["text"] = text
        for key in ("top_p", "parallel_tool_calls", "tool_choice"):
            if key in kwargs:
                payload[key] = kwargs[key]
        return payload

    def _complete_messages_xai_responses(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        payload = self._make_xai_responses_payload(
            messages,
            temperature,
            max_tokens,
            **kwargs,
        )
        response = self._generate_xai_response(payload)
        content, tool_calls = self._json_responses_content(response)
        if response.get("status") == "incomplete":
            details = response.get("incomplete_details") or {}
            raise IncompleteResponseError(
                details.get("reason") or "unknown reason",
                self._json_responses_usage(response),
                content=content,
                tool_calls=tool_calls,
            )
        if return_usage:
            result = {"content": content, "usage": self._json_responses_usage(response)}
            if tool_calls:
                result["tool_calls"] = tool_calls
            return result
        if tool_calls:
            return {"content": content, "tool_calls": tool_calls}
        return content

    def _complete_messages_meta_responses(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        payload = self._make_meta_responses_payload(
            messages,
            temperature,
            max_tokens,
            **kwargs,
        )
        response = self._generate_meta_response(payload)
        content, tool_calls = self._json_responses_content(response)
        if response.get("status") == "incomplete":
            details = response.get("incomplete_details") or {}
            raise IncompleteResponseError(
                details.get("reason") or "unknown reason",
                self._json_responses_usage(response),
                content=content,
                tool_calls=tool_calls,
            )
        if response.get("status") == "failed":
            raise requests.exceptions.RequestException(
                f"Meta Responses failed: {response.get('error') or 'unknown error'}"
            )
        if return_usage:
            result = {"content": content, "usage": self._json_responses_usage(response)}
            if tool_calls:
                result["tool_calls"] = tool_calls
            return result
        if tool_calls:
            return {"content": content, "tool_calls": tool_calls}
        return content

    def _make_gemini_config(
        self,
        system_instruction: Optional[str],
        temperature: Optional[float],
        max_tokens: int,
        **kwargs,
    ) -> genai_types.GenerateContentConfig:
        response_format = kwargs.pop("response_format", None)
        tools = self._openai_tools_to_gemini(kwargs.pop("tools", None))
        service_tier = kwargs.pop("service_tier", DEFAULT_SERVICE_TIER)

        config_kwargs: Dict[str, Any] = {
            "system_instruction": system_instruction,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
            "http_options": genai_types.HttpOptions(
                timeout=self.timeout * 1000 if self.timeout is not None else None
            ),
        }
        if service_tier is not None:
            config_kwargs["service_tier"] = service_tier
        if tools:
            config_kwargs["tools"] = tools

        if response_format and response_format.get("type") == "json_schema":
            schema = (response_format.get("json_schema") or {}).get("schema")
            if schema:
                config_kwargs["response_mime_type"] = "application/json"
                config_kwargs["response_json_schema"] = schema

        passthrough = {
            "top_p": "top_p",
            "top_k": "top_k",
            "stop_sequences": "stop_sequences",
            "candidate_count": "candidate_count",
        }
        for source, target in passthrough.items():
            if source in kwargs:
                config_kwargs[target] = kwargs[source]

        return genai_types.GenerateContentConfig(**config_kwargs)

    def _generate_gemini(
        self,
        contents: list[genai_types.Content],
        config: genai_types.GenerateContentConfig,
    ):
        last_error = None
        transient_attempt = 0
        while True:
            try:
                return self._get_gemini_client().models.generate_content(
                    model=self.api_model,
                    contents=contents,
                    config=config,
                )
            except genai_errors.APIError as e:
                code = getattr(e, "code", None)
                if _is_session_key_error(e):
                    last_error = e
                    if self._rotate_provider_key(str(e)):
                        continue
                    raise
                if code in {400, 404}:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on Gemini: {e}"
                    ) from e
                last_error = e
                if code != 429 and (code is None or code < 500):
                    raise
            except Exception as e:
                if _is_session_key_error(e):
                    last_error = e
                    if self._rotate_provider_key(str(e)):
                        continue
                    raise
                last_error = e

            transient_attempt += 1
            if transient_attempt < self.max_retries:
                wait_time = min(
                    self.initial_backoff
                    * (self.backoff_multiplier ** (transient_attempt - 1)),
                    self.max_backoff,
                )
                wait_time += random.uniform(0, wait_time * 0.1)
                time.sleep(wait_time)
            else:
                raise Exception(
                    f"Failed after {self.max_retries} attempts: {last_error}"
                )

        raise Exception(f"Failed to get Gemini completion: {last_error}")

    def _background_openai_response(self, payload: Dict[str, Any]):
        """Poll one generation, independent of any single connection's lifetime."""
        client = self._get_openai_client()
        started = time.monotonic()
        # Background responses are temporarily persisted, even with store=False.
        # The API rejects encrypted reasoning on retrieval of persisted responses.
        payload = dict(payload)
        include = [
            value
            for value in payload.pop("include", [])
            if value != "reasoning.encrypted_content"
        ]
        if include:
            payload["include"] = include
        # These short deadlines bound HTTP submission/polling, not generation.
        response = client.responses.create(
            **payload, background=True, stream=False, timeout=30
        )
        last_status = None
        last_log = started
        last_with_work = None
        while True:
            now = time.monotonic()
            if response.status != last_status or now - last_log >= 60:
                print(
                    f"[OPENAI_BACKGROUND] model={self.model} "
                    f"attempt={threading.current_thread().name!r} "
                    f"response_id={response.id} status={response.status} "
                    f"elapsed={now - started:.1f}s",
                    flush=True,
                )
                last_status = response.status
                last_log = now
            if _openai_reported_work(response):
                last_with_work = response
            if response.status not in ("queued", "in_progress"):
                if response.status == "failed" and _is_openai_overload(response.error):
                    reason = _openai_failed_reason(response)
                    if last_with_work is None:
                        raise _OpenAIOverloadError(reason)
                    content, calls = self._openai_responses_content(last_with_work)
                    raise IncompleteResponseError(
                        reason,
                        self._openai_responses_usage(last_with_work),
                        content,
                        calls,
                    )
                return response
            # Keep short benchmark answers responsive without excessive polling
            # during hour-long reasoning requests.
            time.sleep(2 if now - started < 60 else 15)
            try:
                response = client.responses.retrieve(
                    response.id, include=include, timeout=30
                )
            except (APIConnectionError, APIStatusError) as error:
                code = getattr(error, "status_code", None)
                if code is None or code >= 500 or code in (408, 429):
                    print(
                        f"[OPENAI_BACKGROUND] response_id={response.id} "
                        f"poll_retry={type(error).__name__} status_code={code}",
                        flush=True,
                    )
                    # Retry retrieval of this ID, never a new generation.
                    continue
                content, tool_calls = self._openai_responses_content(response)
                raise IncompleteResponseError(
                    f"OpenAI background polling failed ({type(error).__name__}, "
                    f"response_id={response.id}): {error}",
                    self._openai_responses_usage(response),
                    content=content,
                    tool_calls=tool_calls,
                ) from error

    def _stream_openai_response(self, payload: Dict[str, Any]):
        """Consume SSE, retaining partial answer text if transport is interrupted."""
        text_parts = {}
        finished_items = {}
        output_started = False
        response = None
        last_with_work = None
        request_id = None
        started = time.monotonic()
        event_count = 0
        last_log = started
        # Creation errors still use the normal bounded request retry policy.
        stream = self._get_openai_client().responses.create(**payload, stream=True)

        def stream_error(reason, *, overload=False):
            text, tool_calls = self._openai_responses_content(
                last_with_work,
                fallback_output=[finished_items[k] for k in sorted(finished_items)],
            )
            partial = text or "".join(
                "".join(text_parts[k]) for k in sorted(text_parts)
            )
            if overload and not output_started and last_with_work is None:
                return _OpenAIOverloadError(
                    reason, stream.response.headers.get("retry-after")
                )
            return IncompleteResponseError(
                reason,
                self._openai_responses_usage(last_with_work),
                content=partial,
                tool_calls=tool_calls,
            )

        try:
            with stream:
                request_id = stream.response.headers.get("x-request-id")
                for event in stream:
                    event_count += 1
                    event_type = event.type
                    if event_type.startswith("response.") and hasattr(
                        event, "response"
                    ):
                        response = event.response
                        if _openai_reported_work(response):
                            last_with_work = response
                    elif event_type in (
                        "response.output_item.added",
                        "response.output_item.done",
                    ):
                        output_started |= _openai_item_has_output(event.item)
                    elif event_type.startswith("response."):
                        # An output or tool event can precede an empty terminal envelope.
                        output_started = True
                    if event_type == "response.output_text.delta":
                        key = (event.output_index, event.content_index)
                        text_parts.setdefault(key, []).append(event.delta)
                    elif event_type == "response.output_text.done":
                        key = (event.output_index, event.content_index)
                        text_parts[key] = [event.text]
                    elif event_type == "response.output_item.done":
                        item = event.item
                        finished_items[event.output_index] = item
                        # Some streams deliver a finished message item without
                        # text deltas. Never substitute reasoning for an answer.
                        if getattr(item, "type", None) == "message" and getattr(
                            item, "channel", None
                        ) in (None, "final"):
                            for index, part in enumerate(item.content):
                                if getattr(part, "type", None) == "output_text":
                                    text_parts[(event.output_index, index)] = [
                                        part.text
                                    ]
                    elif event_type == "error":
                        raise stream_error(
                            f"OpenAI stream error: {getattr(event, 'code', None)}: {event.message} "
                            f"(request_id={request_id}, response_id={getattr(response, 'id', None)})",
                            overload=_is_openai_overload(event),
                        )
                    now = time.monotonic()
                    terminal = event_type in (
                        "response.completed",
                        "response.incomplete",
                        "response.failed",
                    )
                    if event_count == 1 or terminal or now - last_log >= 60:
                        print(
                            f"[OPENAI_STREAM] model={self.model} "
                            f"attempt={threading.current_thread().name!r} "
                            f"request_id={request_id} "
                            f"response_id={getattr(response, 'id', None)} "
                            f"event={event_type} events={event_count} "
                            f"elapsed={now - started:.1f}s",
                            flush=True,
                        )
                        last_log = now
                    if terminal:
                        if event_type == "response.failed" and _is_openai_overload(
                            response.error
                        ):
                            raise stream_error(
                                _openai_failed_reason(response), overload=True
                            )
                        return response
        except IncompleteResponseError:
            raise
        except Exception as error:
            reason = f"OpenAI stream interrupted ({type(error).__name__}): {error}"
            raise stream_error(
                f"{reason} (request_id={request_id}, response_id={getattr(response, 'id', None)})",
                overload=isinstance(error, APIError) and _is_openai_overload(error),
            ) from error
        raise stream_error(
            "OpenAI stream ended before a terminal response "
            f"(request_id={request_id}, response_id={getattr(response, 'id', None)})"
        )

    def _generate_openai_response(self, payload: Dict[str, Any]):
        last_error = None
        transient_attempt = 0
        while True:
            try:
                # Tool conversations need the stateless encrypted reasoning
                # history, which the background/persisted API cannot return.
                if self.openai_background and not payload.get("tools"):
                    return self._background_openai_response(payload)
                return self._stream_openai_response(payload)
            except IncompleteResponseError:
                # The caller retries only explicit overloads without reported work.
                raise
            except Exception as e:
                status_code = getattr(e, "status_code", None)
                if (
                    isinstance(e, APIStatusError)
                    and status_code == 503
                    and _is_openai_overload(e)
                ):
                    # Poll failures stay inside _background_openai_response on the same ID.
                    raise _OpenAIOverloadError(
                        f"OpenAI provider failed: HTTP 503: {_format_openai_error(e)}",
                        e.response.headers.get("retry-after"),
                    ) from e
                if status_code == 429:
                    last_error = e
                    print(
                        "[RATE_LIMIT] "
                        f"model={self.model} "
                        f"attempt={transient_attempt + 1}/{self.max_retries} "
                        f"details={_format_openai_error(e)}",
                        flush=True,
                    )
                elif _is_session_key_error(e):
                    last_error = e
                    if self._rotate_provider_key(str(e)):
                        continue
                    raise
                elif _is_openai_model_not_found(e):
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on OpenAI Responses API."
                    ) from e
                elif status_code is not None and status_code < 500:
                    raise
                else:
                    last_error = e

            transient_attempt += 1
            if transient_attempt < self.max_retries:
                wait_time = min(
                    self.initial_backoff
                    * (self.backoff_multiplier ** (transient_attempt - 1)),
                    self.max_backoff,
                )
                wait_time += random.uniform(0, wait_time * 0.1)
                time.sleep(wait_time)
            else:
                error_text = (
                    _format_openai_error(last_error)
                    if isinstance(last_error, APIStatusError)
                    else str(last_error)
                )
                if isinstance(last_error, APITimeoutError):
                    phase = type(last_error.__cause__).__name__
                    error_text = f"OpenAI client timeout ({phase}): {error_text}"
                raise Exception(
                    f"Failed after {self.max_retries} attempts: {error_text}"
                ) from last_error

    def _generate_codex_response(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                access_token, account_id = get_codex_access_token()
                return stream_codex_response(
                    payload,
                    codex_headers(access_token, account_id),
                    timeout=self.timeout,
                )
            except requests.exceptions.HTTPError as error:
                last_error = error
                status_code = error.response.status_code if error.response else None
                if status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on Codex Responses."
                    ) from error
                if status_code is not None and status_code < 500 and status_code != 429:
                    raise
            except requests.exceptions.RequestException as error:
                last_error = error

            if attempt < self.max_retries - 1:
                wait_time = min(
                    self.initial_backoff * (self.backoff_multiplier**attempt),
                    self.max_backoff,
                )
                time.sleep(wait_time + random.uniform(0, wait_time * 0.1))
            else:
                raise Exception(
                    f"Failed after {self.max_retries} attempts: {last_error}"
                )

        raise Exception(f"Failed to get Codex completion: {last_error}")

    @staticmethod
    def _xai_headers(api_key: str) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def _generate_xai_response(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    f"{self.base_url}/responses",
                    json=payload,
                    headers=self._xai_headers(self.api_key),
                    timeout=self.timeout,
                )
                if response.status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on xAI Responses API."
                    )
                if response.status_code == 402:
                    raise ProviderQuotaError(
                        f"xAI Responses quota exhausted: {response.text[:2000]}"
                    )
                if response.status_code >= 400:
                    raise requests.exceptions.HTTPError(
                        f"xAI Responses HTTP {response.status_code}: "
                        f"{response.text[:2000]}",
                        response=response,
                    )
                return response.json()
            except ModelNotFoundError:
                raise
            except ProviderQuotaError:
                raise
            except requests.exceptions.HTTPError as error:
                last_error = error
                status_code = error.response.status_code if error.response else None
                if status_code is not None and status_code < 500 and status_code != 429:
                    raise
            except requests.exceptions.RequestException as error:
                last_error = error

            if attempt < self.max_retries - 1:
                wait_time = min(
                    self.initial_backoff * (self.backoff_multiplier**attempt),
                    self.max_backoff,
                )
                time.sleep(wait_time + random.uniform(0, wait_time * 0.1))
            else:
                raise Exception(
                    f"Failed after {self.max_retries} attempts: {last_error}"
                )

        raise Exception(f"Failed to get xAI completion: {last_error}")

    def _generate_meta_response(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    f"{self.base_url}/responses",
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                        "Accept": "text/event-stream",
                    },
                    timeout=self.timeout,
                    stream=True,
                )
                if response.status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on Meta Responses."
                    )
                if response.status_code == 402:
                    raise ProviderQuotaError(
                        f"Meta Responses quota exhausted: {response.text[:2000]}"
                    )
                if (
                    response.status_code == 400
                    and "billing verification failed" in response.text.lower()
                ):
                    raise ProviderQuotaError(
                        "Meta Responses billing verification required: "
                        f"{response.text[:2000]}"
                    )
                if response.status_code >= 400:
                    raise requests.exceptions.HTTPError(
                        f"Meta Responses HTTP {response.status_code}: "
                        f"{response.text[:2000]}",
                        response=response,
                    )
                return self._read_meta_response_stream(response)
            except (ModelNotFoundError, ProviderQuotaError):
                raise
            except requests.exceptions.HTTPError as error:
                last_error = error
                status_code = error.response.status_code if error.response else None
                if status_code is not None and status_code < 500 and status_code != 429:
                    raise
            except requests.exceptions.RequestException as error:
                last_error = error

            if attempt < self.max_retries - 1:
                wait_time = min(
                    self.initial_backoff * (self.backoff_multiplier**attempt),
                    self.max_backoff,
                )
                time.sleep(wait_time + random.uniform(0, wait_time * 0.1))
            else:
                raise Exception(
                    f"Failed after {self.max_retries} attempts: {last_error}"
                )

        raise Exception(f"Failed to get Meta completion: {last_error}")

    @staticmethod
    def _read_meta_response_stream(response: requests.Response) -> Dict[str, Any]:
        for line in response.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if data == "[DONE]":
                break
            event = json.loads(data)
            event_type = event.get("type")
            if event_type in {
                "response.completed",
                "response.failed",
                "response.incomplete",
            }:
                return event.get("response") or {}
            if event_type == "error":
                raise requests.exceptions.RequestException(
                    f"Meta Responses stream error: {event.get('error') or event}"
                )
        raise requests.exceptions.RequestException(
            "Meta Responses stream ended before final response"
        )

    def _estimate_usage_cost(self, usage: Dict[str, Any]) -> float:
        """Estimate cost from token usage when provider omits cost fields."""
        return estimate_usage_cost(self.model, usage, self.model_pricing_data)

    @staticmethod
    def _normalized_usage(
        *,
        input_tokens: int = 0,
        cached_input_tokens: int = 0,
        output_tokens: int = 0,
        reasoning_tokens: int = 0,
        total_tokens: int = 0,
        cost: float = 0.0,
        token_details_available: bool = False,
    ) -> Dict[str, Any]:
        return {
            "prompt_tokens": input_tokens,
            "completion_tokens": output_tokens,
            "total_tokens": total_tokens or (input_tokens + output_tokens),
            "input_tokens": input_tokens,
            "cached_input_tokens": cached_input_tokens,
            "output_tokens": output_tokens,
            "reasoning_tokens": reasoning_tokens,
            "cost": cost,
            "token_details_available": token_details_available,
        }

    def _gemini_usage(self, response, *, include_reasoning_in_output: bool = False) -> Dict[str, Any]:
        usage = getattr(response, "usage_metadata", None)
        if usage is None:
            return self._normalized_usage()
        prompt_tokens = getattr(usage, "prompt_token_count", 0) or 0
        completion_tokens = getattr(usage, "candidates_token_count", 0) or 0
        total_tokens = getattr(usage, "total_token_count", 0) or 0
        cached_input_tokens = getattr(usage, "cached_content_token_count", 0) or 0
        reasoning_tokens = getattr(usage, "thoughts_token_count", 0) or 0
        if include_reasoning_in_output:
            completion_tokens += reasoning_tokens
        elif completion_tokens == 0 and total_tokens > prompt_tokens:
            completion_tokens = total_tokens - prompt_tokens
        usage_data = self._normalized_usage(
            input_tokens=prompt_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=completion_tokens,
            reasoning_tokens=reasoning_tokens,
            total_tokens=total_tokens,
            token_details_available=True,
        )
        usage_data["cost"] = self._estimate_usage_cost(usage_data)
        return usage_data

    def _openai_responses_usage(self, response) -> Dict[str, Any]:
        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "input_tokens", 0) or 0
        output_tokens = getattr(usage, "output_tokens", 0) or 0
        total_tokens = getattr(usage, "total_tokens", 0) or (
            input_tokens + output_tokens
        )
        input_details = getattr(usage, "input_tokens_details", None)
        output_details = getattr(usage, "output_tokens_details", None)
        usage_data = self._normalized_usage(
            input_tokens=input_tokens,
            cached_input_tokens=getattr(input_details, "cached_tokens", 0) or 0,
            output_tokens=output_tokens,
            reasoning_tokens=getattr(output_details, "reasoning_tokens", 0) or 0,
            total_tokens=total_tokens,
            token_details_available=input_details is not None
            or output_details is not None,
        )
        usage_data["cost"] = self._estimate_usage_cost(usage_data)
        return usage_data

    def _codex_responses_usage(self, response: Dict[str, Any]) -> Dict[str, Any]:
        usage = response.get("usage") or {}
        input_tokens = usage.get("input_tokens", 0) or 0
        output_tokens = usage.get("output_tokens", 0) or 0
        total_tokens = usage.get("total_tokens", 0) or (input_tokens + output_tokens)
        input_details = usage.get("input_tokens_details") or {}
        output_details = usage.get("output_tokens_details") or {}
        usage_data = self._normalized_usage(
            input_tokens=input_tokens,
            cached_input_tokens=input_details.get("cached_tokens", 0) or 0,
            output_tokens=output_tokens,
            reasoning_tokens=output_details.get("reasoning_tokens", 0) or 0,
            total_tokens=total_tokens,
            token_details_available=bool(input_details or output_details),
        )
        usage_data["cost"] = self._estimate_usage_cost(usage_data)
        return usage_data

    def _json_responses_usage(self, response: Dict[str, Any]) -> Dict[str, Any]:
        usage = response.get("usage") or {}
        input_tokens = usage.get("input_tokens", 0) or 0
        output_tokens = usage.get("output_tokens", 0) or 0
        total_tokens = usage.get("total_tokens", 0) or (input_tokens + output_tokens)
        input_details = usage.get("input_tokens_details") or {}
        output_details = usage.get("output_tokens_details") or {}
        usage_data = self._normalized_usage(
            input_tokens=input_tokens,
            cached_input_tokens=input_details.get("cached_tokens", 0) or 0,
            output_tokens=output_tokens,
            reasoning_tokens=output_details.get("reasoning_tokens", 0) or 0,
            total_tokens=total_tokens,
            token_details_available=bool(input_details or output_details),
        )
        usage_data["cost"] = self._estimate_usage_cost(usage_data)
        return usage_data

    def _anthropic_usage(self, response: Dict[str, Any]) -> Dict[str, Any]:
        usage = response.get("usage") or {}
        cache_creation = usage.get("cache_creation") or {}
        has_cache_creation_breakdown = bool(cache_creation)
        cache_write_5m_input_tokens = (
            cache_creation.get("ephemeral_5m_input_tokens", 0) or 0
        )
        cache_write_1h_input_tokens = (
            cache_creation.get("ephemeral_1h_input_tokens", 0) or 0
        )
        cache_creation_input_tokens = usage.get("cache_creation_input_tokens", 0) or 0
        if not has_cache_creation_breakdown:
            cache_write_5m_input_tokens = cache_creation_input_tokens
        input_tokens = (
            (usage.get("input_tokens", 0) or 0)
            + cache_creation_input_tokens
            + (usage.get("cache_read_input_tokens", 0) or 0)
        )
        cached_input_tokens = usage.get("cache_read_input_tokens", 0) or 0
        output_tokens = usage.get("output_tokens", 0) or 0
        reasoning_tokens = (usage.get("output_tokens_details") or {}).get(
            "thinking_tokens", 0
        ) or 0
        usage_data = self._normalized_usage(
            input_tokens=input_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
            total_tokens=input_tokens + output_tokens,
            token_details_available=True,
        )
        usage_data["cost"] = self._estimate_usage_cost(
            {
                **usage_data,
                "cache_write_5m_input_tokens": cache_write_5m_input_tokens,
                "cache_write_1h_input_tokens": cache_write_1h_input_tokens,
            }
        )
        return usage_data

    @staticmethod
    def _gemini_response_content(response, *, text_separator: str = "\n") -> tuple[str, list[Dict[str, Any]]]:
        text_parts = []
        tool_calls = []
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            content = getattr(candidates[0], "content", None)
            parts = getattr(content, "parts", None) or []
            for index, part in enumerate(parts):
                text = getattr(part, "text", None)
                if text:
                    text_parts.append(text)
                function_call = getattr(part, "function_call", None)
                if function_call:
                    name = getattr(function_call, "name", None)
                    args = getattr(function_call, "args", None) or {}
                    call_id = (
                        getattr(function_call, "id", None) or f"gemini_call_{index}"
                    )
                    tool_call = {
                        "id": call_id,
                        "type": "function",
                        "function": {
                            "name": name,
                            "arguments": json.dumps(args),
                        },
                    }
                    if getattr(part, "thought_signature", None):
                        tool_call["_gemini_part"] = part
                    tool_calls.append(tool_call)
        content = text_separator.join(text_parts)
        if not content:
            content = getattr(response, "text", "") or ""
        return content, tool_calls

    @staticmethod
    def _openai_responses_content(
        response, *, fallback_output=None
    ) -> tuple[str, list[Dict[str, Any]]]:
        output = getattr(response, "output", None) or fallback_output or []
        tool_calls = []
        for item in output:
            if getattr(item, "type", None) != "function_call":
                continue
            tool_call = {
                "id": getattr(item, "call_id", None) or getattr(item, "id", None),
                "type": "function",
                "function": {
                    "name": getattr(item, "name", None),
                    "arguments": getattr(item, "arguments", None) or "{}",
                },
                "_responses_output": output,
            }
            caller = getattr(item, "caller", None)
            if caller is not None:
                if hasattr(caller, "model_dump"):
                    caller = caller.model_dump(exclude_none=True)
                elif not isinstance(caller, dict):
                    caller = {
                        "type": getattr(caller, "type", None),
                        "caller_id": getattr(caller, "caller_id", None),
                    }
                tool_call["_responses_caller"] = caller
            tool_calls.append(tool_call)
        return getattr(response, "output_text", "") or "", tool_calls

    @staticmethod
    def _codex_responses_content(
        response: Dict[str, Any],
    ) -> tuple[str, list[Dict[str, Any]]]:
        response_obj = response.get("response") or {}
        output = response_obj.get("output") or []
        tool_calls = []
        for item in output:
            if item.get("type") != "function_call":
                continue
            tool_calls.append(
                {
                    "id": item.get("call_id") or item.get("id"),
                    "type": "function",
                    "function": {
                        "name": item.get("name"),
                        "arguments": item.get("arguments") or "{}",
                    },
                }
            )
        return response.get("text", "") or "", tool_calls

    @staticmethod
    def _json_responses_content(
        response: Dict[str, Any],
    ) -> tuple[str, list[Dict[str, Any]]]:
        output = response.get("output") or []
        text_parts = []
        tool_calls = []
        for item in output:
            item_type = item.get("type")
            if item_type == "message":
                for content in item.get("content") or []:
                    if content.get("type") in {"output_text", "text"}:
                        text_parts.append(content.get("text", ""))
            elif item_type == "function_call":
                tool_calls.append(
                    {
                        "id": item.get("call_id") or item.get("id"),
                        "type": "function",
                        "function": {
                            "name": item.get("name"),
                            "arguments": item.get("arguments") or "{}",
                        },
                    }
                )
        return "\n".join(part for part in text_parts if part), tool_calls

    @staticmethod
    def _anthropic_content(
        response: Dict[str, Any],
    ) -> tuple[str, list[Dict[str, Any]]]:
        content_blocks = response.get("content") or []
        text_parts = []
        tool_calls = []
        for block in content_blocks:
            if block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                tool_calls.append(
                    {
                        "id": block.get("id"),
                        "type": "function",
                        "function": {
                            "name": block.get("name"),
                            "arguments": json.dumps(block.get("input") or {}),
                        },
                        "_anthropic_content": content_blocks,
                    }
                )
        return "\n".join(text_parts), tool_calls

    @staticmethod
    def _anthropic_provider_response(response: Dict[str, Any]) -> Dict[str, Any]:
        """Keep stop reason, refusal classification, and usage without content."""
        return {
            "id": response.get("id"),
            "model": response.get("model"),
            "stop_reason": response.get("stop_reason"),
            "stop_details": response.get("stop_details"),
            "content_block_types": [
                block.get("type") for block in response.get("content") or []
            ],
            "usage": response.get("usage"),
        }

    def _post_anthropic_message(
        self, payload: Dict[str, Any], headers: Dict[str, str]
    ) -> requests.Response:
        # Rate-limit and overload rejections arrive before generation starts, so
        # retrying them cannot duplicate billed output. Timeouts and other
        # failures stay with the runner, which owns problem-level retries.
        retry = 0
        network_retry = 0
        network_waited = 0.0
        while True:
            try:
                response = requests.post(
                    f"{self.base_url}/messages",
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )
            except requests.exceptions.ConnectionError as error:
                # A laptop that changes networks loses DNS or routing for a
                # while. The request never reached the provider, so waiting
                # for the network cannot duplicate billed output.
                if (
                    not is_connection_setup_error(error)
                    or network_waited >= NETWORK_RETRY_BUDGET_SECONDS
                ):
                    raise
                wait_time = min(
                    NETWORK_RETRY_INITIAL_WAIT_SECONDS * (2**network_retry),
                    NETWORK_RETRY_MAX_WAIT_SECONDS,
                )
                network_retry += 1
                network_waited += wait_time
                print(
                    f"[NETWORK] model={self.model} connection not established "
                    f"retry={network_retry} wait={wait_time:.0f}s "
                    f"waited={network_waited:.0f}/{NETWORK_RETRY_BUDGET_SECONDS}s: "
                    f"{str(error)[:200]}",
                    flush=True,
                )
                time.sleep(wait_time)
                continue
            if (
                response.status_code not in ANTHROPIC_ADMISSION_STATUS_CODES
                or retry >= ANTHROPIC_ADMISSION_RETRIES
            ):
                return response
            try:
                wait_time = float(response.headers.get("retry-after"))
            except (TypeError, ValueError):
                wait_time = self.initial_backoff * (self.backoff_multiplier**retry)
            wait_time = min(wait_time, self.max_backoff)
            wait_time += random.uniform(0, wait_time * 0.5)
            retry += 1
            print(
                f"[RATE_LIMIT] model={self.model} status={response.status_code} "
                f"retry={retry}/{ANTHROPIC_ADMISSION_RETRIES} wait={wait_time:.1f}s",
                flush=True,
            )
            response.close()
            time.sleep(wait_time)

    def _anthropic_headers(self, payload: Dict[str, Any]) -> Dict[str, str]:
        headers = {
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        }
        betas = []
        if self.api_key is None:
            headers.update(_ANTHROPIC_PROFILE.headers())
            betas.append(ANTHROPIC_OAUTH_BETA)
        else:
            headers["x-api-key"] = self.api_key
        if (payload.get("output_config") or {}).get("task_budget"):
            betas.append(ANTHROPIC_TASK_BUDGET_BETA)
        if betas:
            headers["anthropic-beta"] = ",".join(betas)
        return headers

    def _generate_anthropic_message(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                headers = self._anthropic_headers(payload)
                response = self._post_anthropic_message(payload, headers)
                if response.status_code == 401 and self.api_key is None:
                    # The token can expire or rotate while a request waits.
                    fresh_headers = self._anthropic_headers(payload)
                    if fresh_headers != headers:
                        response.close()
                        response = self._post_anthropic_message(payload, fresh_headers)
                if response.status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on Anthropic."
                    )
                if response.status_code >= 400:
                    raise requests.exceptions.HTTPError(
                        f"Anthropic HTTP {response.status_code}: {response.text[:2000]}",
                        response=response,
                    )
                return response.json()
            except ModelNotFoundError:
                raise
            except requests.exceptions.HTTPError as error:
                if error.response is not None and error.response.status_code < 500:
                    if error.response.status_code != 429:
                        raise
                last_error = error
            except requests.exceptions.RequestException as error:
                last_error = error

            if attempt < self.max_retries - 1:
                wait_time = min(
                    self.initial_backoff * (self.backoff_multiplier**attempt),
                    self.max_backoff,
                )
                time.sleep(wait_time + random.uniform(0, wait_time * 0.1))
            else:
                raise Exception(
                    f"Failed after {self.max_retries} attempts: {last_error}"
                )

        raise Exception(f"Failed to get Anthropic completion: {last_error}")

    def _complete_messages_gemini(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        contents, system_instruction = self._messages_to_gemini(messages)
        config = self._make_gemini_config(
            system_instruction,
            temperature,
            max_tokens,
            **kwargs,
        )
        response = self._generate_gemini(contents, config)
        content, tool_calls = self._gemini_response_content(response)

        if return_usage:
            result = {"content": content, "usage": self._gemini_usage(response)}
            if tool_calls:
                result["tool_calls"] = tool_calls
            return result
        if tool_calls:
            return {"content": content, "tool_calls": tool_calls}
        return content

    def _complete_messages_openai_responses(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        payload = self._make_openai_responses_payload(
            messages,
            temperature,
            max_tokens,
            **kwargs,
        )
        deadline = time.monotonic() + self.timeout if self.timeout is not None else None
        for retry in range(OPENAI_OVERLOAD_RETRIES + 1):
            try:
                response = self._generate_openai_response(payload)
                break
            except _OpenAIOverloadError as error:
                retry_after = _retry_after_seconds(error.retry_after)
                if retry == OPENAI_OVERLOAD_RETRIES or retry_after > self.max_backoff:
                    raise
                base = min(
                    self.max_backoff / 1.25,
                    self.initial_backoff * self.backoff_multiplier**retry,
                )
                wait = max(retry_after, base + random.uniform(0, base * 0.25))
                if deadline is not None and time.monotonic() + wait >= deadline:
                    raise
                print(
                    f"[OPENAI_OVERLOAD] model={self.model} attempt={threading.current_thread().name!r} "
                    f"retry={retry + 1}/{OPENAI_OVERLOAD_RETRIES} wait={wait:.1f}s",
                    flush=True,
                )
                time.sleep(wait)
                if deadline is not None and time.monotonic() >= deadline:
                    raise
        content, tool_calls = self._openai_responses_content(response)
        if getattr(response, "status", None) in ("failed", "cancelled"):
            raise IncompleteResponseError(
                _openai_failed_reason(response),
                self._openai_responses_usage(response),
                content=content,
                tool_calls=tool_calls,
            )
        if getattr(response, "status", None) == "incomplete":
            details = getattr(response, "incomplete_details", None)
            reason = (
                details.get("reason")
                if isinstance(details, dict)
                else getattr(details, "reason", None)
            )
            raise IncompleteResponseError(
                reason or "unknown reason",
                self._openai_responses_usage(response),
                content=content,
                tool_calls=tool_calls,
            )
        if return_usage:
            result = {
                "content": content,
                "usage": self._openai_responses_usage(response),
            }
            if tool_calls:
                result["tool_calls"] = tool_calls
            return result
        if tool_calls:
            return {"content": content, "tool_calls": tool_calls}
        return content

    def _complete_messages_codex_responses(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        payload = self._make_codex_responses_payload(
            messages,
            temperature,
            max_tokens,
            **kwargs,
        )
        response = self._generate_codex_response(payload)
        content, tool_calls = self._codex_responses_content(response)
        response_obj = response.get("response") or {}
        if response_obj.get("status") == "incomplete":
            details = response_obj.get("incomplete_details") or {}
            raise IncompleteResponseError(
                details.get("reason") or "unknown reason",
                self._codex_responses_usage(response_obj),
                content=content,
                tool_calls=tool_calls,
            )
        if return_usage:
            result = {
                "content": content,
                "usage": self._codex_responses_usage(response_obj),
            }
            if tool_calls:
                result["tool_calls"] = tool_calls
            return result
        if tool_calls:
            return {"content": content, "tool_calls": tool_calls}
        return content

    def _complete_messages_anthropic(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        payload = self._make_anthropic_payload(
            messages, temperature, max_tokens, **kwargs
        )
        response = self._generate_anthropic_message(payload)
        content, tool_calls = self._anthropic_content(response)
        if response.get("stop_reason") == "max_tokens":
            raise IncompleteResponseError(
                "max_output_tokens",
                self._anthropic_usage(response),
                content=content,
                tool_calls=tool_calls,
            )
        if return_usage:
            result = {
                "content": content,
                "usage": self._anthropic_usage(response),
                "provider_response": self._anthropic_provider_response(response),
            }
            if tool_calls:
                result["tool_calls"] = tool_calls
            return result
        if tool_calls:
            return {"content": content, "tool_calls": tool_calls}
        return content

    def _try_fallback_without_free(self) -> bool:
        """If the current model ends with ':free' and was not found, retry without it.

        Returns True if the non-:free variant validated successfully.
        """
        if not self.model.endswith(":free"):
            return False
        fallback = self.model.removesuffix(":free")
        print(f"⚠ Model '{self.model}' not found. Retrying without :free suffix...")
        self.set_model(fallback)
        return self.validate_model(skip_free_fallback=True)

    def _request_direct_chat(
        self, payload: Dict[str, Any], *, native_gemini: bool = False
    ):
        read_timeout = (
            self.timeout
            if self.timeout is not None
            else (
                GEMINI_ARGON_STREAM_IDLE_TIMEOUT_SECONDS
                if self.model in GEMINI_CHAT_MODELS
                else STREAM_IDLE_TIMEOUT_SECONDS
            )
        )
        if self.provider == "vertex":
            headers = {}  # AuthorizedSession adds and refreshes the ADC token.
        else:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }

        def post(request_headers):
            options = {
                "json": payload,
                "headers": request_headers,
                "stream": True if native_gemini else payload["stream"],
                "timeout": (30, read_timeout),
            }
            if native_gemini:
                model = self.api_model.removeprefix("google/")
                url = (
                    f"{self.base_url.removesuffix('/v1')}/v1beta/models/"
                    f"{model}:streamGenerateContent?alt=sse"
                )
            else:
                url = f"{self.base_url}/chat/completions"
            if (
                self.model != "google/gemini-4-argon:high"
                and self.model not in GEMINI_THINKING_LEVELS
            ):
                return requests.post(url, **options)
            session = (
                AuthorizedSession(self._vertex_credentials)
                if self.provider == "vertex"
                else requests.Session()
            )
            try:
                session.mount("https://", _KeepAliveHTTPAdapter())
                return session.post(url, **options)
            finally:
                session.close()

        retry = 0
        while True:
            response = post(headers)
            if (
                response.status_code not in CHAT_STREAM_ADMISSION_STATUS_CODES
                or retry >= CHAT_STREAM_ADMISSION_RETRIES
                or (
                    self.model in GEMINI_CHAT_MODELS
                    and response.status_code == 503
                )
            ):
                break
            try:
                wait_time = float(response.headers.get("retry-after"))
            except (TypeError, ValueError):
                wait_time = self.initial_backoff * (self.backoff_multiplier**retry)
            wait_time = min(wait_time, self.max_backoff)
            wait_time += random.uniform(0, wait_time * 0.5)
            retry += 1
            print(
                f"[RATE_LIMIT] model={self.model} status={response.status_code} "
                f"retry={retry}/{CHAT_STREAM_ADMISSION_RETRIES} wait={wait_time:.1f}s",
                flush=True,
            )
            response.close()
            time.sleep(wait_time)

        return response

    @staticmethod
    def _parse_direct_chat_completion(
        response,
    ) -> tuple[str, List[Dict[str, Any]], Dict[str, Any], Optional[str]]:
        try:
            body = response.json()
        except ValueError as error:
            raise requests.exceptions.RequestException(
                "Invalid chat completion JSON"
            ) from error
        choices = body.get("choices") if isinstance(body, dict) else None
        if (
            not isinstance(choices, list)
            or not choices
            or not isinstance(choices[0], dict)
            or not isinstance(choices[0].get("message"), dict)
        ):
            raise requests.exceptions.RequestException(
                "Invalid chat completion: missing choice or message"
            )
        choice = choices[0]
        message = choice["message"]
        content = message.get("content") or ""
        if isinstance(content, list):
            content = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            )
        tool_calls = message.get("tool_calls") or []
        usage = body.get("usage") or {}
        if (
            not isinstance(content, str)
            or not isinstance(tool_calls, list)
            or not isinstance(usage, dict)
        ):
            raise requests.exceptions.RequestException(
                "Invalid chat completion content, tool calls, or usage"
            )
        return content, tool_calls, usage, choice.get("finish_reason")

    def _parse_direct_chat_stream(
        self,
        response,
    ) -> tuple[str, List[Dict[str, Any]], Dict[str, Any], Optional[str]]:
        content_parts: List[str] = []
        tool_calls: List[Dict[str, Any]] = []
        usage: Dict[str, Any] = {}
        finish_reason: Optional[str] = None
        gemini = self.model in GEMINI_CHAT_MODELS
        done = False

        def incomplete(reason):
            return IncompleteResponseError(
                reason,
                self._direct_chat_usage(usage),
                content="".join(content_parts),
                tool_calls=tool_calls,
            )

        def lines():
            try:
                yield from response.iter_lines(decode_unicode=True)
            except requests.exceptions.RequestException as error:
                if gemini:
                    raise incomplete(f"stream_interrupted: {error}") from error
                raise

        for raw_line in lines():
            if isinstance(raw_line, bytes):
                raw_line = raw_line.decode("utf-8", errors="replace")
            line = raw_line.strip() if isinstance(raw_line, str) else ""
            if not line or line.startswith(":") or not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if data == "[DONE]":
                done = True
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError as error:
                if gemini:
                    raise incomplete(f"invalid_stream: {error}") from error
                raise requests.exceptions.RequestException(
                    f"Invalid AI Gateway SSE JSON: {data[:2000]}"
                ) from error

            if isinstance(chunk.get("usage"), dict):
                usage = chunk["usage"]

            choices = chunk.get("choices") or []
            if gemini:
                error = (
                    chunk.get("error")
                    or chunk.get("errors")
                    or (choices and choices[0].get("error"))
                )
                if error:
                    raise incomplete(f"gateway_stream_error: {str(error)[:2000]}")
            if not choices:
                continue
            choice = choices[0]
            if choice.get("finish_reason"):
                finish_reason = choice.get("finish_reason")
            delta = choice.get("delta") or {}
            google_delta = (delta.get("extra_content") or {}).get("google") or {}
            content = (
                None if google_delta.get("thought") is True else delta.get("content")
            )
            if isinstance(content, str):
                content_parts.append(content)
            elif isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and isinstance(part.get("text"), str):
                        content_parts.append(part["text"])

            for delta_tool_call in delta.get("tool_calls") or []:
                index = int(delta_tool_call.get("index", len(tool_calls)))
                while len(tool_calls) <= index:
                    tool_calls.append(
                        {
                            "id": "",
                            "type": "function",
                            "function": {"name": "", "arguments": ""},
                        }
                    )
                tool_call = tool_calls[index]
                if delta_tool_call.get("id"):
                    tool_call["id"] = delta_tool_call["id"]
                if delta_tool_call.get("type"):
                    tool_call["type"] = delta_tool_call["type"]
                if delta_tool_call.get("extra_content"):
                    tool_call["extra_content"] = delta_tool_call["extra_content"]
                function = delta_tool_call.get("function") or {}
                if function.get("name"):
                    tool_call["function"]["name"] += function["name"]
                if function.get("arguments"):
                    tool_call["function"]["arguments"] += function["arguments"]

        if gemini:
            if finish_reason is None and not done:
                raise incomplete("stream_ended")
            if finish_reason not in (
                None,
                "stop",
                "length",
                "tool_calls",
                "function_call",
                "content_filter",
                "safety",
            ):
                raise incomplete(f"gateway_stream_error: finish_reason={finish_reason}")
        return "".join(content_parts), tool_calls, usage, finish_reason

    def _direct_chat_usage(self, usage: Dict[str, Any]) -> Dict[str, Any]:
        prompt_details = usage.get("prompt_tokens_details") or {}
        completion_details = usage.get("completion_tokens_details") or {}
        reasoning_tokens = completion_details.get("reasoning_tokens", 0) or 0
        output_tokens = usage.get("completion_tokens", 0) or 0
        if self.model in GEMINI_CHAT_MODELS:
            output_tokens += reasoning_tokens
        normalized = self._normalized_usage(
            input_tokens=usage.get("prompt_tokens", 0) or 0,
            cached_input_tokens=prompt_details.get("cached_tokens", 0) or 0,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
            total_tokens=usage.get("total_tokens", 0) or 0,
            token_details_available=bool(prompt_details or completion_details),
        )
        normalized["cost"] = self._estimate_usage_cost(
            normalized if self.model in GEMINI_CHAT_MODELS else usage
        )
        return normalized

    def _gemini_gateway_native_usage(self, usage: Dict[str, Any]) -> Dict[str, Any]:
        input_tokens = usage.get("promptTokenCount", 0) or 0
        reasoning_tokens = usage.get("thoughtsTokenCount", 0) or 0
        output_tokens = (usage.get("candidatesTokenCount", 0) or 0) + reasoning_tokens
        normalized = self._normalized_usage(
            input_tokens=input_tokens,
            cached_input_tokens=usage.get("cachedContentTokenCount", 0) or 0,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
            total_tokens=usage.get("totalTokenCount", 0) or 0,
            token_details_available="promptTokenCount" in usage,
        )
        normalized["cost"] = self._estimate_usage_cost(normalized)
        return normalized

    def _parse_gemini_gateway_native_stream(self, response):
        content_parts = []
        usage = {}
        finish_reason = None

        def incomplete(reason):
            return IncompleteResponseError(
                reason,
                self._gemini_gateway_native_usage(usage),
                content="".join(content_parts),
            )

        try:
            for raw_line in response.iter_lines(decode_unicode=True):
                line = (
                    raw_line.decode("utf-8")
                    if isinstance(raw_line, bytes)
                    else raw_line
                )
                if not isinstance(line, str) or not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except (TypeError, ValueError) as error:
                    raise incomplete("invalid_stream") from error
                if not isinstance(chunk, dict):
                    raise incomplete("invalid_stream")
                if chunk.get("error"):
                    raise incomplete(f"gateway_stream_error: {chunk['error']}")
                if isinstance(chunk.get("usageMetadata"), dict):
                    usage.update(chunk["usageMetadata"])
                prompt_feedback = chunk.get("promptFeedback") or {}
                if isinstance(prompt_feedback, dict) and prompt_feedback.get("blockReason"):
                    finish_reason = prompt_feedback["blockReason"]
                for candidate in chunk.get("candidates") or []:
                    if candidate.get("finishReason"):
                        finish_reason = candidate["finishReason"]
                    for part in (candidate.get("content") or {}).get("parts") or []:
                        if not part.get("thought") and isinstance(part.get("text"), str):
                            content_parts.append(part["text"])
        except requests.exceptions.RequestException as error:
            raise incomplete(f"stream_interrupted: {error}") from error

        content = "".join(content_parts)
        if finish_reason == "MAX_TOKENS":
            raise incomplete("max_output_tokens")
        if finish_reason is None:
            raise incomplete("stream_ended")
        if finish_reason not in {
            "STOP",
            "SAFETY",
            "RECITATION",
            "BLOCKLIST",
            "PROHIBITED_CONTENT",
            "SPII",
        }:
            raise incomplete(f"finish_reason: {finish_reason}")
        if finish_reason == "STOP" and not content.strip():
            raise incomplete("empty_response")
        return content, self._gemini_gateway_native_usage(usage), finish_reason

    def _complete_messages_direct_chat(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
        return_usage: bool,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        response_format = kwargs.get("response_format") or {}
        schema = (response_format.get("json_schema") or {}).get("schema")
        native_gemini = (
            self.model == "google/gemini-4-argon:high"
            and response_format.get("type") == "json_schema"
            and isinstance(schema, dict)
            and set(kwargs).issubset({"response_format", "reasoning_effort"})
            and any(message.get("role") == "user" for message in messages)
            and all(
                message.get("role") in {"system", "user"}
                and isinstance(message.get("content"), str)
                for message in messages
            )
        )
        if native_gemini:
            system = "\n\n".join(
                message["content"]
                for message in messages
                if message["role"] == "system" and message["content"]
            )
            payload = {
                "contents": [
                    {"role": "user", "parts": [{"text": message["content"]}]}
                    for message in messages
                    if message["role"] == "user"
                ],
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "thinkingConfig": {
                        "thinkingLevel": "HIGH",
                        "includeThoughts": True,
                    },
                    "responseMimeType": "application/json",
                    "responseJsonSchema": schema,
                },
            }
            if system:
                payload["systemInstruction"] = {"parts": [{"text": system}]}
        else:
            payload = self._make_payload(
                messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
        last_error: Optional[BaseException] = None

        for attempt in range(max(1, self.max_retries)):
            response = None
            try:
                response = self._request_direct_chat(payload, native_gemini=native_gemini)
                if response.status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on {self.provider}."
                    )
                if response.status_code >= 400:
                    raise requests.exceptions.HTTPError(
                        f"{self.provider} HTTP {response.status_code}: "
                        f"{getattr(response, 'text', '')[:2000]}",
                        response=response,
                    )

                if native_gemini:
                    content, usage, finish_reason = (
                        self._parse_gemini_gateway_native_stream(response)
                    )
                    provider_response = {
                        "transport": "gemini_native_stream",
                        "finish_reason": finish_reason,
                    }
                    if finish_reason in {
                        "SAFETY",
                        "RECITATION",
                        "BLOCKLIST",
                        "PROHIBITED_CONTENT",
                        "SPII",
                    }:
                        provider_response["stop_reason"] = "refusal"
                        provider_response["stop_details"] = {"category": finish_reason}
                    if return_usage:
                        return {
                            "content": content,
                            "usage": usage,
                            "provider_response": provider_response,
                        }
                    return content
                if payload["stream"]:
                    content, tool_calls, usage, finish_reason = (
                        self._parse_direct_chat_stream(response)
                    )
                else:
                    content, tool_calls, usage, finish_reason = (
                        self._parse_direct_chat_completion(response)
                    )
                if finish_reason == "length":
                    raise IncompleteResponseError(
                        "max_output_tokens",
                        self._direct_chat_usage(usage),
                        content=content,
                        tool_calls=tool_calls,
                    )
                if (
                    self.model in GEMINI_CHAT_MODELS
                    and not content.strip()
                    and not tool_calls
                    and finish_reason not in {"content_filter", "safety"}
                ):
                    raise IncompleteResponseError(
                        "empty_response",
                        self._direct_chat_usage(usage),
                        content=content,
                    )

                if return_usage:
                    result: Dict[str, Any] = {
                        "content": content,
                        "usage": self._direct_chat_usage(usage),
                    }
                    if payload["stream"] and self.model in GEMINI_CHAT_MODELS:
                        result["provider_response"] = {
                            "transport": "vertex_chat_stream" if self.provider == "vertex" else "gateway_chat_stream",
                            "finish_reason": finish_reason,
                        }
                    if tool_calls:
                        result["tool_calls"] = tool_calls
                    return result
                if tool_calls:
                    return {"content": content, "tool_calls": tool_calls}
                return content
            except (
                ModelNotFoundError,
                IncompleteResponseError,
            ):
                raise
            except requests.exceptions.HTTPError as error:
                status_code = (
                    error.response.status_code if error.response is not None else None
                )
                last_error = error
                if (
                    status_code is not None
                    and status_code < 500
                    and status_code != 429
                ) or (
                    status_code == 503
                    and self.model in GEMINI_CHAT_MODELS
                ):
                    raise
            except requests.exceptions.RequestException as error:
                last_error = error
            finally:
                if response is not None:
                    response.close()

            if attempt < max(1, self.max_retries) - 1:
                wait_time = min(
                    self.initial_backoff * (self.backoff_multiplier**attempt),
                    self.max_backoff,
                )
                wait_time += random.uniform(0, wait_time * 0.1)
                time.sleep(wait_time)

        raise Exception(
            f"Failed after {max(1, self.max_retries)} attempts: {last_error}"
        )

    def validate_model(self, skip_free_fallback: bool = False) -> bool:
        """Check that the model exists before starting a run.

        For OpenRouter, if the model name ends with ':free' and returns 404,
        automatically retries without the ':free' suffix.

        Returns:
            True if the model is available.

        Raises:
            ModelNotFoundError: If the model does not exist.
        """
        if self.provider == "gemini":
            contents, system_instruction = self._messages_to_gemini(
                [{"role": "user", "content": "Hi"}]
            )
            config = self._make_gemini_config(
                system_instruction,
                temperature=0.0,
                max_tokens=1,
            )
            try:
                self._generate_gemini(contents, config)
                return True
            except ModelNotFoundError:
                raise
            except genai_errors.APIError as e:
                if getattr(e, "code", None) == 429:
                    return True
                raise
            except Exception as e:
                message = str(e).lower()
                if "429" in message or "resource_exhausted" in message:
                    return True
                print(
                    f"⚠ Could not validate model (Gemini error: {e}), proceeding anyway..."
                )
                return True

        if self.provider == "openai_responses":
            try:
                validation_tokens = (
                    128 if self.model == "openai/gpt-5-mini:minimal" else 16
                )
                self._generate_openai_response(
                    self._make_openai_responses_payload(
                        [{"role": "user", "content": "Hi"}],
                        _temperature=0.0,
                        max_tokens=validation_tokens,
                    )
                )
                return True
            except ModelNotFoundError:
                raise
            except Exception as e:
                status_code = getattr(e, "status_code", None)
                if status_code == 429:
                    return True
                message = str(e).lower()
                cause = e.__cause__
                if (
                    isinstance(e, _OpenAIOverloadError)
                    or (
                        isinstance(e, IncompleteResponseError)
                        and isinstance(cause, APIError)
                        and _is_openai_overload(cause)
                    )
                    or (status_code is not None and int(status_code) >= 500)
                    or any(
                        f"error code: {code}" in message
                        for code in (500, 502, 503, 504)
                    )
                ):
                    print(
                        f"⚠ Could not validate model (transient OpenAI error: {e}), "
                        "proceeding anyway..."
                    )
                    return True
                raise

        if self.provider == "codex_responses":
            try:
                self._generate_codex_response(
                    self._make_codex_responses_payload(
                        [{"role": "user", "content": "Reply with OK."}],
                        _temperature=0.0,
                        _max_tokens=16,
                    )
                )
                return True
            except ModelNotFoundError:
                raise
            except Exception as error:
                if "429" in str(error):
                    return True
                raise

        if self.provider == "xai_responses":
            response = requests.get(
                f"{self.base_url}/models",
                headers=self._xai_headers(self.api_key),
                timeout=min(self.timeout, 30) if self.timeout is not None else 30,
            )
            if response.status_code == 401:
                raise RuntimeError("xAI API authentication failed (HTTP 401). Check XAI_API_KEY.")
            if response.status_code == 404:
                raise ModelNotFoundError(f"Model '{self.model}' not found on xAI API.")
            if response.status_code >= 400 and response.status_code != 429:
                raise requests.exceptions.HTTPError(
                    f"xAI API HTTP {response.status_code}: {response.text[:2000]}",
                    response=response,
                )
            if response.status_code == 200:
                body = response.json()
                model_ids = {
                    item.get("id")
                    for item in body.get("data", [])
                    if isinstance(item, dict) and isinstance(item.get("id"), str)
                }
                if model_ids and self.api_model not in model_ids:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on xAI API."
                    )
            return True

        if self.provider == "meta_responses":
            try:
                self._generate_meta_response(
                    self._make_meta_responses_payload(
                        [{"role": "user", "content": "Reply with OK."}],
                        _temperature=0.0,
                        max_tokens=256,
                    )
                )
                return True
            except ModelNotFoundError:
                raise
            except Exception as error:
                if "429" in str(error):
                    return True
                raise

        if self.provider == "anthropic":
            try:
                self._generate_anthropic_message(
                    self._make_anthropic_payload(
                        [{"role": "user", "content": "Hi"}],
                        1.0,
                        16,
                    )
                )
                return True
            except ModelNotFoundError:
                raise
            except Exception as error:
                if "429" in str(error):
                    return True
                raise

        if self.provider == "vertex":
            payload = self._make_payload(
                [{"role": "user", "content": "Hi"}],
                temperature=0.0,
                max_tokens=16,
            )
            response = None
            try:
                response = self._request_direct_chat(payload)
                if response.status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on {self.provider} (HTTP 404)."
                    )
                if response.status_code == 429:
                    return True
                if response.status_code >= 500:
                    print(
                        f"⚠ Could not validate model (transient {self.provider} "
                        f"HTTP {response.status_code}), proceeding anyway..."
                    )
                    return True
                if response.status_code >= 400:
                    raise requests.exceptions.HTTPError(
                        f"{self.provider} HTTP {response.status_code}: "
                        f"{response.text[:2000]}",
                        response=response,
                    )
                return True
            finally:
                if response is not None:
                    response.close()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "BruMark",
        }
        # Send a minimal request to check if the model exists
        payload = self._make_payload(
            [{"role": "user", "content": "Hi"}],
            temperature=0.0,
            max_tokens=1,
        )
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
                timeout=min(self.timeout, 30) if self.timeout is not None else 30,
            )
            if response.status_code == 404:
                raise ModelNotFoundError(
                    f"Model '{self.model}' not found on {self.provider} (HTTP 404)."
                )
            if response.status_code == 400:
                # Some providers return 400 for invalid models
                try:
                    body = response.json()
                    err_msg = body.get("error", {}).get("message", "")
                    if (
                        "not found" in err_msg.lower()
                        or "invalid model" in err_msg.lower()
                    ):
                        raise ModelNotFoundError(
                            f"Model '{self.model}' not found: {err_msg}"
                        )
                except (ValueError, KeyError):
                    pass
            # Any other status (including 429 rate limit) means the model exists
            return True
        except ModelNotFoundError:
            if not skip_free_fallback and self._try_fallback_without_free():
                return True
            raise
        except requests.exceptions.RequestException as e:
            # Network errors during validation are non-fatal — assume model exists
            print(
                f"⚠ Could not validate model (network error: {e}), proceeding anyway..."
            )
            return True

    def complete_messages(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 0.3,
        max_tokens: int = 8192,
        return_usage: bool = False,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        """Get a completion from the model using raw messages array.

        Args:
            messages: Array of message dicts
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            return_usage: If True, returns dict with content and usage info
            **kwargs: Additional parameters to pass to the API
        """
        assistant_prefill = kwargs.pop("assistant_prefill", None)
        request_messages = self._with_assistant_prefill(messages, assistant_prefill)

        if self.provider == "gemini":
            return self._apply_assistant_prefill(
                self._complete_messages_gemini(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        if self.provider == "openai_responses":
            return self._apply_assistant_prefill(
                self._complete_messages_openai_responses(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        if self.provider == "codex_responses":
            return self._apply_assistant_prefill(
                self._complete_messages_codex_responses(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        if self.provider == "xai_responses":
            return self._apply_assistant_prefill(
                self._complete_messages_xai_responses(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        if self.provider == "meta_responses":
            return self._apply_assistant_prefill(
                self._complete_messages_meta_responses(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        if self.provider == "anthropic":
            return self._apply_assistant_prefill(
                self._complete_messages_anthropic(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        if self.provider in ("baseten", "vertex"):
            return self._apply_assistant_prefill(
                self._complete_messages_direct_chat(
                    request_messages,
                    temperature,
                    max_tokens,
                    return_usage,
                    **kwargs,
                ),
                assistant_prefill,
            )

        payload = self._make_payload(
            request_messages,
            temperature,
            max_tokens,
            **kwargs,
        )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "BruMark",
        }

        last_error = None
        rate_limit_retries = (
            max(self.max_retries, CEREBRAS_RATE_LIMIT_RETRIES)
            if self.provider == "cerebras"
            else self.max_retries
        )
        total_attempts = max(self.max_retries, rate_limit_retries)
        for attempt in range(total_attempts):
            try:
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )

                if response.status_code == 429:
                    if self.provider == "openrouter" and is_openrouter_free_model(
                        self.model
                    ):
                        try:
                            error = response.json().get("error") or {}
                            metadata = error.get("metadata") or {}
                            error_message = str(error.get("message") or "").lower()
                        except (AttributeError, ValueError):
                            metadata = {}
                            error_message = ""
                        limit_header = response.headers.get(
                            "X-RateLimit-Limit",
                            response.headers.get("x-ratelimit-limit"),
                        )
                        remaining_header = response.headers.get(
                            "X-RateLimit-Remaining",
                            response.headers.get("x-ratelimit-remaining"),
                        )
                        try:
                            daily_limit = int(limit_header) > 20
                        except (TypeError, ValueError):
                            daily_limit = False
                        daily_exhausted = remaining_header == "0" and (
                            daily_limit
                            or "daily" in error_message
                            or "per day" in error_message
                        )
                        if daily_exhausted and not metadata.get("provider_code"):
                            raise ProviderQuotaError(
                                "OpenRouter free-model daily limit reached: "
                                f"{response.text[:1000]}"
                            )

                    retry_after = response.headers.get("Retry-After")
                    if retry_after:
                        try:
                            wait_time = float(retry_after)
                        except ValueError:
                            wait_time = min(
                                self.initial_backoff
                                * (self.backoff_multiplier**attempt),
                                self.max_backoff,
                            )
                    else:
                        wait_time = min(
                            self.initial_backoff * (self.backoff_multiplier**attempt),
                            self.max_backoff,
                        )
                        wait_time += random.uniform(0, wait_time * 0.1)

                    if attempt < rate_limit_retries - 1:
                        print(
                            f"Rate limited (HTTP 429) - attempt {attempt + 1}/{rate_limit_retries}, "
                            f"waiting {wait_time:.1f}s..."
                        )
                        time.sleep(wait_time)
                        continue
                    raise requests.exceptions.HTTPError(
                        f"Rate limited after {rate_limit_retries} attempts.",
                        response=response,
                    )

                if response.status_code == 404:
                    raise ModelNotFoundError(
                        f"Model '{self.model}' not found on {self.provider}."
                    )

                if response.status_code >= 400:
                    raise requests.exceptions.HTTPError(
                        f"{self.provider} HTTP {response.status_code}: {response.text[:2000]}",
                        response=response,
                    )
                result = response.json()

                if "choices" in result and len(result["choices"]) > 0:
                    choice = result["choices"][0]
                    message = choice["message"]
                    raw_content = message.get("content")
                    content = self._apply_assistant_prefill(
                        "" if raw_content is None else raw_content,
                        assistant_prefill,
                    )

                    if return_usage or choice.get("finish_reason") == "length":
                        usage = result.get("usage", {})
                        cost = 0.0
                        for header_name in [
                            "x-openrouter-cost",
                            "x-cost",
                            "openrouter-cost",
                        ]:
                            header_cost = response.headers.get(header_name)
                            if header_cost:
                                try:
                                    cost = float(header_cost)
                                    break
                                except (ValueError, TypeError):
                                    pass
                        if cost == 0.0:
                            cost = usage.get("cost", 0.0)
                        if cost == 0.0:
                            cost = usage.get("total_cost", 0.0)
                        if cost == 0.0:
                            cost = result.get("total_cost", 0.0)

                        if cost == 0.0:
                            cost = self._estimate_usage_cost(usage)

                        if cost > 1.0 and usage.get("total_tokens", 0) < 10000:
                            cost = cost / 1000.0

                        prompt_details = usage.get("prompt_tokens_details") or {}
                        completion_details = (
                            usage.get("completion_tokens_details") or {}
                        )
                        normalized_usage = self._normalized_usage(
                            input_tokens=usage.get("prompt_tokens", 0),
                            cached_input_tokens=prompt_details.get("cached_tokens", 0),
                            output_tokens=usage.get("completion_tokens", 0),
                            reasoning_tokens=completion_details.get(
                                "reasoning_tokens", 0
                            ),
                            total_tokens=usage.get("total_tokens", 0),
                            cost=cost,
                            token_details_available=(
                                "prompt_tokens_details" in usage
                                or "completion_tokens_details" in usage
                            ),
                        )
                        if choice.get("finish_reason") == "length":
                            raise IncompleteResponseError(
                                "max_output_tokens",
                                normalized_usage,
                                content=content,
                                tool_calls=message.get("tool_calls"),
                            )
                        return_obj = {
                            "content": content,
                            "usage": normalized_usage,
                        }
                        if "tool_calls" in message:
                            return_obj["tool_calls"] = message["tool_calls"]
                        return return_obj
                    else:
                        if "tool_calls" in message:
                            return {
                                "content": content,
                                "tool_calls": message["tool_calls"],
                            }
                        return content
                else:
                    raise ValueError(f"Unexpected response format: {result}")

            except ModelNotFoundError:
                raise
            except requests.exceptions.HTTPError as e:
                if e.response and e.response.status_code < 500:
                    raise
                last_error = e
            except requests.exceptions.RequestException as e:
                last_error = e

            retry_budget = self.max_retries
            if (
                self.provider == "cerebras"
                and isinstance(last_error, requests.exceptions.HTTPError)
                and last_error.response is not None
                and last_error.response.status_code == 429
            ):
                retry_budget = rate_limit_retries

            if attempt < retry_budget - 1:
                wait_time = min(
                    self.initial_backoff * (self.backoff_multiplier**attempt),
                    self.max_backoff,
                )
                wait_time += random.uniform(0, wait_time * 0.1)
                time.sleep(wait_time)
            else:
                raise Exception(f"Failed after {retry_budget} attempts: {last_error}")

        raise Exception(f"Failed to get completion: {last_error}")

    def complete(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 8192,
        return_usage: bool = False,
        **kwargs,
    ) -> Union[str, Dict[str, Any]]:
        """Get a completion from the model."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return self.complete_messages(
            messages, temperature, max_tokens, return_usage, **kwargs
        )

    def complete_with_metadata(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 8192,
        **kwargs,
    ) -> Dict[str, Any]:
        """Get a completion with metadata (usage stats, etc.).

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters to pass to the API

        Returns:
            Dictionary with response and metadata
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        if self.provider in {
            "anthropic",
            "vertex",
            "baseten",
            "gemini",
            "xai_responses",
            "meta_responses",
            "openai_responses",
            "codex_responses",
        }:
            start_time = time.time()
            result = self.complete_messages(
                messages,
                temperature,
                max_tokens,
                return_usage=True,
                **kwargs,
            )
            return {
                "content": result.get("content", ""),
                "usage": result.get("usage", {}),
                "model": self.api_model,
                "elapsed_time": time.time() - start_time,
            }

        assistant_prefill = kwargs.pop("assistant_prefill", None)
        request_messages = self._with_assistant_prefill(messages, assistant_prefill)
        payload = self._make_payload(
            request_messages,
            temperature,
            max_tokens,
            **kwargs,
        )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "BruMark",
        }

        start_time = time.time()
        response = requests.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
            timeout=self.timeout,
        )
        elapsed_time = time.time() - start_time

        response.raise_for_status()
        result = response.json()

        # Extract content and metadata
        if "choices" in result and len(result["choices"]) > 0:
            return {
                "content": self._apply_assistant_prefill(
                    result["choices"][0]["message"]["content"],
                    assistant_prefill,
                ),
                "usage": result.get("usage", {}),
                "model": result.get("model"),
                "elapsed_time": elapsed_time,
            }
        raise ValueError("Unexpected response format from API")

    def set_model(self, model: str):
        """Change the model.

        Args:
            model: New model identifier
        """
        self._configure_provider(model)


class MultiModelClient:
    """Client that can manage multiple models."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize multi-model client.

        Args:
            api_key: OpenRouter API key
        """
        self.api_key = api_key
        self.clients: Dict[str, OpenRouterClient] = {}

    def get_client(self, model: str) -> OpenRouterClient:
        """Get or create a client for a specific model.

        Args:
            model: Model identifier

        Returns:
            OpenRouterClient instance
        """
        if model not in self.clients:
            self.clients[model] = OpenRouterClient(api_key=self.api_key, model=model)
        return self.clients[model]

    def complete(
        self, model: str, prompt: str, system_prompt: Optional[str] = None, **kwargs
    ) -> str:
        """Get a completion from a specific model.

        Args:
            model: Model identifier
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional parameters

        Returns:
            Model response text
        """
        client = self.get_client(model)
        return client.complete(prompt, system_prompt, **kwargs)
