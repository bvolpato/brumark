import json
from contextlib import contextmanager

import httpx2
import pytest
from openai import APITimeoutError, OpenAI

from src.llm_client import IncompleteResponseError, OpenRouterClient
from src.runner import BenchmarkRunner


def response(status="completed", **extra):
    return {
        "id": "resp_test",
        "object": "response",
        "created_at": 1,
        "model": "gpt-6.2-astra",
        "status": status,
        "output": [
            {
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": "OK", "annotations": []}],
            }
        ],
        "usage": {
            "input_tokens": 10,
            "output_tokens": 20,
            "total_tokens": 30,
            "input_tokens_details": {"cached_tokens": 2},
            "output_tokens_details": {"reasoning_tokens": 19},
        },
        **extra,
    }


def sse(event):
    return f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode()


class EventStream(httpx2.SyncByteStream):
    def __init__(self, events):
        self.events = events
        self.closed = False

    def __iter__(self):
        for event in self.events:
            if isinstance(event, Exception):
                raise event
            yield sse(event)

    def close(self):
        self.closed = True


@pytest.fixture
def stream_client(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    clients = []

    def make(events):
        requests = []
        stream = EventStream(events)

        def handle(request):
            requests.append(request)
            return httpx2.Response(
                200,
                headers={
                    "content-type": "text/event-stream",
                    "x-request-id": "req_test",
                },
                stream=stream,
            )

        client = OpenRouterClient(model="openai/gpt-6.2-astra:high", max_retries=1)
        client._openai_client = OpenAI(
            api_key="test-key",
            max_retries=0,
            http_client=httpx2.Client(transport=httpx2.MockTransport(handle)),
        )
        clients.append(client._openai_client)
        return client, stream, requests

    yield make
    for client in clients:
        client.close()


def test_openai_client_uses_httpx2_timeout():
    client = OpenRouterClient(
        api_key="test-key", model="openai/gpt-6.2-astra:high", timeout=None
    )
    sdk = client._get_openai_client()
    try:
        assert isinstance(sdk.timeout, httpx2.Timeout)
    finally:
        sdk.close()


def test_stream_keeps_final_text_and_usage_and_closes_connection(stream_client):
    client, stream, requests = stream_client(
        [
            {
                "type": "response.created",
                "response": response("in_progress", output=[], usage=None),
            },
            {
                "type": "response.output_text.delta",
                "output_index": 0,
                "content_index": 0,
                "delta": "O",
            },
            {"type": "response.completed", "response": response()},
        ]
    )
    result = client.complete("Say OK", return_usage=True)
    assert json.loads(requests[0].content)["stream"] is True
    assert result["content"] == "OK"
    assert result["usage"]["total_tokens"] == 30
    assert result["usage"]["reasoning_tokens"] == 19
    assert stream.closed


@pytest.mark.parametrize("end", [None, httpx2.ReadError("connection reset")])
def test_interrupted_stream_preserves_partial_answer_without_hidden_retry(
    stream_client, end
):
    events = [
        {
            "type": "response.created",
            "response": response("in_progress", output=[], usage=None),
        },
        {
            "type": "response.output_text.delta",
            "output_index": 0,
            "content_index": 0,
            "delta": '{"answers":["42"',
        },
    ]
    if end is not None:
        events.append(end)
    client, stream, requests = stream_client(events)
    with pytest.raises(IncompleteResponseError) as caught:
        client.complete("Count")
    assert caught.value.content == '{"answers":["42"'
    assert "req_test" in caught.value.reason
    assert BenchmarkRunner._is_retryable_termination(
        f"Incomplete response: {caught.value.reason}"
    )
    assert len(requests) == 1
    assert stream.closed


@pytest.mark.parametrize(
    "status,extra,reason",
    [
        (
            "incomplete",
            {"incomplete_details": {"reason": "max_output_tokens"}},
            "max_output_tokens",
        ),
        (
            "failed",
            {"error": {"code": "server_error", "message": "provider failed"}},
            "provider failed",
        ),
    ],
)
def test_terminal_failure_is_not_silently_treated_as_success(
    stream_client, status, extra, reason
):
    client, stream, _ = stream_client(
        [
            {"type": f"response.{status}", "response": response(status, **extra)},
        ]
    )
    with pytest.raises(IncompleteResponseError, match=reason) as caught:
        client.complete("Count")
    assert caught.value.content == "OK"
    assert caught.value.usage["total_tokens"] == 30
    assert stream.closed


@pytest.mark.parametrize("timeout", [None, 0, 120])
def test_openai_runner_can_wait_without_request_or_problem_deadline(
    monkeypatch, timeout
):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    runner = BenchmarkRunner(model="openai/gpt-6.2-astra:max", problem_timeout=timeout)
    try:
        sdk = runner.client._get_openai_client()
        try:
            if timeout in (None, 0):
                assert runner.problem_timeout == 0
                assert sdk.timeout.read is None
                assert sdk.timeout.connect == 30
                assert runner.client.openai_background is True
            else:
                assert runner.problem_timeout == 120
                assert sdk.timeout == 115
        finally:
            sdk.close()
    finally:
        runner.close()


def test_pre_stream_timeout_identifies_client_and_preserves_cause(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = OpenRouterClient(model="openai/gpt-6.2-astra:high", max_retries=1)

    def timeout_before_headers(request):
        raise httpx2.ReadTimeout("waiting for headers", request=request)

    sdk = OpenAI(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.Client(
            transport=httpx2.MockTransport(timeout_before_headers)
        ),
    )
    client._openai_client = sdk
    try:
        with pytest.raises(
            Exception, match="OpenAI client timeout .ReadTimeout."
        ) as caught:
            client.complete("Count")
        assert isinstance(caught.value.__cause__, APITimeoutError)
        assert isinstance(caught.value.__cause__.__cause__, httpx2.ReadTimeout)
    finally:
        sdk.close()


def test_disconnected_stream_keeps_completed_message_without_duplicating_deltas(
    stream_client,
):
    client, stream, requests = stream_client(
        [
            {
                "type": "response.output_text.delta",
                "output_index": 0,
                "content_index": 0,
                "delta": "O",
            },
            {
                "type": "response.output_item.done",
                "output_index": 0,
                "item": response()["output"][0],
            },
            {
                "type": "response.output_item.done",
                "output_index": 1,
                "item": {
                    "id": "reasoning",
                    "type": "reasoning",
                    "summary": [],
                },
            },
        ]
    )
    with pytest.raises(IncompleteResponseError) as caught:
        client.complete("Count")
    assert caught.value.content == "OK"
    assert stream.closed
    assert len(requests) == 1


def test_background_retrieves_same_generation_after_transient_poll_failure(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("src.llm_client.time.sleep", lambda _: None)
    calls = []
    polls = [
        httpx2.ReadTimeout("poll timed out"),
        response("in_progress", output=[], usage=None),
        response(),
    ]

    def handle(request):
        calls.append(request)
        if request.method == "POST":
            body = json.loads(request.content)
            assert body["background"] is True
            assert body["stream"] is False
            assert body["store"] is False
            assert "reasoning.encrypted_content" not in body.get("include", [])
            return httpx2.Response(200, json=response("queued", output=[], usage=None))
        assert request.url.path == "/v1/responses/resp_test"
        assert "reasoning.encrypted_content" not in str(request.url)
        assert request.extensions["timeout"]["read"] == 30
        value = polls.pop(0)
        if isinstance(value, Exception):
            raise value
        return httpx2.Response(200, json=value)

    client = OpenRouterClient(
        model="openai/gpt-6.2-astra:max", timeout=None, max_retries=1
    )
    with OpenAI(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handle)),
    ) as sdk:
        client._openai_client = sdk
        result = client.complete("Count", return_usage=True)
    assert result["content"] == "OK"
    assert result["usage"]["reasoning_tokens"] == 19
    assert [request.method for request in calls] == ["POST", "GET", "GET", "GET"]


def test_background_permanent_poll_error_keeps_id_without_resubmitting(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("src.llm_client.time.sleep", lambda _: None)
    calls = []

    def handle(request):
        calls.append(request.method)
        if request.method == "POST":
            return httpx2.Response(200, json=response("queued", usage=None))
        return httpx2.Response(404, json={"error": {"message": "Response not found"}})

    client = OpenRouterClient(
        model="openai/gpt-6.2-astra:max", timeout=None, max_retries=3
    )
    with OpenAI(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handle)),
    ) as sdk:
        client._openai_client = sdk
        with pytest.raises(
            IncompleteResponseError, match="response_id=resp_test"
        ) as caught:
            client.complete("Count")
    assert caught.value.content == "OK"
    assert calls == ["POST", "GET"]


