"""Shared helpers for the runnable RAG examples."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from models.model_manager import ModelManager


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


def create_manager() -> ModelManager:
    env_file = os.environ.get("BASIDEX_ENV_FILE", str(WORKSPACE_ROOT / ".env.dev"))
    return ModelManager(env_file=env_file)


def print_visible_output(manager: ModelManager, output: Any) -> None:
    """Print parsed user-facing/tool events without exposing reasoning text."""
    parsed = manager.parse_output(output)
    if parsed is None:
        print("No parsed output.")
        return

    for message in parsed["messages"]:
        if message["type"] == "reasoning":
            continue
        content = message.get("content")
        if isinstance(content, (dict, list)):
            content = json.dumps(content, ensure_ascii=False, default=str)
        name = message.get("name")
        label = f"{message['type'].upper()} {name}" if name else message["type"].upper()
        print(f"{label}: {content}")