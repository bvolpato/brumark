import json
import socket
from types import SimpleNamespace

import pytest
import requests
from google.auth.credentials import AnonymousCredentials
from google.genai import types as genai_types
from urllib3.exceptions import MaxRetryError, NameResolutionError, ProtocolError

from src.benchmark_version import CURRENT_BENCHMARK_VERSION
from src.llm_client import (
    ANTHROPIC_BASE_URL,
    ANTHROPIC_MODELS,
    ANTHROPIC_TASK_BUDGET_BETA,
    BASETEN_DIRECT_BASE_URL,
    CEREBRAS_BASE_URL,
    CODEX_RESPONSES_MODELS,
    FIREWORKS_BASE_URL,
    IncompleteResponseError,
    META_RESPONSES_BASE_URL,
    META_RESPONSES_MODELS,
    ModelNotFoundError,
    OPENAI_RESPONSES_MODELS,
    OPENROUTER_BASE_URL,
    XAI_BASE_URL,
    XAI_RESPONSES_MODELS,
    MultiModelClient,
    OpenRouterClient,
    ProviderQuotaError,
    _is_openai_model_not_found,
    _is_session_key_error,
    _reset_disabled_api_keys_for_tests,
    _resolve_provider,
    max_output_tokens_for_model,
    normalize_model_name,
    reasoning_effort_for_model,
    temperature_for_model,
)


class FakeResponse:
    status_code = 200
    headers = {}

    def json(self):
        return {
            "choices": [{"message": {"content": "ok"}}],
            "usage": {
                "prompt_tokens": 1,
                "completion_tokens": 1,
                "total_tokens": 2,
                "prompt_tokens_details": {"cached_tokens": 1},
                "completion_tokens_details": {"reasoning_tokens": 1},
            },
        }

    def raise_for_status(self):
        return None


class FakeOpenAIStream:
    def __init__(self, response):
        self.final_response = response
        self.response = SimpleNamespace(headers={})

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        pass

    def __iter__(self):
        yield SimpleNamespace(
            type=f"response.{getattr(self.final_response, 'status', 'completed')}",
            response=self.final_response,
        )




def streaming_responses(responses):
    def create(**kwargs):
        assert kwargs["stream"] is True
        return FakeOpenAIStream(responses.create(**kwargs))

    return SimpleNamespace(create=create)


@pytest.fixture(autouse=True)
def reset_disabled_api_keys():
    _reset_disabled_api_keys_for_tests()
    yield
    _reset_disabled_api_keys_for_tests()




def test_resolve_provider_routes_mapped_models_to_direct_fireworks(monkeypatch):
    monkeypatch.setenv("FIREWORKS_API_KEY", "general-fireworks-key")

    config = _resolve_provider("moonshotai/kimi-k2.5")

    assert config["provider"] == "fireworks"
    assert config["base_url"] == FIREWORKS_BASE_URL
    assert config["api_key"] == "general-fireworks-key"
    assert config["api_model"] == "accounts/fireworks/models/kimi-k2p5"


def test_resolve_provider_uses_firepass_key_for_kimi_26(monkeypatch):
    monkeypatch.setenv("FIREWORKS_API_KEY", "general-fireworks-key")
    monkeypatch.setenv("FIREWORKS_FIREPASS_KEY", "kimi-firepass")

    config = _resolve_provider("moonshotai/kimi-k2.6")

    assert config["provider"] == "fireworks"
    assert config["api_key"] == "kimi-firepass"
    assert config["api_model"] == "accounts/fireworks/routers/kimi-k2p6-turbo"


