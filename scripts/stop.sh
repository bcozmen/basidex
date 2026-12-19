#!/bin/bash

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_DIR="$ROOT_DIR/.pids"

echo "Stopping Basidex..."

stop_pid() {
    NAME="$1"
    PID_FILE="$PID_DIR/$NAME.pid"

    [ -f "$PID_FILE" ] || return

    PID="$(cat "$PID_FILE")"

    if kill -0 "$PID" 2>/dev/null; then
        echo "Stopping $NAME..."
        kill "$PID"
    fi

    rm -f "$PID_FILE"
}

stop_qwen() {
    ALIAS="$1"

    PIDS=$(pgrep -f "llama serve.*--alias $ALIAS" || true)

    if [ -n "$PIDS" ]; then
        while IFS= read -r PID; do
            [ -n "$PID" ] || continue
            echo "Stopping $ALIAS (PID: $PID)"
            kill "$PID" 2>/dev/null || true
        done <<< "$PIDS"
    else
        echo "$ALIAS already stopped."
    fi
}

stop_pid frontend
stop_pid backend

stop_qwen qwen4-35b
stop_qwen qwen3-embedding4b
stop_qwen qwen3-reranker4b

rm -f "$PID_DIR/qwen.pid"
rm -f "$PID_DIR/qwen-e.pid"
rm -f "$PID_DIR/qwen-r.pid"

echo "Waiting for shutdown..."
sleep 3

echo "Basidex stopped!"