OVERLOADED = {
    "code": "server_is_overloaded",
    "message": "Our servers are currently overloaded. Please try again later.",
}


@contextmanager
def overload_client(handle, **options):
    client = OpenRouterClient(
        api_key="test-key", model="openai/gpt-6.2-astra:high", max_retries=1, **options
    )
    with OpenAI(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handle)),
    ) as sdk:
        client._openai_client = sdk
        yield client


@pytest.mark.parametrize("recovers", [True, False])
def test_background_overload_retries_only_after_terminal_failure(monkeypatch, recovers):
    calls, sleeps = [], []
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    monkeypatch.setattr("src.llm_client.random.uniform", lambda *_: 0)
    monkeypatch.setattr("src.llm_client.OPENAI_OVERLOAD_RETRIES", 2)
    # Live overloads can include reasoning items with an ID but no content.
    shell = {"type": "reasoning", "id": "rs_empty", "summary": []}
    rejected = response("failed", error=OVERLOADED, output=[shell], usage=None)
    replies = iter(
        [
            (200, response("queued", output=[], usage=None)),
            (503, {"error": OVERLOADED}),  # Poll the original ID again.
            (200, rejected),
            (
                200,
                {
                    **rejected,
                    "error": {
                        "code": "service_unavailable",
                        "message": "The server is overloaded or not ready yet. Please try again later.",
                    },
                },
            ),
            (200, response() if recovers else rejected),
        ]
    )

    def handle(request):
        calls.append((request.method, request.url.path))
        status, body = next(replies)
        return httpx2.Response(status, json=body)

    with overload_client(handle, timeout=None, initial_backoff=5) as client:
        if recovers:
            assert client.complete("Count") == "OK"
        else:
            with pytest.raises(IncompleteResponseError, match="server_is_overloaded"):
                client.complete("Count")
    post = ("POST", "/v1/responses")
    poll = ("GET", "/v1/responses/resp_test")
    assert calls == [post, poll, poll, post, post]
    assert sleeps == [2, 2, 5, 10]