def test_resolve_provider_routes_google_models_to_gemini(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key-a,gemini-key-b")
    monkeypatch.setattr("src.llm_client.random.choice", lambda keys: keys[-1])

    config = _resolve_provider("google/gemini-3.1-pro-preview")

    assert config["provider"] == "gemini"
    assert config["base_url"] is None
    assert config["api_key"] == "gemini-key-b"
    assert config["api_model"] == "gemini-3.1-pro-preview"


def test_resolve_provider_routes_direct_anthropic_model(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    model = "anthropic/sonnet-5:xhigh"

    config = _resolve_provider(model)

    assert config["provider"] == "anthropic"
    assert config["base_url"] == ANTHROPIC_BASE_URL
    assert config["api_key"] == "anthropic-key"
    assert config["api_model"] == ANTHROPIC_MODELS[model]




class FakeStreamResponse:
    def __init__(self, status_code=200, lines=None, body=None):
        self.status_code = status_code
        self.text = ""
        self.headers = {}
        self.lines = lines or []
        self.body = body
        self.closed = False

    def iter_lines(self, decode_unicode=False):
        assert decode_unicode is True
        return iter(self.lines)

    def json(self):
        return self.body

    def close(self):
        self.closed = True


@pytest.mark.parametrize(
    ("model", "efforts"),
    [
        ("google/gemini-4-hydrogen", ("low", "medium", "high", "xhigh")),
    ],
)
def test_vertex_flash_sends_named_level_and_counts_reasoning(monkeypatch, model, efforts):
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    credentials = object()
    monkeypatch.setattr("src.llm_client.google.auth.default", lambda **_: (credentials, None))
    response = FakeStreamResponse(lines=[
        'data: {"choices":[{"delta":{"content":"thought","extra_content":{"google":{"thought":true}}}}]}',
        'data: {"choices":[{"delta":{"content":"42"},"finish_reason":"stop"}],"usage":{"prompt_tokens":2,"completion_tokens":1,"completion_tokens_details":{"reasoning_tokens":3},"total_tokens":6}}',
        'data: [DONE]',
    ])

    def session(adc):
        assert adc is credentials

        def post(url, *, json, headers, **kwargs):
            assert url == (
                "https://aiplatform.googleapis.com/v1/projects/test-project/"
                "locations/global/endpoints/openapi/chat/completions"
            )
            assert not headers and kwargs["stream"]
            assert json["model"] == model
            assert json["extra_body"]["google"]["thinking_config"]["thinking_level"] == effort.upper()
            assert "reasoning_effort" not in json and "thinking_level" not in json
            return response

        return SimpleNamespace(post=post, mount=lambda *args: None, close=lambda: None)

    monkeypatch.setattr("src.llm_client.AuthorizedSession", session)
    for effort in efforts:
        client = OpenRouterClient(
            model=f"{model}:{effort}",
            base_url="https://example.invalid/v1",
        )
        result = client.complete("Answer", return_usage=True)
        assert isinstance(result, dict)
        assert result["content"] == "42"
        assert result["usage"]["output_tokens"] == 4
        assert result["provider_response"]["transport"] == "vertex_chat_stream"












































@pytest.mark.parametrize(
    ("model", "api_model"),
    [
        ("anthropic/opus-5:high", "claude-opus-5"),
        ("anthropic/haiku-5.5:high", "claude-haiku-5-5"),
    ],
)
def test_resolve_provider_routes_released_models_to_released_api_model(
    monkeypatch, model, api_model
):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")

    config = _resolve_provider(model)

    assert config["provider"] == "anthropic"
    assert config["api_model"] == api_model






def test_baseten_retries_throttling_before_generation(monkeypatch):
    monkeypatch.setenv("BASETEN_API_KEY", "baseten-key")
    statuses = [429, 503, 200]
    sleeps = []

    class FakeStream:
        def __init__(self, status_code):
            self.status_code = status_code
            self.headers = {"retry-after": "4"} if status_code == 429 else {}
            self.text = '{"error":"Rate limit exceeded"}'

        def close(self):
            return None

        def iter_lines(self, decode_unicode=False):
            chunks = [
                'data: {"choices":[{"delta":{"content":"ok"}}]}',
                'data: {"choices":[{"delta":{}}],"usage":{"prompt_tokens":1,'
                '"completion_tokens":1,"total_tokens":2}}',
                "data: [DONE]",
            ]
            yield from chunks

    monkeypatch.setattr(
        "src.llm_client.requests.post",
        lambda url, json, headers, stream, timeout: FakeStream(statuses.pop(0)),
    )
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    monkeypatch.setattr("src.llm_client.random.uniform", lambda low, high: 0.0)
    client = OpenRouterClient(
        model="baseten/deepseek-ai/DeepSeek-V4.1-Flash:max",
        max_retries=1,
        initial_backoff=2.0,
    )

    result = client.complete_messages(
        [{"role": "user", "content": "hi"}], temperature=0, max_tokens=16
    )

    assert result == "ok"
    # Retry-After honored first, then exponential backoff.
    assert sleeps == [4.0, 4.0]


def test_resolve_provider_routes_baseten_direct_model(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("BASETEN_API_KEY", "baseten-key")

    model = "baseten/deepseek-ai/DeepSeek-V4.1-Flash:max"
    config = _resolve_provider(model)

    assert config["provider"] == "baseten"
    assert config["base_url"] == BASETEN_DIRECT_BASE_URL
    assert config["api_key"] == "baseten-key"
    assert config["api_model"] == "deepseek-ai/DeepSeek-V4.1-Flash"
    assert reasoning_effort_for_model(model, "none") == "max"
    # Baseten stops generating at 32768 for this model whatever max_tokens says.
    assert max_output_tokens_for_model(model, 128_000) == 32_768






def test_resolve_provider_routes_cerebras_model(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("CEREBRAS_API_KEY", "cerebras-key")

    config = _resolve_provider("cerebras/gemma-4-31b")

    assert config["provider"] == "cerebras"
    assert config["base_url"] == CEREBRAS_BASE_URL
    assert config["api_key"] == "cerebras-key"
    assert config["api_model"] == "gemma-4-31b"


@pytest.mark.parametrize("model", sorted(OPENAI_RESPONSES_MODELS))
def test_resolve_provider_routes_direct_models_to_openai_responses(monkeypatch, model):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    config = _resolve_provider(model)

    assert config["provider"] == "openai_responses"
    assert config["base_url"] is None
    assert config["api_key"] == "openai-key"
    assert config["api_model"] == OPENAI_RESPONSES_MODELS[model]


@pytest.mark.parametrize(
    ("model", "api_model"),
    [
        ("codex/gpt-5.4:low", "gpt-5.4"),
        ("codex/gpt-5.4-mini:low", "gpt-5.4-mini"),
        ("codex/gpt-5.5:low", "gpt-5.5"),
        ("codex/gpt-5.6-luna:low", "gpt-5.6-luna"),
        ("codex/gpt-6-luna:low", "gpt-6-luna"),
    ],
)
def test_resolve_provider_routes_codex_model_to_codex_responses(
    monkeypatch, model, api_model
):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    config = _resolve_provider(model)

    assert model in CODEX_RESPONSES_MODELS
    assert config["provider"] == "codex_responses"
    assert config["base_url"] is None
    assert config["api_key"] is None
    assert config["api_key_env"] is None
    assert config["api_model"] == api_model




def test_resolve_provider_routes_muse_model_to_meta_responses(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("META_MODEL_API_KEY", "meta-key")

    config = _resolve_provider("meta/muse-spark-1.1:medium")

    assert "meta/muse-spark-1.1:medium" in META_RESPONSES_MODELS
    assert config["provider"] == "meta_responses"
    assert config["base_url"] == META_RESPONSES_BASE_URL
    assert config["api_key"] == "meta-key"
    assert config["api_key_env"] == "META_MODEL_API_KEY"
    assert config["api_model"] == "muse-spark-1.1"


def test_resolve_provider_routes_muse_13_to_contributor_model(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("META_MODEL_API_KEY", "meta-key")

    config = _resolve_provider("meta/muse-spark-1.3:xhigh")

    assert config["provider"] == "meta_responses"
    assert config["base_url"] == META_RESPONSES_BASE_URL
    assert config["api_key"] == "meta-key"
    assert config["api_key_env"] == "META_MODEL_API_KEY"
    assert config["api_model"] == "muse-spark-1.3-contributor"


def test_resolve_provider_uses_openai_key_fallback(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_KEY", "fallback-openai-key")

    config = _resolve_provider("openai/gpt-5.6-sol:high")

    assert config["provider"] == "openai_responses"
    assert config["api_key_env"] == "OPENAI_KEY"
    assert config["api_key"] == "fallback-openai-key"


def test_resolve_provider_uses_direct_openai_key_override(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "default-openai-key")

    config = _resolve_provider("openai/gpt-5.5", "one-run-key")

    assert config["provider"] == "openai_responses"
    assert config["api_key_env"] == "api_key override"
    assert config["api_key"] == "one-run-key"
    assert config["api_model"] == "gpt-5.5"


def test_gemini_client_keeps_one_random_key_for_trajectory(monkeypatch):
    client_creations = []
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key-a,gemini-key-b")
    monkeypatch.setattr("src.llm_client.random.choice", lambda keys: keys[-1])

    class FakeModels:
        def generate_content(self, model, contents, config):
            return SimpleNamespace(
                candidates=[
                    SimpleNamespace(
                        content=SimpleNamespace(
                            parts=[SimpleNamespace(text="ok", function_call=None)]
                        )
                    )
                ],
                usage_metadata=None,
                text="ok",
            )

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            client_creations.append(api_key)
            self.models = FakeModels()

    monkeypatch.setattr("src.llm_client.genai.Client", FakeGenaiClient)

    client = OpenRouterClient(model="google/gemini-3.1-pro-preview")
    assert client.complete("hi") == "ok"
    assert client.complete("hi again") == "ok"

    assert client.api_key == "gemini-key-b"
    assert client_creations == ["gemini-key-b"]


def test_gemini_key_error_disables_key_and_retries_with_next_key(monkeypatch):
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "bad-key,good-key")
    monkeypatch.setattr("src.llm_client.random.choice", lambda keys: keys[0])

    class FakeKeyError(Exception):
        code = 429

    class FakeModels:
        def __init__(self, api_key):
            self.api_key = api_key

        def generate_content(self, model, contents, config):
            calls.append(self.api_key)
            if self.api_key == "bad-key":
                raise FakeKeyError("quota exceeded")
            return SimpleNamespace(
                candidates=[
                    SimpleNamespace(
                        content=SimpleNamespace(
                            parts=[SimpleNamespace(text="ok", function_call=None)]
                        )
                    )
                ],
                usage_metadata=None,
                text="ok",
            )

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            self.models = FakeModels(api_key)

    monkeypatch.setattr("src.llm_client.genai.Client", FakeGenaiClient)

    client = OpenRouterClient(model="google/gemini-3.1-pro-preview", max_retries=1)
    assert client.complete("hi") == "ok"

    assert calls == ["bad-key", "good-key"]
    assert client.api_key == "good-key"

    next_client = OpenRouterClient(model="google/gemini-3.1-pro-preview")
    assert next_client.api_key == "good-key"


def test_gemini_deadline_exceeded_does_not_disable_session_key(monkeypatch):
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key-a,gemini-key-b")
    monkeypatch.setattr("src.llm_client.random.choice", lambda keys: keys[0])

    class FakeDeadlineError(Exception):
        code = 504

    class FakeModels:
        def generate_content(self, model, contents, config):
            calls.append(model)
            raise FakeDeadlineError(
                "504 DEADLINE_EXCEEDED. Deadline expired before operation could complete."
            )

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            self.models = FakeModels()

    monkeypatch.setattr("src.llm_client.genai.Client", FakeGenaiClient)

    client = OpenRouterClient(
        model="google/gemini-3.1-pro-preview",
        max_retries=1,
    )

    with pytest.raises(Exception, match="DEADLINE_EXCEEDED"):
        client.complete("hi")

    assert client.api_key == "gemini-key-a"
    next_client = OpenRouterClient(model="google/gemini-3.1-pro-preview")
    assert next_client.api_key == "gemini-key-a"
    assert calls == ["gemini-3.1-pro-preview"]


def test_transient_provider_errors_are_not_session_key_errors():
    for message in [
        "504 DEADLINE_EXCEEDED",
        "503 UNAVAILABLE: high demand",
        "499 CANCELLED",
        "deadline expired before operation could complete",
    ]:
        assert _is_session_key_error(Exception(message)) is False

    assert _is_session_key_error(Exception("quota exceeded")) is True
    assert _is_session_key_error(Exception("insufficient credits")) is True


def test_gemini_completion_uses_genai_client_and_schema(monkeypatch):
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")

    class FakeModels:
        def generate_content(self, model, contents, config):
            calls.append({"model": model, "contents": contents, "config": config})
            return SimpleNamespace(
                candidates=[
                    SimpleNamespace(
                        content=SimpleNamespace(
                            parts=[
                                SimpleNamespace(
                                    text='{"answers":["ok"]}', function_call=None
                                )
                            ]
                        )
                    )
                ],
                usage_metadata=SimpleNamespace(
                    prompt_token_count=2,
                    candidates_token_count=3,
                    total_token_count=5,
                ),
                text='{"answers":["ok"]}',
            )

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            calls.append({"api_key": api_key, "http_options": http_options})
            self.models = FakeModels()

    monkeypatch.setattr("src.llm_client.genai.Client", FakeGenaiClient)

    client = OpenRouterClient(model="google/gemini-3.1-pro-preview", timeout=7)
    result = client.complete_messages(
        [{"role": "system", "content": "be terse"}, {"role": "user", "content": "hi"}],
        temperature=0,
        max_tokens=128,
        return_usage=True,
        response_format={
            "type": "json_schema",
            "json_schema": {"schema": {"type": "object"}},
        },
    )

    assert result["content"] == '{"answers":["ok"]}'
    assert result["usage"]["total_tokens"] == 5
    assert calls[0]["api_key"] == "gemini-key"
    assert calls[0]["http_options"].timeout == 7000
    assert calls[1]["model"] == "gemini-3.1-pro-preview"
    assert calls[1]["config"].system_instruction == "be terse"
    assert calls[1]["config"].max_output_tokens == 128
    assert calls[1]["config"].service_tier == "flex"
    assert calls[1]["config"].http_options.timeout == 7000
    assert calls[1]["config"].response_mime_type == "application/json"
    assert result["usage"]["cost"] == pytest.approx(0.00004)


def test_gemini_tool_calls_return_openai_shape(monkeypatch):
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")

    class FakeModels:
        def generate_content(self, model, contents, config):
            calls.append({"model": model, "contents": contents, "config": config})
            return SimpleNamespace(
                candidates=[
                    SimpleNamespace(
                        content=SimpleNamespace(
                            parts=[
                                SimpleNamespace(
                                    text=None,
                                    function_call=SimpleNamespace(
                                        id="call_1",
                                        name="submit_answer",
                                        args={"answer": "42"},
                                    ),
                                )
                            ]
                        )
                    )
                ],
                usage_metadata=None,
                text="",
            )

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            self.models = FakeModels()

    monkeypatch.setattr("src.llm_client.genai.Client", FakeGenaiClient)

    client = OpenRouterClient(model="google/gemini-3.1-pro-preview")
    result = client.complete_messages(
        [{"role": "user", "content": "answer"}],
        return_usage=True,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "description": "Submit answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    assert result["tool_calls"] == [
        {
            "id": "call_1",
            "type": "function",
            "function": {"name": "submit_answer", "arguments": '{"answer": "42"}'},
        }
    ]
    assert calls[0]["config"].tools[0].function_declarations[0].name == "submit_answer"


def test_anthropic_completion_uses_xhigh_structured_output_and_usage(monkeypatch):
    calls = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")

    class FakeAnthropicResponse:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "content": [{"type": "text", "text": '{"answers":["ok"]}'}],
                "stop_reason": "end_turn",
                "usage": {
                    "input_tokens": 2,
                    "cache_read_input_tokens": 1,
                    "output_tokens": 5,
                    "output_tokens_details": {"thinking_tokens": 3},
                },
            }

    def fake_post(url, json, headers, timeout):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return FakeAnthropicResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(
        model="anthropic/sonnet-5:xhigh",
        reasoning_effort="none",
        anthropic_task_budget=112_000,
        timeout=7,
    )
    result = client.complete_messages(
        [
            {"role": "system", "content": "be terse"},
            {"role": "user", "content": "hi"},
        ],
        temperature=0,
        max_tokens=128_000,
        return_usage=True,
        response_format={
            "type": "json_schema",
            "json_schema": {"schema": {"type": "object"}},
        },
    )

    payload = calls[0]["json"]
    assert calls[0]["url"] == f"{ANTHROPIC_BASE_URL}/messages"
    assert calls[0]["headers"]["x-api-key"] == "anthropic-key"
    assert calls[0]["headers"]["anthropic-beta"] == ANTHROPIC_TASK_BUDGET_BETA
    assert payload["model"] == "claude-sonnet-5"
    assert payload["max_tokens"] == 128_000
    assert payload["system"] == "be terse"
    assert payload["thinking"] == {"type": "adaptive"}
    assert payload["temperature"] == 1.0
    assert payload["output_config"] == {
        "effort": "xhigh",
        "format": {"type": "json_schema", "schema": {"type": "object"}},
        "task_budget": {"type": "tokens", "total": 112_000},
    }
    assert result["content"] == '{"answers":["ok"]}'
    assert result["usage"]["input_tokens"] == 3
    assert result["usage"]["cached_input_tokens"] == 1
    assert result["usage"]["output_tokens"] == 5
    assert result["usage"]["reasoning_tokens"] == 3
    assert result["usage"]["total_tokens"] == 8
    assert result["usage"]["cost"] == pytest.approx(0.0000542)


def test_anthropic_profile_retries_once_with_rotated_token(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    tokens = iter(["expired", "rotated"])
    sent = []

    class FakeProfile:
        def available(self):
            return True

        def headers(self):
            return {"Authorization": f"Bearer {next(tokens)}"}

    class FakeResponse:
        text = ""

        def __init__(self, status_code):
            self.status_code = status_code

        def json(self):
            return {
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

        def close(self):
            return None

    def fake_post(url, json, headers, timeout):
        sent.append(headers)
        return FakeResponse(401 if "expired" in headers["Authorization"] else 200)

    monkeypatch.setattr("src.llm_client._ANTHROPIC_PROFILE", FakeProfile())
    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(
        model="anthropic/sonnet-5:high",
        max_retries=1,
        anthropic_task_budget=20_000,
    )
    content = client.complete(prompt="hi", max_tokens=16)

    assert content == "ok"
    assert client.api_model == "claude-sonnet-5"
    assert [headers["Authorization"] for headers in sent] == [
        "Bearer expired",
        "Bearer rotated",
    ]
    assert all("x-api-key" not in headers for headers in sent)
    assert sent[0]["anthropic-beta"] == f"oauth-2025-04-20,{ANTHROPIC_TASK_BUDGET_BETA}"


def test_anthropic_refusal_keeps_provider_classification(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    stop_details = {"type": "refusal", "category": "cyber", "explanation": "no"}

    class FakeRefusalResponse:
        status_code = 200

        def json(self):
            return {
                "id": "msg_refusal",
                "model": "claude-opus-5",
                "content": [{"type": "thinking", "thinking": "", "signature": "sig"}],
                "stop_reason": "refusal",
                "stop_details": stop_details,
                "usage": {"input_tokens": 12, "output_tokens": 3},
            }

    monkeypatch.setattr(
        "src.llm_client.requests.post",
        lambda url, json, headers, timeout: FakeRefusalResponse(),
    )
    client = OpenRouterClient(model="anthropic/opus-5:low", max_retries=1)

    result = client.complete_messages(
        [{"role": "user", "content": "hi"}],
        temperature=0,
        max_tokens=16,
        return_usage=True,
    )

    assert result["content"] == ""
    assert result["provider_response"] == {
        "id": "msg_refusal",
        "model": "claude-opus-5",
        "stop_reason": "refusal",
        "stop_details": stop_details,
        "content_block_types": ["thinking"],
        "usage": {"input_tokens": 12, "output_tokens": 3},
    }


def test_anthropic_retries_rate_limit_and_overload_before_generation(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    statuses = [429, 529, 200]
    sleeps = []

    class FakeAnthropicResponse:
        text = '{"type":"error"}'

        def __init__(self, status_code):
            self.status_code = status_code
            self.headers = {"retry-after": "7"} if status_code == 429 else {}

        def close(self):
            return None

        def json(self):
            return {
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

    monkeypatch.setattr(
        "src.llm_client.requests.post",
        lambda url, json, headers, timeout: FakeAnthropicResponse(statuses.pop(0)),
    )
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    monkeypatch.setattr("src.llm_client.random.uniform", lambda low, high: 0.0)
    client = OpenRouterClient(
        model="anthropic/opus-5:high", max_retries=1, initial_backoff=2.0
    )

    result = client.complete_messages(
        [{"role": "user", "content": "hi"}], temperature=0, max_tokens=16
    )

    assert result == "ok"
    assert sleeps == [7.0, 4.0]


def test_anthropic_rate_limit_error_surfaces_after_admission_retries(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    posts = []

    class FakeRateLimitResponse:
        status_code = 429
        headers = {"retry-after": "0"}
        text = '{"type":"error","error":{"type":"rate_limit_error"}}'

        def close(self):
            return None

    def fake_post(url, json, headers, timeout):
        posts.append(url)
        return FakeRateLimitResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    monkeypatch.setattr("src.llm_client.time.sleep", lambda seconds: None)
    monkeypatch.setattr("src.llm_client.ANTHROPIC_ADMISSION_RETRIES", 2)
    client = OpenRouterClient(model="anthropic/opus-5:high", max_retries=1)

    with pytest.raises(Exception, match="Anthropic HTTP 429"):
        client.complete_messages(
            [{"role": "user", "content": "hi"}], temperature=0, max_tokens=16
        )

    assert len(posts) == 3


def test_anthropic_task_budget_validation(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_KEY", raising=False)

    with pytest.raises(ValueError, match="at least 20000"):
        OpenRouterClient(
            model="anthropic/sonnet-5:max",
            anthropic_task_budget=19_999,
        )

    with pytest.raises(ValueError, match="only be used with direct Anthropic"):
        OpenRouterClient(
            model="openai/gpt-5.6-sol:high",
            anthropic_task_budget=112_000,
        )


def test_anthropic_schema_removes_unsupported_array_bounds():
    schema = {
        "type": "object",
        "properties": {
            "answers": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 12,
                "maxItems": 12,
            }
        },
    }

    converted = OpenRouterClient._anthropic_json_schema(schema)

    assert converted["properties"]["answers"] == {
        "type": "array",
        "items": {"type": "string"},
    }




















def test_anthropic_tool_calls_and_results_use_native_blocks(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    content = [
        {"type": "thinking", "thinking": "", "signature": "sig"},
        {
            "type": "tool_use",
            "id": "tool_1",
            "name": "submit_answer",
            "input": {"answer": "42"},
        },
    ]

    class FakeAnthropicResponse:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {"content": content, "stop_reason": "tool_use", "usage": {}}

    monkeypatch.setattr(
        "src.llm_client.requests.post",
        lambda *_args, **_kwargs: FakeAnthropicResponse(),
    )
    client = OpenRouterClient(model="anthropic/sonnet-5:xhigh")
    result = client.complete_messages(
        [{"role": "user", "content": "answer"}],
        return_usage=True,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "description": "Submit answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    tool_call = result["tool_calls"][0]
    assert tool_call["function"] == {
        "name": "submit_answer",
        "arguments": '{"answer": "42"}',
    }
    messages, system = OpenRouterClient._messages_to_anthropic(
        [
            {"role": "assistant", "tool_calls": [tool_call]},
            {
                "role": "tool",
                "tool_call_id": "tool_1",
                "content": "Answer submitted.",
            },
        ]
    )
    assert system is None
    assert messages == [
        {"role": "assistant", "content": content},
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "tool_1",
                    "content": "Answer submitted.",
                }
            ],
        },
    ]


def test_gemini_tool_history_preserves_thought_signature(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    gemini_part = SimpleNamespace(
        text=None,
        thought_signature=b"sig",
        function_call=SimpleNamespace(
            id="call_1",
            name="submit_answer",
            args={"answer": "42"},
        ),
    )

    class FakeModels:
        def generate_content(self, model, contents, config):
            return SimpleNamespace(
                candidates=[
                    SimpleNamespace(content=SimpleNamespace(parts=[gemini_part]))
                ],
                usage_metadata=None,
                text="",
            )

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            self.models = FakeModels()

    monkeypatch.setattr("src.llm_client.genai.Client", FakeGenaiClient)

    client = OpenRouterClient(model="google/gemini-3.1-pro-preview")
    result = client.complete_messages(
        [{"role": "user", "content": "answer"}],
        return_usage=True,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "description": "Submit answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    tool_call = result["tool_calls"][0]
    assert tool_call["_gemini_part"] is gemini_part

    contents, _ = OpenRouterClient._messages_to_gemini(
        [{"role": "assistant", "tool_calls": [tool_call]}]
    )
    assert contents[0].parts[0].thought_signature == b"sig"
    assert contents[0].parts[0].function_call.name == "submit_answer"


def test_fireworks_completion_uses_direct_model_and_omits_openrouter_fields(
    monkeypatch,
):
    calls = []
    monkeypatch.setenv("FIREWORKS_FIREPASS_KEY", "kimi-firepass")

    def fake_post(url, json, headers, timeout):
        calls.append(
            {
                "url": url,
                "json": json,
                "headers": headers,
                "timeout": timeout,
            }
        )
        return FakeResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(model="moonshotai/kimi-k2.6", timeout=5)
    result = client.complete_messages([{"role": "user", "content": "hi"}])

    assert result == "ok"
    assert calls[0]["url"] == f"{FIREWORKS_BASE_URL}/chat/completions"
    assert calls[0]["headers"]["Authorization"] == "Bearer kimi-firepass"
    assert calls[0]["json"]["model"] == "accounts/fireworks/routers/kimi-k2p6-turbo"
    assert "service_tier" not in calls[0]["json"]
    assert "provider" not in calls[0]["json"]


def test_assistant_prefill_is_sent_and_reattached(monkeypatch):
    calls = []
    monkeypatch.setenv("FIREWORKS_FIREPASS_KEY", "kimi-firepass")

    def fake_post(url, json, headers, timeout):
        calls.append(
            {
                "url": url,
                "json": json,
                "headers": headers,
                "timeout": timeout,
            }
        )
        return FakeResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(model="moonshotai/kimi-k2.6", timeout=5)
    result = client.complete_messages(
        [{"role": "user", "content": "write code"}],
        assistant_prefill="```python\n",
        return_usage=True,
    )

    assert result["content"] == "```python\nok"
    assert result["usage"]["total_tokens"] == 2
    assert result["usage"]["cached_input_tokens"] == 1
    assert result["usage"]["reasoning_tokens"] == 1
    assert calls[0]["json"]["messages"][-1] == {
        "role": "assistant",
        "content": "```python\n",
    }


def test_openrouter_completion_keeps_openrouter_payload_fields(monkeypatch):
    calls = []
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    def fake_post(url, json, headers, timeout):
        calls.append(
            {
                "url": url,
                "json": json,
                "headers": headers,
                "timeout": timeout,
            }
        )
        return FakeResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(model="openai/gpt-oss-20b:free", timeout=5)
    result = client.complete_messages([{"role": "user", "content": "hi"}])

    assert result == "ok"
    assert calls[0]["url"] == f"{OPENROUTER_BASE_URL}/chat/completions"
    assert calls[0]["headers"]["Authorization"] == "Bearer openrouter-key"
    assert calls[0]["json"]["model"] == "openai/gpt-oss-20b:free"
    assert "service_tier" not in calls[0]["json"]


def test_openrouter_null_content_is_treated_as_empty_response(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    class NullContentResponse(FakeResponse):
        def json(self):
            return {
                "choices": [{"message": {"content": None}}],
                "usage": {
                    "prompt_tokens": 1,
                    "completion_tokens": 1,
                    "total_tokens": 2,
                },
            }

    monkeypatch.setattr(
        "src.llm_client.requests.post",
        lambda *args, **kwargs: NullContentResponse(),
    )

    client = OpenRouterClient(model="tencent/hy3:high", timeout=5)

    assert client.complete_messages([{"role": "user", "content": "hi"}]) == ""
    result = client.complete_messages(
        [{"role": "user", "content": "hi"}],
        return_usage=True,
    )
    assert result["content"] == ""


@pytest.mark.parametrize("content", [None, "partial answer"])
@pytest.mark.parametrize("return_usage", [False, True])
def test_openrouter_length_finish_preserves_partial_output_and_usage(
    monkeypatch, content, return_usage
):
    calls = []

    class CappedResponse(FakeResponse):
        def json(self):
            return {
                "choices": [
                    {"message": {"content": content}, "finish_reason": "length"}
                ],
                "usage": {
                    "prompt_tokens": 20,
                    "completion_tokens": 128000,
                    "total_tokens": 128020,
                },
            }

    def fake_post(*args, **kwargs):
        calls.append(kwargs)
        return CappedResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(api_key="test", model="openai/gpt-oss-120b:free")
    with pytest.raises(IncompleteResponseError, match="max_output_tokens") as error:
        client.complete_messages(
            [{"role": "user", "content": "answer"}],
            max_tokens=128000,
            return_usage=return_usage,
        )
    assert error.value.content == (content or "")
    assert error.value.usage["completion_tokens"] == 128000
    assert error.value.usage["total_tokens"] == 128020
    assert len(calls) == 1


def test_openrouter_paid_completion_uses_flex_service_tier(monkeypatch):
    calls = []
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    def fake_post(url, json, headers, timeout):
        calls.append(json)
        return FakeResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(model="anthropic/claude-sonnet-4", timeout=5)
    client.complete_messages([{"role": "user", "content": "hi"}])

    assert calls[0]["service_tier"] == "flex"


def test_openrouter_free_alias_omits_flex_service_tier(monkeypatch):
    calls = []
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    def fake_post(url, json, headers, timeout):
        calls.append(json)
        return FakeResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(model="openai/gpt-oss-120b:free", timeout=5)
    client.complete_messages([{"role": "user", "content": "hi"}])

    assert "service_tier" not in calls[0]


def test_other_openai_models_stay_on_openrouter(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    config = _resolve_provider("openai/gpt-oss-20b:free")

    assert config["provider"] == "openrouter"
    assert config["api_key"] == "openrouter-key"


def test_google_free_models_use_openrouter(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    config = _resolve_provider("google/gemma-4-31b-it:free")

    assert config["provider"] == "openrouter"
    assert config["api_key"] == "openrouter-key"
    assert config["api_model"] == "google/gemma-4-31b-it:free"


@pytest.mark.parametrize(
    "model",
    [
        "deepseek/deepseek-v4-flash",
        "deepseek/deepseek-v4-pro",
    ],
)
def test_deepseek_v4_models_use_openrouter(monkeypatch, model):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    config = _resolve_provider(model)

    assert config["provider"] == "openrouter"
    assert config["api_key"] == "openrouter-key"
    assert config["api_model"] == model


def test_deepseek_v4_payload_enables_openrouter_reasoning(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    client = OpenRouterClient(
        model="deepseek/deepseek-v4-flash",
        reasoning_effort="high",
    )
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=128,
    )

    assert payload["reasoning"] == {"enabled": True, "effort": "high"}


@pytest.mark.parametrize(
    ("api_model", "effort"),
    [
        (api_model, effort)
        for api_model in (
            "deepseek/deepseek-v4-flash-0731",
            "deepseek/deepseek-v4-pro-0813",
        )
        for effort in ("low", "high", "max")
    ],
)
def test_dated_deepseek_v4_variants_force_reasoning_effort(
    monkeypatch, api_model, effort
):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")
    model = f"{api_model}:{effort}"

    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="minimal")
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=128,
    )

    assert config["provider"] == "openrouter"
    assert config["api_model"] == api_model
    assert reasoning_effort_for_model(model, "minimal") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == api_model
    assert payload["reasoning"] == {"enabled": True, "effort": effort}




def test_openrouter_luna_judge_uses_low_effort(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")
    model = "openrouter/openai/gpt-6-luna:low"

    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="xhigh")
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}], temperature=0.1, max_tokens=512
    )

    assert config["provider"] == "openrouter"
    assert config["api_model"] == "openai/gpt-6-luna"
    assert payload["reasoning"] == {"enabled": True, "effort": "low"}


def test_openrouter_daily_free_limit_aborts_without_retry(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")
    posts = []
    sleeps = []

    class FakeResponse:
        status_code = 429
        text = '{"error":{"message":"Rate limit exceeded"}}'

        def __init__(self):
            self.headers = {
                "X-RateLimit-Limit": "1000",
                "X-RateLimit-Remaining": "0",
            }

        def json(self):
            return {"error": {"message": "Rate limit exceeded", "metadata": {}}}

    def fake_post(url, **kwargs):
        posts.append((url, kwargs))
        return FakeResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    client = OpenRouterClient(
        model="recursive/flint-v1.0:free", max_retries=3, initial_backoff=0.01
    )

    with pytest.raises(ProviderQuotaError, match="daily limit"):
        client.complete("Say OK.")

    assert len(posts) == 1
    assert sleeps == []


def test_openrouter_per_minute_free_limit_remains_retryable(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")
    posts = []
    sleeps = []

    class FakeResponse:
        text = '{"error":{"message":"Rate limit exceeded"}}'

        def __init__(self, status_code):
            self.status_code = status_code
            self.headers = (
                {
                    "X-RateLimit-Limit": "20",
                    "X-RateLimit-Remaining": "0",
                    "Retry-After": "0",
                }
                if status_code == 429
                else {}
            )

        def json(self):
            if self.status_code == 429:
                return {"error": {"message": "Rate limit exceeded", "metadata": {}}}
            return {"choices": [{"message": {"content": "ok"}}]}

    def fake_post(url, **kwargs):
        posts.append((url, kwargs))
        return FakeResponse(429 if len(posts) == 1 else 200)

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    client = OpenRouterClient(
        model="recursive/flint-v1.0:free", max_retries=2, initial_backoff=0.01
    )

    assert client.complete("Say OK.") == "ok"
    assert len(posts) == 2
    assert sleeps == [0.0]


@pytest.mark.parametrize("effort", ["low", "high"])
def test_tencent_hy3_reasoning_variants_route_to_free_slug(monkeypatch, effort):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    model = f"tencent/hy3:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="xhigh")
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=128,
    )

    assert config["provider"] == "openrouter"
    assert config["api_model"] == "tencent/hy3:free"
    assert reasoning_effort_for_model(model, "xhigh") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == "tencent/hy3:free"
    assert payload["reasoning"] == {"enabled": True, "effort": effort}
    assert "service_tier" not in payload


def test_tencent_hy3_free_baseline_keeps_no_think_mode(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-key")

    client = OpenRouterClient(model="tencent/hy3:free", reasoning_effort="xhigh")
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=128,
    )

    assert reasoning_effort_for_model("tencent/hy3:free", "xhigh") == "none"
    assert normalize_model_name("tencent/hy3:free") == "tencent/hy3"
    assert payload["model"] == "tencent/hy3:free"
    assert "reasoning" not in payload
    assert "service_tier" not in payload


@pytest.mark.parametrize(
    ("requested_effort", "expected_effort"),
    [
        ("none", "none"),
        ("minimal", "low"),
        ("low", "low"),
        ("medium", "medium"),
        ("high", "high"),
        ("xhigh", "high"),
        ("max", "high"),
    ],
)
def test_cerebras_payload_maps_reasoning_effort(
    monkeypatch, requested_effort, expected_effort
):
    monkeypatch.setenv("CEREBRAS_API_KEY", "cerebras-key")

    client = OpenRouterClient(
        model="cerebras/gemma-4-31b",
        reasoning_effort=requested_effort,
    )
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=128,
    )

    assert (
        reasoning_effort_for_model("cerebras/gemma-4-31b", requested_effort)
        == expected_effort
    )
    assert payload["reasoning_effort"] == expected_effort
    if expected_effort == "none":
        assert "reasoning_format" not in payload
    else:
        assert payload["reasoning_format"] == "parsed"


def test_cerebras_response_format_strips_array_bounds(monkeypatch):
    monkeypatch.setenv("CEREBRAS_API_KEY", "cerebras-key")

    client = OpenRouterClient(model="cerebras/gemma-4-31b")
    payload = client._make_payload(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=128,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "answers",
                "schema": {
                    "type": "object",
                    "properties": {
                        "answers": {
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": 2,
                            "maxItems": 2,
                        }
                    },
                },
            },
        },
    )

    assert payload["response_format"]["json_schema"]["schema"]["properties"][
        "answers"
    ] == {
        "type": "array",
        "items": {"type": "string"},
    }


def test_cerebras_rate_limit_retries_three_times_even_with_single_attempt_budget(
    monkeypatch,
):
    calls = []
    monkeypatch.setenv("CEREBRAS_API_KEY", "cerebras-key")
    monkeypatch.setattr("src.llm_client.time.sleep", lambda *_args: None)
    monkeypatch.setattr("src.llm_client.random.uniform", lambda *_args: 0.0)

    class FakeRateLimitedResponse:
        status_code = 429
        headers = {"Retry-After": "0"}
        text = "rate limit"

    class FakeOkResponse(FakeResponse):
        status_code = 200

    responses = [
        FakeRateLimitedResponse(),
        FakeRateLimitedResponse(),
        FakeOkResponse(),
    ]

    def fake_post(url, json, headers, timeout):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return responses[len(calls) - 1]

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(
        model="cerebras/gemma-4-31b",
        max_retries=1,
    )
    result = client.complete_messages([{"role": "user", "content": "hi"}])

    assert result == "ok"
    assert len(calls) == 3


def test_cerebras_rate_limit_failure_reports_three_attempts(monkeypatch):
    calls = []
    monkeypatch.setenv("CEREBRAS_API_KEY", "cerebras-key")
    monkeypatch.setattr("src.llm_client.time.sleep", lambda *_args: None)
    monkeypatch.setattr("src.llm_client.random.uniform", lambda *_args: 0.0)

    class FakeRateLimitedResponse:
        status_code = 429
        headers = {"Retry-After": "0"}
        text = "rate limit"

    def fake_post(url, json, headers, timeout):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return FakeRateLimitedResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)

    client = OpenRouterClient(
        model="cerebras/gemma-4-31b",
        max_retries=1,
    )

    with pytest.raises(
        Exception,
        match="Rate limited after 3 attempts.",
    ):
        client.complete_messages([{"role": "user", "content": "hi"}])

    assert len(calls) == 3


def test_openai_responses_completion_maps_schema_tools_and_usage(monkeypatch):
    calls = []
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeResponses:
        def create(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(
                output_text='{"answers":["ok"]}',
                output=[],
                usage=SimpleNamespace(
                    input_tokens=2,
                    input_tokens_details=SimpleNamespace(cached_tokens=1),
                    output_tokens=3,
                    output_tokens_details=SimpleNamespace(reasoning_tokens=2),
                    total_tokens=5,
                ),
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            calls.append(kwargs)
            self.responses = streaming_responses(FakeResponses())

    monkeypatch.setattr("src.llm_client.OpenAI", FakeOpenAI)

    client = OpenRouterClient(model="openai/gpt-5.6-sol:xhigh", timeout=7)
    result = client.complete_messages(
        [{"role": "system", "content": "be terse"}, {"role": "user", "content": "hi"}],
        temperature=0,
        max_tokens=128,
        return_usage=True,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "answers",
                "strict": True,
                "schema": {"type": "object"},
            },
        },
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "description": "Submit answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    assert calls[0] == {
        "api_key": "openai-key",
        "timeout": 7,
        "max_retries": 0,
    }
    assert calls[1]["model"] == "gpt-5.6-sol"
    assert calls[1]["input"] == [
        {"role": "system", "content": "be terse"},
        {"role": "user", "content": "hi"},
    ]
    assert calls[1]["max_output_tokens"] == 128
    assert calls[1]["store"] is False
    assert calls[1]["include"] == ["reasoning.encrypted_content"]
    assert calls[1]["reasoning"] == {"effort": "xhigh"}
    assert calls[1]["prompt_cache_key"] == f"brumark-{CURRENT_BENCHMARK_VERSION}"
    assert calls[1]["prompt_cache_retention"] == "24h"
    assert "temperature" not in calls[1]
    assert calls[1]["text"]["format"] == {
        "type": "json_schema",
        "name": "answers",
        "strict": True,
        "schema": {"type": "object"},
    }
    assert calls[1]["tools"] == [
        {
            "type": "function",
            "name": "submit_answer",
            "description": "Submit answer",
            "parameters": {"type": "object"},
            "strict": False,
        }
    ]
    assert result["content"] == '{"answers":["ok"]}'
    assert result["usage"] == {
        "prompt_tokens": 2,
        "completion_tokens": 3,
        "total_tokens": 5,
        "input_tokens": 2,
        "cached_input_tokens": 1,
        "output_tokens": 3,
        "reasoning_tokens": 2,
        "cost": pytest.approx(6.54e-05),
        "token_details_available": True,
    }


def test_codex_responses_completion_maps_payload_and_usage(monkeypatch):
    calls = []
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setattr(
        "src.llm_client.get_codex_access_token",
        lambda: ("codex-access", "acct_1"),
    )
    monkeypatch.setattr(
        "src.llm_client.codex_headers",
        lambda access, account: {
            "Authorization": f"Bearer {access}",
            "ChatGPT-Account-ID": account,
        },
    )

    def fake_stream(payload, headers, timeout):
        calls.append({"payload": payload, "headers": headers, "timeout": timeout})
        return {
            "text": '{"answers":["ok"]}',
            "response": {
                "usage": {
                    "input_tokens": 2,
                    "input_tokens_details": {"cached_tokens": 1},
                    "output_tokens": 3,
                    "output_tokens_details": {"reasoning_tokens": 2},
                    "total_tokens": 5,
                },
                "output": [],
            },
        }

    monkeypatch.setattr("src.llm_client.stream_codex_response", fake_stream)

    client = OpenRouterClient(model="codex/gpt-5.4-mini:low", timeout=7)
    result = client.complete_messages(
        [{"role": "system", "content": "be terse"}, {"role": "user", "content": "hi"}],
        temperature=0,
        max_tokens=128,
        return_usage=True,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "answers",
                "strict": True,
                "schema": {"type": "object"},
            },
        },
    )

    assert calls[0]["headers"] == {
        "Authorization": "Bearer codex-access",
        "ChatGPT-Account-ID": "acct_1",
    }
    assert calls[0]["timeout"] == 7
    assert calls[0]["payload"] == {
        "model": "gpt-5.4-mini",
        "input": [{"role": "user", "content": "hi"}],
        "instructions": "be terse",
        "store": False,
        "stream": True,
        "reasoning": {"effort": "low"},
        "text": {
            "format": {
                "type": "json_schema",
                "name": "answers",
                "strict": True,
                "schema": {"type": "object"},
            }
        },
    }
    assert result["content"] == '{"answers":["ok"]}'
    assert result["usage"] == {
        "prompt_tokens": 2,
        "completion_tokens": 3,
        "total_tokens": 5,
        "input_tokens": 2,
        "cached_input_tokens": 1,
        "output_tokens": 3,
        "reasoning_tokens": 2,
        "cost": pytest.approx(0.000014325),
        "token_details_available": True,
    }


def test_codex_responses_replays_tool_calls_without_stored_items():
    client = OpenRouterClient(model="codex/gpt-5.4-mini:low")

    first_payload = client._make_codex_responses_payload(
        [{"role": "user", "content": "use tool"}],
        _temperature=0,
        _max_tokens=128,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "guess_code",
                    "description": "Guess code",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )
    assert first_payload["store"] is False

    _content, tool_calls = client._codex_responses_content(
        {
            "text": "",
            "response": {
                "output": [
                    {"id": "rs_1", "type": "reasoning", "summary": []},
                    {
                        "id": "fc_1",
                        "type": "function_call",
                        "call_id": "call_1",
                        "name": "guess_code",
                        "arguments": "{}",
                    },
                ]
            },
        }
    )
    assert "_responses_output" not in tool_calls[0]

    continuation_payload = client._make_codex_responses_payload(
        [
            {"role": "user", "content": "use tool"},
            {
                "role": "assistant",
                "tool_calls": tool_calls,
            },
            {"role": "tool", "tool_call_id": "call_1", "content": "+"},
        ],
        _temperature=0,
        _max_tokens=128,
    )
    assert continuation_payload["store"] is False
    assert {"id": "rs_1", "type": "reasoning", "summary": []} not in (
        continuation_payload["input"]
    )


def test_openai_responses_incomplete_output_raises_with_usage(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(
                status="incomplete",
                incomplete_details=SimpleNamespace(reason="max_output_tokens"),
                output_text='{"answers":["partial"]}',
                output=[],
                usage=SimpleNamespace(
                    input_tokens=2,
                    input_tokens_details=SimpleNamespace(cached_tokens=1),
                    output_tokens=128,
                    output_tokens_details=SimpleNamespace(reasoning_tokens=127),
                    total_tokens=130,
                ),
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = streaming_responses(FakeResponses())

    monkeypatch.setattr("src.llm_client.OpenAI", FakeOpenAI)

    client = OpenRouterClient(model="openai/gpt-5.6-sol:xhigh")

    with pytest.raises(IncompleteResponseError, match="max_output_tokens") as error:
        client.complete_messages([{"role": "user", "content": "hi"}])

    assert error.value.usage["completion_tokens"] == 128
    assert error.value.usage["cached_input_tokens"] == 1
    assert error.value.usage["reasoning_tokens"] == 127
    assert error.value.content == '{"answers":["partial"]}'


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_gpt_56_sol_output_tokens_are_clamped_to_model_limit(effort):
    model = f"openai/gpt-5.6-sol:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


@pytest.mark.parametrize(
    ("model", "limit"),
    [
        ("cohere/north-mini-code", 64_000),
        ("dots-studio/dots-3-note-preview", 460_800),
        ("google/gemma-4-26b-a4b-it", 32_768),
        ("google/gemma-4-31b-it", 32_768),
        ("liquid/lfm-2.5-2.6b", 8_192),
        ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", 65_536),
        ("nvidia/nemotron-3-ultra-550b-a55b", 65_536),
        ("nvidia/nemotron-3.5-lightning", 65_536),
        ("nvidia/nemotron-3.5-super-vl", 131_072),
        ("recursive/flint-v1.0", 235_929),
        ("xingchen-agi/xing4.0-29b-a4b", 235_929),
    ],
)
@pytest.mark.parametrize("free_suffix", [False, True])
def test_openrouter_free_models_respect_catalog_output_limits(model, limit, free_suffix):
    model_id = f"{model}:free" if free_suffix else model
    assert max_output_tokens_for_model(model_id, 1_000_000) == limit
    assert max_output_tokens_for_model(model_id, 8_000) == min(limit, 8_000)


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_gpt_54_mini_output_tokens_are_clamped_to_model_limit(effort):
    model = f"openai/gpt-5.4-mini:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_codex_gpt_54_mini_output_tokens_are_clamped_to_model_limit(effort):
    model = f"codex/gpt-5.4-mini:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_codex_gpt_54_output_tokens_are_clamped_to_model_limit(effort):
    model = f"codex/gpt-5.4:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_codex_gpt_55_output_tokens_are_clamped_to_model_limit(effort):
    model = f"codex/gpt-5.5:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


def test_codex_gpt_56_luna_low_forces_reasoning_and_output_limit():
    model = "codex/gpt-5.6-luna:low"
    assert reasoning_effort_for_model(model, "xhigh") == "low"
    assert max_output_tokens_for_model(model, 131072) == 128_000


@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high"])
def test_gpt_5_mini_output_tokens_are_clamped_to_model_limit(effort):
    model = f"openai/gpt-5-mini:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_gpt_54_nano_output_tokens_are_clamped_to_model_limit(effort):
    model = f"openai/gpt-5.4-nano:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert max_output_tokens_for_model(model, 64000) == 64000


@pytest.mark.parametrize(
    "family",
    [
        "sonnet-5",
        "opus-5",
        "sonnet-5.5",
        "opus-5.5",
        "mythos-5.2",
        "fable-5.2",
        "haiku-5.5",
    ],
)
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_anthropic_output_tokens_are_clamped_to_model_limit(family, effort):
    model = f"anthropic/{family}:{effort}"
    assert max_output_tokens_for_model(model, 131072) == 128_000
    assert reasoning_effort_for_model(model, "none") == effort
    assert temperature_for_model(model, 0.0) == 1.0


@pytest.mark.parametrize("family", ["fable-5.2", "mythos-5.2"])
def test_anthropic_52_uses_released_model_and_adaptive_thinking(monkeypatch, family):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    client = OpenRouterClient(model=f"anthropic/{family}:max", reasoning_effort="low")
    payload = client._make_anthropic_payload(
        [{"role": "user", "content": "Answer"}], temperature=0, max_tokens=128_000
    )
    assert payload["model"] == f"claude-{family.replace('.', '-')}"
    assert payload["thinking"] == {"type": "adaptive"}
    assert payload["output_config"] == {"effort": "max"}


def test_openai_404_only_maps_model_errors_to_model_not_found():
    model_error = SimpleNamespace(
        status_code=404,
        body={"code": "model_not_found", "message": "Model not found"},
    )
    item_error = SimpleNamespace(
        status_code=404,
        body={
            "code": None,
            "message": "Item with id 'rs_1' not found because store is false",
        },
    )

    assert _is_openai_model_not_found(model_error) is True
    assert _is_openai_model_not_found(item_error) is False


@pytest.mark.parametrize(
    "model",
    [
        "openai/gpt-5.5",
        "openai/gpt-5.4",
    ],
)
def test_openai_responses_reasoning_effort_is_configurable(monkeypatch, model):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    client = OpenRouterClient(model=model, reasoning_effort="high")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=128,
    )

    assert payload["reasoning"] == {"effort": "high"}
    assert client.provider == "openai_responses"
    assert payload["model"] == model.removeprefix("openai/")

    with pytest.raises(
        ValueError, match="Unsupported OpenAI Responses reasoning effort"
    ):
        OpenRouterClient(model=model, reasoning_effort="extreme")




@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh", "max"])
@pytest.mark.parametrize("model_name", ["gpt-6-sol", "gpt-6-luna"])
def test_gpt_6_variants_route_to_released_model_and_force_reasoning(
    monkeypatch, model_name, effort
):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    model = f"openai/{model_name}:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="high")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=131072,
    )

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == model_name
    assert config["api_key_env"] == "OPENAI_API_KEY"
    assert reasoning_effort_for_model(model, "high") == effort
    assert payload["model"] == model_name
    assert payload["reasoning"] == {"effort": effort}
    assert max_output_tokens_for_model(model, 131072) == 128_000




@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_gpt_54_mini_variant_forces_named_reasoning(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    model = f"openai/gpt-5.4-mini:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="high")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=128,
    )

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == "gpt-5.4-mini"
    assert reasoning_effort_for_model(model, "high") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == "gpt-5.4-mini"
    assert payload["reasoning"] == {"effort": effort}


@pytest.mark.parametrize(
    ("model_base", "api_model"),
    [
        ("codex/gpt-5.4", "gpt-5.4"),
        ("codex/gpt-5.4-mini", "gpt-5.4-mini"),
        ("codex/gpt-5.5", "gpt-5.5"),
    ],
)
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_codex_gpt_54_variant_forces_named_reasoning(
    monkeypatch, model_base, api_model, effort
):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)

    model = f"{model_base}:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="high")
    payload = client._make_codex_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        _max_tokens=128,
    )

    assert config["provider"] == "codex_responses"
    assert config["api_model"] == api_model
    assert reasoning_effort_for_model(model, "high") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == api_model
    assert payload["reasoning"] == {"effort": effort}
    assert "max_output_tokens" not in payload
















@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high", "xhigh"])
def test_muse_variant_forces_named_reasoning(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("META_MODEL_API_KEY", "meta-key")

    model = f"meta/muse-spark-1.1:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="high")
    payload = client._make_meta_responses_payload(
        [
            {"role": "system", "content": "Reply exactly."},
            {"role": "user", "content": "Say OK."},
        ],
        _temperature=0,
        max_tokens=512,
    )

    assert config["provider"] == "meta_responses"
    assert config["api_model"] == "muse-spark-1.1"
    assert reasoning_effort_for_model(model, "high") == effort
    assert normalize_model_name(model) == model
    assert payload == {
        "model": "muse-spark-1.1",
        "input": [{"role": "user", "content": "Say OK."}],
        "max_output_tokens": 512,
        "stream": True,
        "instructions": "Reply exactly.",
        "reasoning": {"effort": effort},
    }


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_muse_13_variant_uses_contributor_request(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("META_MODEL_API_KEY", "meta-key")

    model = f"meta/muse-spark-1.3:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="low")
    payload = client._make_meta_responses_payload(
        [{"role": "user", "content": "Say OK."}],
        _temperature=0,
        max_tokens=max_output_tokens_for_model(model, 131072),
    )

    assert config["api_model"] == "muse-spark-1.3-contributor"
    assert reasoning_effort_for_model(model, "low") == effort
    assert max_output_tokens_for_model(model, 131072) == 32_000
    assert payload == {
        "model": "muse-spark-1.3-contributor",
        "input": [{"role": "user", "content": "Say OK."}],
        "max_output_tokens": 32_000,
        "stream": True,
        "reasoning": {"effort": effort},
        "temperature": 1,
        "top_p": 1,
    }


def test_meta_responses_completion_posts_directly_and_parses_usage(monkeypatch):
    calls = []
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("META_MODEL_API_KEY", "meta-key")

    class FakeMetaResponse:
        status_code = 200
        text = "{}"

        def iter_lines(self, decode_unicode=False):
            assert decode_unicode is True
            payload = {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "OK"}],
                    }
                ],
                "usage": {
                    "input_tokens": 211,
                    "input_tokens_details": {"cached_tokens": 128},
                    "output_tokens": 23,
                    "output_tokens_details": {"reasoning_tokens": 22},
                    "total_tokens": 234,
                },
            }
            yield "event: response.completed"
            yield f"data: {json.dumps({'type': 'response.completed', 'response': payload})}"
            yield "data: [DONE]"

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeMetaResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(
        model="meta/muse-spark-1.1:xhigh", timeout=7, max_retries=1
    )

    result = client.complete_messages(
        [{"role": "user", "content": "Say OK."}],
        max_tokens=512,
        return_usage=True,
    )

    url, kwargs = calls[0]
    assert url == "https://api.meta.ai/v1/responses"
    assert kwargs["timeout"] == 7
    assert kwargs["stream"] is True
    assert kwargs["headers"]["Authorization"] == "Bearer meta-key"
    assert kwargs["headers"]["Accept"] == "text/event-stream"
    assert kwargs["json"]["reasoning"] == {"effort": "xhigh"}
    assert result["content"] == "OK"
    assert result["usage"]["cached_input_tokens"] == 128
    assert result["usage"]["reasoning_tokens"] == 22
    assert result["usage"]["cost"] == pytest.approx(0.0002207)


def test_meta_responses_billing_verification_stops_the_benchmark(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("META_MODEL_API_KEY", "meta-key")

    class FakeBillingResponse:
        status_code = 400
        text = '{"error":{"message":"Billing verification failed."}}'

    monkeypatch.setattr(
        "src.llm_client.requests.post", lambda *_args, **_kwargs: FakeBillingResponse()
    )
    client = OpenRouterClient(
        model="meta/muse-spark-1.1:medium", timeout=7, max_retries=1
    )

    with pytest.raises(ProviderQuotaError, match="billing verification required"):
        client.complete("Say OK.")


@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high"])
def test_gpt_5_mini_variant_forces_named_reasoning(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    model = f"openai/gpt-5-mini:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="xhigh")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=128,
    )

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == "gpt-5-mini"
    assert reasoning_effort_for_model(model, "xhigh") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == "gpt-5-mini"
    assert payload["reasoning"] == {"effort": effort}


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_gpt_54_nano_variant_forces_named_reasoning(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    model = f"openai/gpt-5.4-nano:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="high")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=128,
    )

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == "gpt-5.4-nano"
    assert reasoning_effort_for_model(model, "high") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == "gpt-5.4-nano"
    assert payload["reasoning"] == {"effort": effort}


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_nova_variant_forces_named_reasoning(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    model = f"openai/gpt-5.6-terra:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="none")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=128,
    )

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == "gpt-5.6-terra"
    assert reasoning_effort_for_model(model, "none") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == "gpt-5.6-terra"
    assert payload["reasoning"] == {"effort": effort}


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_luna_variant_forces_named_reasoning(monkeypatch, effort):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    model = f"openai/gpt-5.6-luna:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="none")
    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "hi"}],
        _temperature=0,
        max_tokens=128,
    )

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == "gpt-5.6-luna"
    assert reasoning_effort_for_model(model, "none") == effort
    assert normalize_model_name(model) == model
    assert payload["model"] == "gpt-5.6-luna"
    assert payload["reasoning"] == {"effort": effort}


