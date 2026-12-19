#!/bin/bash

set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$ROOT_DIR/logs"
PID_DIR="$ROOT_DIR/.pids"

mkdir -p "$LOG_DIR" "$PID_DIR"

cd "$ROOT_DIR"

start_service() {
    NAME="$1"
    shift

    PID_FILE="$PID_DIR/$NAME.pid"

    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        echo "$NAME already running."
        return
    fi

    rm -f "$PID_FILE"

    echo "Starting $NAME..."

    nohup "$@" > "$LOG_DIR/$NAME.log" 2>&1 &

    echo $! > "$PID_FILE"

    echo "$NAME started (PID: $!)"
}

wait_for_model() {
    NAME="$1"
    URL="$2"
    TIMEOUT=300

    echo "Waiting for $NAME at $URL..."
    for ((elapsed = 0; elapsed < TIMEOUT; elapsed++)); do
        if curl -fsS --max-time 2 "$URL" >/dev/null 2>&1; then
            echo "$NAME is ready."
            return 0
        fi
        sleep 1
    done

    echo "Timed out waiting for $NAME at $URL after ${TIMEOUT}s." >&2
    echo "Check $LOG_DIR/$NAME.log for startup errors." >&2
    return 1
}

# Qwen services
start_service "qwen" qwen
start_service "qwen-e" qwen -e
start_service "qwen-r" qwen -r

# Model processes start asynchronously; the backend queries all three APIs
# during import, so wait until their model endpoints are available first.
wait_for_model "qwen" "http://127.0.0.1:8005/v1/models"
wait_for_model "qwen-e" "http://127.0.0.1:8006/v1/models"
wait_for_model "qwen-r" "http://127.0.0.1:8007/v1/models"

# Backend
start_service "backend" uv run --package librarian librarian-api

# Frontend
start_service "frontend" npm --prefix "$ROOT_DIR/apps/frontend" run dev -- --host 0.0.0.0

echo ""
echo "Startup commands executed."
echo "Logs: $LOG_DIR"
