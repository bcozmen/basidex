"""Shared helpers for the runnable RAG examples."""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from dotenv import load_dotenv

from models.model_manager import ModelManager


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


def create_manager() -> ModelManager:
    env_file = os.environ.get("BASIDEX_ENV_FILE", str(WORKSPACE_ROOT / ".env.dev"))
    load_dotenv(env_file, override=False)
    settings = SimpleNamespace(
        llm_url=os.environ["LLM_URL"],
        embedding_url=os.environ["EMBEDDING_URL"],
        reranker_url=os.environ["RERANKER_URL"],
        openai_api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"),
        neo4j_uri=os.environ.get("NEO4J_RO_URI", os.environ["NEO4J_URI"]),
        neo4j_username=os.environ.get(
            "NEO4J_RO_USERNAME", os.environ["NEO4J_USERNAME"]
        ),
        neo4j_password=os.environ.get(
            "NEO4J_RO_PASSWORD", os.environ["NEO4J_PASSWORD"]
        ),
        neo4j_database=os.environ.get(
            "NEO4J_RO_DATABASE", os.environ["NEO4J_DATABASE"]
        ),
    )
    return ModelManager(settings)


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