@pytest.mark.parametrize(
    ("model", "api_model"),
    [
        ("openai/gpt-5.5:code", "gpt-5.5"),
        ("openai/gpt-5.5:code-ptc", "gpt-5.5"),
        ("openai/gpt-5.4:code", "gpt-5.4"),
        ("openai/gpt-5.4:code-ptc", "gpt-5.4"),
    ],
)
def test_code_interpreter_variants_route_to_base_model(monkeypatch, model, api_model):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    config = _resolve_provider(model)

    assert config["provider"] == "openai_responses"
    assert config["api_model"] == api_model


def test_code_interpreter_variant_keeps_distinct_canonical_model_name():
    assert normalize_model_name("openai/gpt-5.5:code") == "openai/gpt-5.5:code"
    assert (
        normalize_model_name("openai/gpt-5.5:code-ptc")
        == "openai/gpt-5.5:code-ptc"
    )


def test_code_interpreter_variant_adds_hosted_tool(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    client = OpenRouterClient(model="openai/gpt-5.5:code")

    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "Calculate precisely."}],
        _temperature=0,
        max_tokens=128,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    assert payload["model"] == "gpt-5.5"
    assert payload["tools"] == [
        {
            "type": "function",
            "name": "submit_answer",
            "description": "",
            "parameters": {"type": "object"},
            "strict": False,
        },
        {
            "type": "code_interpreter",
            "container": {"type": "auto"},
        },
    ]
    assert payload["include"] == [
        "reasoning.encrypted_content",
        "code_interpreter_call.outputs",
    ]


