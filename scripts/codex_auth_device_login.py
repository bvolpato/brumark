#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "requests",
# ]
# ///

from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import time
from typing import Any

import requests


CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"
ISSUER = "https://auth.openai.com"
DEVICE_URL = f"{ISSUER}/codex/device"
DEVICE_CODE_URL = f"{ISSUER}/api/accounts/deviceauth/usercode"
DEVICE_TOKEN_URL = f"{ISSUER}/api/accounts/deviceauth/token"
TOKEN_URL = f"{ISSUER}/oauth/token"
DEVICE_REDIRECT_URI = f"{ISSUER}/deviceauth/callback"
USER_AGENT = "codex_cli_rs/brumark"


def _default_output_path() -> Path:
    raw = (
        os.environ.get("BRUMARK_CODEX_AUTH_PATH")
        or os.environ.get("CODEX_AUTH_FILE")
        or "~/.cache/brumark/codex-auth.json"
    )
    return Path(raw).expanduser()


def _request_json(
    method: str,
    url: str,
    *,
    json_body: dict[str, Any] | None = None,
    form_body: dict[str, str] | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    headers = {"User-Agent": USER_AGENT}
    if json_body is not None:
        headers["Content-Type"] = "application/json"
    if form_body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"

    response = requests.request(
        method,
        url,
        headers=headers,
        json=json_body,
        data=form_body,
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise RuntimeError(
            f"{url} failed: HTTP {response.status_code}; {response.text[:500]}"
        )
    return response.json()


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


def _extract_account_id(tokens: dict[str, Any]) -> str | None:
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


def _request_device_code() -> dict[str, Any]:
    return _request_json(
        "POST",
        DEVICE_CODE_URL,
        json_body={"client_id": CLIENT_ID},
    )


def _poll_device_authorization(device: dict[str, Any], timeout: int) -> dict[str, Any]:
    device_auth_id = str(device.get("device_auth_id") or "")
    user_code = str(device.get("user_code") or "")
    if not device_auth_id or not user_code:
        raise RuntimeError(f"Unexpected device response: {device!r}")

    try:
        interval = max(int(device.get("interval") or 5), 1)
    except ValueError:
        interval = 5
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        response = requests.post(
            DEVICE_TOKEN_URL,
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
            json={"device_auth_id": device_auth_id, "user_code": user_code},
            timeout=60,
        )
        if response.ok:
            payload = response.json()
            if payload.get("authorization_code") and payload.get("code_verifier"):
                return payload
            raise RuntimeError(f"Unexpected authorization response: {payload!r}")
        if response.status_code not in {403, 404}:
            raise RuntimeError(
                f"{DEVICE_TOKEN_URL} failed: HTTP {response.status_code}; "
                f"{response.text[:500]}"
            )
        time.sleep(interval + 3)

    raise TimeoutError(
        f"Timed out waiting for OpenAI device authorization after {timeout}s"
    )


def _exchange_tokens(authorization: dict[str, Any]) -> dict[str, Any]:
    return _request_json(
        "POST",
        TOKEN_URL,
        form_body={
            "grant_type": "authorization_code",
            "code": str(authorization["authorization_code"]),
            "redirect_uri": DEVICE_REDIRECT_URI,
            "client_id": CLIENT_ID,
            "code_verifier": str(authorization["code_verifier"]),
        },
    )


def _write_codex_auth(tokens: dict[str, Any], output_path: Path) -> None:
    access = str(tokens.get("access_token") or "")
    refresh = str(tokens.get("refresh_token") or "")
    id_token = str(tokens.get("id_token") or "")
    if not access or not refresh or not id_token:
        raise RuntimeError(
            "Token exchange returned no access_token, refresh_token, or id_token"
        )

    token_data: dict[str, Any] = {
        "id_token": id_token,
        "access_token": access,
        "refresh_token": refresh,
    }
    account_id = _extract_account_id(tokens)
    if account_id:
        token_data["account_id"] = account_id

    auth = {
        "OPENAI_API_KEY": None,
        "auth_mode": "chatgpt",
        "tokens": token_data,
        "last_refresh": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_name(f"{output_path.name}.{os.getpid()}.tmp")
    tmp_path.write_text(json.dumps(auth, indent=2), encoding="utf-8")
    tmp_path.chmod(0o600)
    os.replace(tmp_path, output_path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create isolated BruMark Codex OAuth auth."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=_default_output_path(),
        help="Codex auth JSON output path.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=900,
        help="Seconds to wait for browser/device authorization.",
    )
    args = parser.parse_args()

    device = _request_device_code()
    user_code = str(device.get("user_code") or "")
    if not user_code:
        raise RuntimeError(f"Unexpected device response: {device!r}")

    print(f"Open: {DEVICE_URL}")
    print(f"Code: {user_code}")
    print("Waiting for authorization...")

    authorization = _poll_device_authorization(device, args.timeout)
    tokens = _exchange_tokens(authorization)
    output_path = args.output.expanduser()
    _write_codex_auth(tokens, output_path)

    print(f"Saved BruMark Codex auth: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
