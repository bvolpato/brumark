#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Codex refresh tokens rotate automatically in BruMark's isolated auth cache."
echo "Starting device re-authentication to recover or replace an invalid rotation."
exec uv run "$REPO_ROOT/scripts/codex_auth_device_login.py" "$@"