def test_foreground_overload_honors_retry_after_and_handles_stream_errors(monkeypatch):
    sleeps = []
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)
    monkeypatch.setattr("src.llm_client.random.uniform", lambda *_: 0)
    replies = iter(
        [
            httpx2.Response(
                503, headers={"Retry-After": "35"}, json={"error": OVERLOADED}
            ),
            httpx2.Response(200, content=sse({"type": "error", **OVERLOADED})),
            httpx2.Response(200, content=sse({"type": "error", "error": OVERLOADED})),
            httpx2.Response(
                200,
                content=sse(
                    {
                        "type": "response.output_item.done",
                        "output_index": 0,
                        "item": {"type": "reasoning", "id": "rs_empty", "summary": []},
                    }
                )
                + sse(
                    {
                        "type": "response.failed",
                        "response": response(
                            "failed", error=OVERLOADED, output=[], usage=None
                        ),
                    }
                ),
            ),
            httpx2.Response(
                200, content=sse({"type": "response.completed", "response": response()})
            ),
        ]
    )
    with overload_client(
        lambda _: next(replies), initial_backoff=5, openai_background=False
    ) as client:
        assert client.complete("Count") == "OK"
    assert sleeps == [35, 10, 20, 40]


@pytest.mark.parametrize("partial", ["text", "tool", "usage"])
def test_terminal_stream_overload_never_replays_generated_output(
    stream_client, partial
):
    call = {
        "type": "function_call",
        "id": "fc1",
        "call_id": "c1",
        "name": "count",
        "arguments": "{}",
        "status": "completed",
    }
    events = {
        "text": [
            {
                "type": "response.output_text.delta",
                "output_index": 0,
                "content_index": 0,
                "delta": "partial answer",
            }
        ],
        "tool": [
            {"type": "response.output_item.done", "output_index": 0, "item": call}
        ],
        "usage": [],
    }[partial]
    usage = response()["usage"] if partial == "usage" else None
    events.append(
        {
            "type": "response.failed",
            "response": response("failed", error=OVERLOADED, usage=usage, output=[]),
        }
    )
    client, _, requests = stream_client(events)
    with pytest.raises(IncompleteResponseError, match="server_is_overloaded") as caught:
        client.complete("Count")
    assert len(requests) == 1
    if partial == "text":
        assert caught.value.content == "partial answer"
    elif partial == "tool":
        assert caught.value.tool_calls[0]["id"] == "c1"
    else:
        assert caught.value.usage["total_tokens"] == 30