def test_base_model_does_not_add_code_interpreter(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    client = OpenRouterClient(model="openai/gpt-5.5")

    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "Answer."}],
        _temperature=0,
        max_tokens=128,
    )

    assert "tools" not in payload
    assert payload["include"] == ["reasoning.encrypted_content"]


def test_code_ptc_variant_forces_tools_through_programmatic_calling(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    client = OpenRouterClient(model="openai/gpt-5.5:code-ptc")

    payload = client._make_openai_responses_payload(
        [{"role": "user", "content": "Calculate precisely."}],
        _temperature=0,
        max_tokens=128,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    assert payload["tools"] == [
        {
            "type": "function",
            "name": "submit_answer",
            "description": "",
            "parameters": {"type": "object"},
            "strict": False,
            "allowed_callers": ["programmatic"],
        },
        {
            "type": "code_interpreter",
            "container": {"type": "auto"},
            "allowed_callers": ["programmatic"],
        },
        {"type": "programmatic_tool_calling"},
    ]


def test_programmatic_function_caller_is_replayed(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    caller = SimpleNamespace(type="program", caller_id="call_program")
    program = SimpleNamespace(
        type="program",
        id="program_1",
        call_id="call_program",
        code='await tools.submit_answer({answer:"42"});',
        fingerprint="encrypted",
    )
    function_call = SimpleNamespace(
        type="function_call",
        id="fc_1",
        call_id="call_1",
        name="submit_answer",
        arguments='{"answer":"42"}',
        caller=caller,
    )
    response_output = [program, function_call]

    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(
                output_text="",
                output=response_output,
                usage=None,
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = streaming_responses(FakeResponses())

    monkeypatch.setattr("src.llm_client.OpenAI", FakeOpenAI)

    client = OpenRouterClient(model="openai/gpt-5.5:code-ptc")
    result = client.complete_messages(
        [{"role": "user", "content": "answer"}],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    tool_call = result["tool_calls"][0]
    assert tool_call["_responses_caller"] == {
        "type": "program",
        "caller_id": "call_program",
    }
    assert OpenRouterClient._messages_to_openai_responses(
        [
            {"role": "assistant", "tool_calls": [tool_call]},
            {
                "role": "tool",
                "tool_call_id": "call_1",
                "content": '{"result":"ok"}',
                "_responses_caller": tool_call["_responses_caller"],
            },
        ]
    ) == [
        program,
        function_call,
        {
            "type": "function_call_output",
            "call_id": "call_1",
            "output": '{"result":"ok"}',
            "caller": {
                "type": "program",
                "caller_id": "call_program",
            },
        },
    ]


def test_openai_responses_tool_history_preserves_response_output(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    reasoning = SimpleNamespace(
        type="reasoning",
        id="reasoning_1",
        encrypted_content="encrypted",
    )
    function_call = SimpleNamespace(
        type="function_call",
        id="fc_1",
        call_id="call_1",
        name="submit_answer",
        arguments='{"answer":"42"}',
    )
    response_output = [reasoning, function_call]

    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(
                output_text="",
                output=response_output,
                usage=None,
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = streaming_responses(FakeResponses())

    monkeypatch.setattr("src.llm_client.OpenAI", FakeOpenAI)

    client = OpenRouterClient(model="openai/gpt-5.6-sol:high")
    result = client.complete_messages(
        [{"role": "user", "content": "answer"}],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "submit_answer",
                    "parameters": {"type": "object"},
                },
            }
        ],
    )

    tool_call = result["tool_calls"][0]
    assert tool_call["_responses_output"] is response_output
    assert OpenRouterClient._messages_to_openai_responses(
        [
            {"role": "assistant", "tool_calls": [tool_call]},
            {
                "role": "tool",
                "tool_call_id": "call_1",
                "content": '{"result":"ok"}',
            },
        ]
    ) == [
        reasoning,
        function_call,
        {
            "type": "function_call_output",
            "call_id": "call_1",
            "output": '{"result":"ok"}',
        },
    ]


def test_openai_responses_validation_uses_supported_output_token_minimum(monkeypatch):
    calls = []
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeResponses:
        def create(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace()

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = streaming_responses(FakeResponses())

    monkeypatch.setattr("src.llm_client.OpenAI", FakeOpenAI)

    client = OpenRouterClient(model="openai/gpt-5.6-sol:xhigh")

    assert client.validate_model() is True
    assert calls[0]["max_output_tokens"] == 16
    assert calls[0]["reasoning"] == {"effort": "xhigh"}


def test_openai_responses_validation_treats_server_error_as_transient(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    client = OpenRouterClient(model="openai/gpt-5.6-sol:low")
    monkeypatch.setattr(
        client,
        "_generate_openai_response",
        lambda _payload: (_ for _ in ()).throw(
            Exception("Failed after 1 attempts: Error code: 500 - server_error")
        ),
    )

    assert client.validate_model() is True


@pytest.mark.parametrize("overloaded", [True, False])
def test_openai_validation_distinguishes_stream_overload_from_other_api_errors(
    monkeypatch, overloaded
):
    from httpx2 import Request
    from openai import APIError

    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    client = OpenRouterClient(model="openai/gpt-6.2-astra:low")
    message = "Our servers are currently overloaded. Please try again later." if overloaded else "Bad parameter."

    def fail(_payload):
        cause = APIError(message, Request("POST", "https://example.test"), body=None)
        raise IncompleteResponseError(f"OpenAI stream interrupted (APIError): {message}") from cause

    monkeypatch.setattr(client, "_generate_openai_response", fail)
    if overloaded:
        assert client.validate_model()
    else:
        with pytest.raises(IncompleteResponseError, match="Bad parameter"):
            client.validate_model()


def test_gpt_5_mini_minimal_validation_uses_viable_output_limit(monkeypatch):
    calls = []
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    client = OpenRouterClient(model="openai/gpt-5-mini:minimal")
    monkeypatch.setattr(
        client,
        "_generate_openai_response",
        lambda payload: calls.append(payload),
    )

    assert client.validate_model() is True
    assert calls[0]["max_output_tokens"] == 128
    assert calls[0]["reasoning"] == {"effort": "minimal"}


def test_openai_responses_rate_limit_retries_without_disabling_key(monkeypatch, capsys):
    calls = []
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    monkeypatch.setattr("src.llm_client.time.sleep", lambda *_args: None)

    class FakeRateLimitError(Exception):
        status_code = 429
        code = "rate_limit_exceeded"
        request_id = "req_rate_limit"
        body = {
            "error": {
                "code": "rate_limit_exceeded",
                "message": "Request limit reached",
            }
        }
        response = SimpleNamespace(
            headers={
                "retry-after": "2",
                "x-request-id": "req_header",
                "x-ratelimit-limit-requests": "100",
                "x-ratelimit-remaining-requests": "0",
                "x-ratelimit-reset-requests": "1s",
                "authorization": "secret",
            }
        )

    class FakeResponses:
        def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                raise FakeRateLimitError("rate limit reached")
            return SimpleNamespace(output_text="ok", output=[], usage=None)

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = streaming_responses(FakeResponses())

    monkeypatch.setattr("src.llm_client.OpenAI", FakeOpenAI)

    client = OpenRouterClient(model="openai/gpt-5.6-sol:xhigh")

    assert client.complete("hi") == "ok"
    assert len(calls) == 2
    assert client.api_key == "openai-key"
    output = capsys.readouterr().out
    assert "[RATE_LIMIT] model=openai/gpt-5.6-sol:xhigh attempt=1/10" in output
    assert '"request_id": "req_rate_limit"' in output
    assert '"retry-after": "2"' in output
    assert '"x-ratelimit-limit-requests": "100"' in output
    assert '"x-ratelimit-remaining-requests": "0"' in output
    assert "authorization" not in output


def test_fireworks_model_requires_fireworks_key(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.delenv("FIREWORKS_API_KEY", raising=False)
    monkeypatch.delenv("FIREWORKS_FIREPASS_KEY", raising=False)

    with pytest.raises(ValueError, match="requires FIREWORKS_FIREPASS_KEY"):
        _resolve_provider("moonshotai/kimi-k2.6")


def test_multi_model_client_allows_fireworks_without_openrouter_key(monkeypatch):
    monkeypatch.setenv("FIREWORKS_API_KEY", "general-fireworks-key")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    client = MultiModelClient()
    routed_client = client.get_client("moonshotai/kimi-k2.5")

    assert routed_client.provider == "fireworks"
    assert routed_client.api_key == "general-fireworks-key"


def test_haiku_4_5_payload_omits_thinking_and_effort_and_caps_output(monkeypatch):
    calls = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")

    class FakeAnthropicResponse:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 2, "output_tokens": 1},
            }

    def fake_post(url, json, headers, timeout):
        calls.append(json)
        return FakeAnthropicResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(model="anthropic/haiku-4.5", timeout=7)
    client.complete_messages(
        messages=[{"role": "user", "content": "hi"}],
        temperature=0,
        max_tokens=64_000,
        return_usage=True,
    )

    payload = calls[0]
    assert payload["model"] == "claude-haiku-4-5"
    assert "thinking" not in payload
    assert "output_config" not in payload
    assert max_output_tokens_for_model("anthropic/haiku-4.5", 131_072) == 64_000






def _dns_failure():
    reason = NameResolutionError("api.anthropic.com", None, OSError(8, "not known"))
    return requests.exceptions.ConnectionError(
        MaxRetryError(pool=None, url="/v1/messages", reason=reason)
    )


def test_anthropic_waits_for_network_when_connection_is_not_established(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    outcomes = [_dns_failure(), _dns_failure(), "ok"]
    sleeps = []

    class FakeAnthropicResponse:
        status_code = 200
        headers = {}

        def json(self):
            return {
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

    def fake_post(url, json, headers, timeout):
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return FakeAnthropicResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    client = OpenRouterClient(model="anthropic/opus-5:high", max_retries=1)

    result = client.complete_messages(
        [{"role": "user", "content": "hi"}], temperature=0, max_tokens=16
    )

    assert result == "ok"
    assert sleeps == [5, 10]


def test_anthropic_network_wait_stops_at_budget(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    posts = []

    def fake_post(url, json, headers, timeout):
        posts.append(url)
        raise _dns_failure()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    monkeypatch.setattr("src.llm_client.time.sleep", lambda seconds: None)
    monkeypatch.setattr("src.llm_client.NETWORK_RETRY_BUDGET_SECONDS", 15)
    client = OpenRouterClient(model="anthropic/opus-5:high", max_retries=1)

    with pytest.raises(Exception, match="Failed after 1 attempts"):
        client.complete_messages(
            [{"role": "user", "content": "hi"}], temperature=0, max_tokens=16
        )

    assert len(posts) == 3


def test_anthropic_does_not_wait_when_connection_drops_after_send(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    posts = []

    def fake_post(url, json, headers, timeout):
        posts.append(url)
        raise requests.exceptions.ConnectionError(
            ProtocolError("Connection aborted.", ConnectionResetError(54, "reset"))
        )

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    monkeypatch.setattr("src.llm_client.time.sleep", lambda seconds: None)
    client = OpenRouterClient(model="anthropic/opus-5:high", max_retries=1)

    with pytest.raises(Exception, match="Failed after 1 attempts"):
        client.complete_messages(
            [{"role": "user", "content": "hi"}], temperature=0, max_tokens=16
        )

    assert len(posts) == 1


@pytest.mark.parametrize("model_base", ["xai/grok-4.7", "xai/grok-4.6"])
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_xai_grok_variant_routes_to_xai_responses_and_forces_reasoning(
    monkeypatch, model_base, effort
):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")

    model = f"{model_base}:{effort}"
    config = _resolve_provider(model)
    client = OpenRouterClient(model=model, reasoning_effort="low")

    assert config["provider"] == "xai_responses"
    assert config["base_url"] == XAI_BASE_URL
    assert config["api_key"] == "xai-test-key"
    assert config["api_model"] == model_base.removeprefix("xai/")
    assert model in XAI_RESPONSES_MODELS
    assert reasoning_effort_for_model(model, "low") == effort
    assert normalize_model_name(model) == model
    assert client.reasoning_effort == effort


def test_xai_responses_completion_posts_to_api_x_ai_and_parses_usage(monkeypatch):
    calls = []
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("XAI_API_KEY", "xai-secret-key")

    class FakeXaiResponse:
        status_code = 200
        text = "{}"

        def json(self):
            return {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "OK"}],
                    }
                ],
                "usage": {
                    "input_tokens": 200,
                    "input_tokens_details": {"cached_tokens": 100},
                    "output_tokens": 50,
                    "output_tokens_details": {"reasoning_tokens": 30},
                    "total_tokens": 250,
                },
            }

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeXaiResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(model="xai/grok-4.7:high", timeout=15, max_retries=1)

    result = client.complete_messages(
        [
            {"role": "system", "content": "Reply exactly."},
            {"role": "user", "content": "Say OK."},
        ],
        return_usage=True,
    )

    url, kwargs = calls[0]
    assert url == "https://api.x.ai/v1/responses"
    assert kwargs["timeout"] == 15
    assert kwargs["headers"]["Authorization"] == "Bearer xai-secret-key"
    assert kwargs["json"]["model"] == "grok-4.7"
    assert kwargs["json"]["instructions"] == "Reply exactly."
    assert kwargs["json"]["input"] == [{"role": "user", "content": "Say OK."}]
    assert kwargs["json"]["reasoning"] == {"effort": "high"}
    assert kwargs["json"]["stream"] is False
    assert result["content"] == "OK"
    assert result["usage"]["input_tokens"] == 200
    assert result["usage"]["cached_input_tokens"] == 100
    assert result["usage"]["output_tokens"] == 50
    assert result["usage"]["reasoning_tokens"] == 30
    assert result["usage"]["total_tokens"] == 250
    assert result["usage"]["token_details_available"] is True
    # (100 * $2 + 100 * $0.5 + 50 * $6) / 1M = 0.00055
    assert result["usage"]["cost"] == pytest.approx(0.00055)


def test_xai_responses_validate_model_checks_models_endpoint(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("XAI_API_KEY", "xai-secret-key")
    seen = []

    class FakeModelsResponse:
        status_code = 200

        def json(self):
            return {"data": [{"id": "grok-4.7"}, {"id": "grok-4.6"}]}

    def fake_get(url, **kwargs):
        seen.append((url, kwargs))
        return FakeModelsResponse()

    monkeypatch.setattr("src.llm_client.requests.get", fake_get)
    client = OpenRouterClient(model="xai/grok-4.7:high")
    assert client.validate_model() is True
    assert seen[0][0] == "https://api.x.ai/v1/models"
    assert seen[0][1]["headers"]["Authorization"] == "Bearer xai-secret-key"

    missing = OpenRouterClient(model="xai/nonexistent-model")
    with pytest.raises(ModelNotFoundError, match="not found on xAI"):
        missing.validate_model()


def test_xai_responses_quota_error_is_not_retryable(monkeypatch):
    calls = []
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("XAI_API_KEY", "xai-secret-key")

    class FakeQuotaResponse:
        status_code = 402
        text = '{"error":"Insufficient xAI credits"}'

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeQuotaResponse()

    monkeypatch.setattr("src.llm_client.requests.post", fake_post)
    client = OpenRouterClient(model="xai/grok-4.7:low", timeout=7, max_retries=3)

    with pytest.raises(ProviderQuotaError, match="quota exhausted"):
        client.complete("Say OK.")
    assert len(calls) == 1


def test_xai_responses_rejects_none_reasoning(monkeypatch):
    monkeypatch.setattr("src.llm_client._load_local_env", lambda: None)
    monkeypatch.setenv("XAI_API_KEY", "xai-secret-key")
    with pytest.raises(ValueError, match="do not support reasoning effort 'none'"):
        OpenRouterClient(model="xai/grok-4.7:low", reasoning_effort="none")
    with pytest.raises(ValueError, match="do not support reasoning effort 'none'"):
        OpenRouterClient(model="xai/grok-4.7:none")
