"""Codex OAuth transport for ChatGPT-backed Codex Responses."""

from __future__ import annotations

import base64
import fcntl
import json
import os
import platform
import time
import uuid
from pathlib import Path
from typing import Any

import requests


CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"
TOKEN_URL = "https://auth.openai.com/oauth/token"
CODEX_RESPONSES_URL = "https://chatgpt.com/backend-api/codex/responses"
CODEX_ORIGINATOR = "codex_cli_rs"


def _decode_jwt_payload(token: str | None) -> dict[str, Any]:
    if not token:
        return {}
    parts = token.split(".")
    if len(parts) < 2:
        return {}
    try:
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(payload.encode()).decode())
    except Exception:
        return {}


def _jwt_exp_ms(token: str | None) -> int:
    claims = _decode_jwt_payload(token)
    try:
        return int(claims.get("exp") or 0) * 1000
    except (TypeError, ValueError):
        return 0


def _account_id_from_tokens(tokens: dict[str, Any]) -> str | None:
    for token_name in ("id_token", "access_token"):
        claims = _decode_jwt_payload(tokens.get(token_name))
        account_id = (
            claims.get("chatgpt_account_id")
            or (claims.get("https://api.openai.com/auth") or {}).get(
                "chatgpt_account_id"
            )
            or ((claims.get("organizations") or [{}])[0]).get("id")
        )
        if account_id:
            return str(account_id)
    return None


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp_path.write_text(json.dumps(value, indent=2), encoding="utf-8")
    tmp_path.chmod(0o600)
    os.replace(tmp_path, path)


def _default_isolated_auth_path() -> Path:
    return Path("~/.cache/brumark/codex-auth.json").expanduser()


def _codex_auth_path() -> Path:
    for env_name in ("BRUMARK_CODEX_AUTH_PATH", "CODEX_AUTH_FILE"):
        value = os.environ.get(env_name, "").strip()
        if value:
            return Path(value).expanduser()

    return _default_isolated_auth_path()


def _auth_lock_path(path: Path) -> Path:
    if path.parent.exists():
        return path.with_name(f"{path.name}.brumark.lock")
    return _default_isolated_auth_path().with_name("codex-auth.json.lock")


def _is_codex_auth(auth: dict[str, Any] | None) -> bool:
    if not isinstance(auth, dict):
        return False
    tokens = auth.get("tokens")
    return (
        isinstance(tokens, dict)
        and bool(tokens.get("id_token"))
        and bool(tokens.get("access_token"))
        and bool(tokens.get("refresh_token"))
    )


def _read_codex_auth(path: Path) -> dict[str, Any]:
    auth = _read_json(path)
    if _is_codex_auth(auth):
        return auth
    if auth is None:
        raise ValueError(
            "Codex auth not found. Run `uv run scripts/codex_auth_device_login.py`."
        )
    raise ValueError(f"Codex auth file missing tokens: {path}")


def _valid_stored_access(auth: dict[str, Any]) -> tuple[str, str | None] | None:
    tokens = auth["tokens"]
    access_token = str(tokens.get("access_token") or "")
    expires_ms = _jwt_exp_ms(access_token)
    if access_token and expires_ms > int(time.time() * 1000) + 120_000:
        return access_token, str(
            tokens.get("account_id") or ""
        ) or _account_id_from_tokens(tokens)
    return None


