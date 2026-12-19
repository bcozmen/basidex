#!/bin/bash

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_DIR="$ROOT_DIR/.pids"

echo "================================"
echo "       BASIDEX STATUS"
echo "================================"

check_port() {
    NAME="$1"
    PORT="$2"

    if curl -fsS --max-time 2 "http://127.0.0.1:$PORT/" >/dev/null 2>&1; then
        echo "🟢 $NAME running (port $PORT)"
    else
        echo "🔴 $NAME not responding (port $PORT)"
    fi
}

check_pid() {
    NAME="$1"
    PID_FILE="$PID_DIR/$NAME.pid"

    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        echo "🟢 $NAME running (PID: $(cat "$PID_FILE"))"
    else
        echo "🔴 $NAME stopped"
    fi
}

check_port "Qwen LLM" 8005
check_port "Qwen Embeddings" 8006
check_port "Qwen Reranker" 8007

check_pid "backend"
check_pid "frontend"

echo "================================"
