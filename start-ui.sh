#!/bin/bash
# BruMark - Start the UI via Docker
# Builds runtime SQLite cache from local JSON snapshots (~/.brumark/results by default).

set -e

RESULTS_DIR="${BRUMARK_RESULTS_DIR:-$HOME/.brumark/results}"
mkdir -p "$RESULTS_DIR"
export BRUMARK_RESULTS_DIR="$RESULTS_DIR"

echo "BruMark - Starting UI"
echo "====================="
echo "Results dir: $RESULTS_DIR"
echo ""

if docker compose version >/dev/null 2>&1; then
  docker compose up --build -d
  STOP_COMMAND="docker compose down"
elif command -v docker-compose >/dev/null 2>&1; then
  docker-compose up --build -d
  STOP_COMMAND="docker-compose down"
else
  docker build -t brumark-ui .
  docker rm -f brumark >/dev/null 2>&1 || true
  docker run \
    --detach \
    --name brumark \
    --publish 5000:5000 \
    --volume "$RESULTS_DIR:/app/benchmark_results" \
    --env PYTHONUNBUFFERED=1 \
    --env BRUMARK_RESULTS_DIR=/app/benchmark_results \
    brumark-ui
  STOP_COMMAND="docker rm -f brumark"
fi

echo ""
echo "✅ BruMark UI is running at:"
echo ""
echo "   http://localhost:5000"
echo ""
echo "To stop: $STOP_COMMAND"