@pytest.mark.parametrize(
    "failure,timeout,hint,expected_error",
    [
        (OVERLOADED, 10, "20", IncompleteResponseError),
        (OVERLOADED, None, "121", IncompleteResponseError),
        (
            {"code": "server_error", "message": "Unrelated failure"},
            None,
            "1",
            Exception,
        ),
    ],
)
def test_submit_does_not_retry_unrelated_503_or_violate_retry_after(
    monkeypatch, failure, timeout, hint, expected_error
):
    calls, sleeps = [], []
    monkeypatch.setattr("src.llm_client.time.sleep", sleeps.append)

    def handle(request):
        calls.append(request.method)
        return httpx2.Response(
            503, headers={"Retry-After": hint}, json={"error": failure}
        )

    with (
        overload_client(handle, timeout=timeout) as client,
        pytest.raises(expected_error, match=failure["code"]) as caught,
    ):
        client.complete("Count")
    if expected_error is Exception:
        assert not isinstance(caught.value, IncompleteResponseError)
    assert calls == ["POST"]
    assert not sleeps


def test_background_keeps_partial_response_from_before_terminal_overload(monkeypatch):
    monkeypatch.setattr("src.llm_client.time.sleep", lambda _: None)
    replies = iter(
        [
            response("in_progress"),
            response("failed", error=OVERLOADED, usage=None, output=[]),
        ]
    )
    with (
        overload_client(
            lambda _: httpx2.Response(200, json=next(replies)), timeout=None
        ) as client,
        pytest.raises(IncompleteResponseError, match="server_is_overloaded") as caught,
    ):
        client.complete("Count")
    assert caught.value.content == "OK"
    assert caught.value.usage["total_tokens"] == 30


def test_uncapped_openai_can_explicitly_use_foreground_streaming(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = OpenRouterClient(
        model="openai/gpt-6.2-astra:max", timeout=None, openai_background=False
    )
    assert client.openai_background is False


def test_runner_rejects_background_job_with_finite_outer_deadline():
    with pytest.raises(ValueError, match="requires --timeout 0"):
        BenchmarkRunner(
            model="openai/gpt-6.2-astra:max", problem_timeout=120, openai_background=True
        )


def test_tool_conversations_keep_streaming_and_encrypted_reasoning(stream_client):
    client, stream, requests = stream_client(
        [
            {"type": "response.completed", "response": response()},
        ]
    )
    client.openai_background = True
    result = client.complete(
        "Count",
        return_usage=True,
        tools=[
            {
                "type": "function",
                "function": {"name": "count", "parameters": {"type": "object"}},
            }
        ],
    )
    body = json.loads(requests[0].content)
    assert body["stream"] is True
    assert "background" not in body
    assert "reasoning.encrypted_content" in body["include"]
    assert result["content"] == "OK"
    assert stream.closed
