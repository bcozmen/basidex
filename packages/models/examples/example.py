"""Runnable examples for ModelManager.

Set the service variables expected by ModelManager (or point
BASIDEX_ENV_FILE at a dotenv file), then run this from the workspace root with
``uv run --package models python packages/models/examples/example.py``.
"""

import json
import os
from typing import Any

from langchain_core.tools import tool

from models.model_manager import ModelManager


def _print_parsed(manager: ModelManager, output: Any) -> None:
    parsed = manager.parse_output(output)
    if parsed is None:
        print("No parsed output.")
        return

    for message in parsed["messages"]:
        kind = message["type"].upper()
        content = message.get("content")
        if isinstance(content, (dict, list)):
            content = json.dumps(content, ensure_ascii=False, default=str)
        print(f"{kind}: {content}")


def main() -> None:
    env_file = os.environ.get("BASIDEX_ENV_FILE", ".env.dev")
    manager = ModelManager(env_file=env_file)

    print("=== Direct LLM call ===")
    response = manager.llm.invoke("Explain hybrid search in one sentence.")
    _print_parsed(manager, response)

    print("\n=== Embedding call ===")
    query_vector = manager.embed_query("Find documents about community building.")
    print(f"Query embedding dimensions: {len(query_vector)}")

    @tool
    def lookup_topic(topic: str) -> str:
        """Return a small example knowledge-base entry for a topic."""
        return f"Example note: {topic} benefits from clear goals and relevant evidence."

    print("\n=== Agent with a tool ===")
    agent = manager.create_agent(
        tools=[lookup_topic],
        system_prompt="Call lookup_topic before answering, then summarize its result.",
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Give me a note about hybrid search."}]}
    )
    _print_parsed(manager, result)


if __name__ == "__main__":
    main()