def _refresh_access_token(
    auth: dict[str, Any],
) -> tuple[dict[str, Any], str, str | None]:
    tokens = dict(auth["tokens"])
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": tokens["refresh_token"],
            "client_id": CLIENT_ID,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=60,
    )
    if response.status_code >= 400:
        raise ValueError(
            f"Codex OAuth refresh failed: HTTP {response.status_code}; "
            f"{response.text[:500]}"
        )

    payload = response.json()
    access_token = payload.get("access_token")
    refresh_token = payload.get("refresh_token") or tokens["refresh_token"]
    if not access_token:
        raise ValueError("Codex OAuth refresh returned no access_token")

    tokens["access_token"] = access_token
    tokens["refresh_token"] = refresh_token
    if payload.get("id_token"):
        tokens["id_token"] = payload["id_token"]

    account_id = str(tokens.get("account_id") or "") or _account_id_from_tokens(tokens)
    if account_id:
        tokens["account_id"] = account_id

    refreshed_auth = {
        **auth,
        "OPENAI_API_KEY": auth.get("OPENAI_API_KEY"),
        "auth_mode": auth.get("auth_mode") or "chatgpt",
        "tokens": tokens,
        "last_refresh": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    return refreshed_auth, access_token, account_id


def get_codex_access_token() -> tuple[str, str | None]:
    path = _codex_auth_path()
    lock_path = _auth_lock_path(path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        auth = _read_codex_auth(path)
        stored = _valid_stored_access(auth)
        if stored:
            return stored

        refreshed_auth, access_token, account_id = _refresh_access_token(auth)
        _write_json(path, refreshed_auth)
        return access_token, account_id


def _installation_id_path() -> Path:
    configured = os.environ.get("BRUMARK_CODEX_INSTALLATION_ID_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path("~/.cache/brumark/codex-installation-id").expanduser()


def _read_text(path: Path) -> str | None:
    try:
        value = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def _installation_id() -> str:
    configured = os.environ.get("BRUMARK_CODEX_INSTALLATION_ID", "").strip()
    if configured:
        return configured

    path = _installation_id_path()
    existing = _read_text(path)
    if existing:
        return existing

    value = str(uuid.uuid4())
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        path.chmod(0o600)
    except OSError:
        pass
    return value


def _user_agent() -> str:
    os_name = platform.system() or "unknown"
    os_version = platform.release() or "unknown"
    arch = platform.machine() or "unknown"
    return f"{CODEX_ORIGINATOR}/0.0.0 ({os_name} {os_version}; {arch}) brumark"


def codex_headers(access_token: str, account_id: str | None) -> dict[str, str]:
    thread_id = str(uuid.uuid4())
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "originator": CODEX_ORIGINATOR,
        "User-Agent": _user_agent(),
        "session-id": str(uuid.uuid4()),
        "thread-id": thread_id,
        "x-client-request-id": thread_id,
        "x-codex-installation-id": _installation_id(),
        "x-codex-window-id": str(uuid.uuid4()),
    }
    if account_id:
        headers["ChatGPT-Account-ID"] = account_id
    return headers


def _extract_response_text(response_obj: dict[str, Any] | None) -> str:
    if not response_obj:
        return ""
    parts: list[str] = []
    for item in response_obj.get("output") or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content") or []:
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                parts.append(content["text"])
    return "\n".join(parts)


def _extract_function_calls(
    response_obj: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    if not response_obj:
        return []
    return [
        item
        for item in response_obj.get("output") or []
        if item.get("type") == "function_call"
    ]


def stream_codex_response(
    payload: dict[str, Any],
    headers: dict[str, str],
    *,
    timeout: int,
) -> dict[str, Any]:
    response = requests.post(
        CODEX_RESPONSES_URL,
        json=payload,
        headers=headers,
        timeout=timeout,
        stream=True,
    )
    if response.status_code >= 400:
        raise requests.exceptions.HTTPError(
            f"Codex Responses HTTP {response.status_code}: {response.text[:2000]}",
            response=response,
        )

    text_parts: list[str] = []
    output_items: list[dict[str, Any]] = []
    final_response: dict[str, Any] | None = None
    response_id: str | None = None

    for raw_line in response.iter_lines(decode_unicode=True):
        if not raw_line:
            continue
        line = (
            raw_line.decode(errors="replace").strip()
            if isinstance(raw_line, bytes)
            else raw_line.strip()
        )
        if not line.startswith("data: "):
            continue
        data = line[6:]
        if data == "[DONE]":
            break
        try:
            event = json.loads(data)
        except json.JSONDecodeError:
            continue

        if event.get("type") == "response.output_text.delta" and event.get("delta"):
            text_parts.append(event["delta"])

        response_obj = event.get("response")
        if isinstance(response_obj, dict):
            final_response = response_obj
            response_id = response_obj.get("id") or response_id
            if response_obj.get("output"):
                output_items = response_obj["output"]

        item = event.get("item")
        if isinstance(item, dict) and event.get("type") == "response.output_item.done":
            output_items.append(item)

    if output_items:
        final_response = {**(final_response or {}), "output": output_items}

    final_text = "".join(text_parts).strip() or _extract_response_text(final_response)
    return {
        "id": response_id,
        "text": final_text,
        "response": final_response or {},
        "function_calls": _extract_function_calls(final_response),
    }
