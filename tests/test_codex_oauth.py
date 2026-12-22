import base64
import json
import time

from src import codex_oauth


def test_get_codex_access_token_reads_direct_codex_auth(tmp_path, monkeypatch):
    codex_home = tmp_path / "codex"
    auth_path = tmp_path / "codex-auth.json"
    codex_home.mkdir()
    future_exp = int(time.time()) + 3600
    claims = {
        "exp": future_exp,
        "https://api.openai.com/auth": {"chatgpt_account_id": "acct_1"},
    }
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    access_token = f"header.{payload}.signature"
    auth_path.write_text(
        json.dumps(
            {
                "OPENAI_API_KEY": None,
                "auth_mode": "chatgpt",
                "tokens": {
                    "id_token": "id.header.signature",
                    "access_token": access_token,
                    "refresh_token": "refresh-token",
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    monkeypatch.setenv("BRUMARK_CODEX_AUTH_PATH", str(auth_path))

    token, account_id = codex_oauth.get_codex_access_token()

    assert token == access_token
    assert account_id == "acct_1"


def test_stream_codex_response_extracts_text_and_usage(monkeypatch):
    class FakeResponse:
        status_code = 200

        def iter_lines(self, decode_unicode=True):
            assert decode_unicode is True
            yield b'data: {"type":"response.output_text.delta","delta":"ok"}'
            yield 'data: {"response":{"id":"resp_1","usage":{"input_tokens":1},"output":[]}}'
            yield "data: [DONE]"

    calls = []

    def fake_post(url, json, headers, timeout, stream):
        calls.append(
            {
                "url": url,
                "json": json,
                "headers": headers,
                "timeout": timeout,
                "stream": stream,
            }
        )
        return FakeResponse()

    monkeypatch.setattr("src.codex_oauth.requests.post", fake_post)

    result = codex_oauth.stream_codex_response(
        {"model": "gpt-5.4-mini"},
        {"Authorization": "Bearer token"},
        timeout=7,
    )

    assert calls[0]["stream"] is True
    assert result["id"] == "resp_1"
    assert result["text"] == "ok"
    assert result["response"]["usage"] == {"input_tokens": 1}


def test_default_auth_path_never_uses_codex_cli_auth(tmp_path, monkeypatch):
    home = tmp_path / "home"
    codex_home = home / ".codex"
    brumark_home = home / ".cache" / "brumark"
    codex_home.mkdir(parents=True)
    brumark_home.mkdir(parents=True)
    (codex_home / "auth.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("BRUMARK_CODEX_AUTH_PATH", raising=False)
    monkeypatch.delenv("CODEX_AUTH_FILE", raising=False)
    monkeypatch.delenv("CODEX_HOME", raising=False)

    isolated = brumark_home / "codex-auth.json"
    assert codex_oauth._codex_auth_path() == isolated

    isolated.write_text("{}", encoding="utf-8")

    assert codex_oauth._codex_auth_path() == isolated


def test_codex_headers_use_codex_identity(monkeypatch):
    monkeypatch.setattr("src.codex_oauth._installation_id", lambda: "install_1")
    headers = codex_oauth.codex_headers("access-token", "acct_1")

    assert headers["Authorization"] == "Bearer access-token"
    assert headers["originator"] == "codex_cli_rs"
    assert headers["ChatGPT-Account-ID"] == "acct_1"
    assert headers["x-codex-installation-id"] == "install_1"
    assert "thread-id" in headers
