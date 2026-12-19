"""Demonstrate named Cypher, chat, and prompt queries without requiring Neo4j.

Run from the workspace root with:
``uv run --package qcypher python packages/qcypher/examples/example.py``

Pass ``--execute-cypher`` to execute the named Cypher query. That mode requires
the read-only Neo4j environment variables documented in the package README.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from types import SimpleNamespace

from langchain_core.prompts import ChatPromptTemplate, PromptTemplate

from qcypher import LangChainBackend, Neo4jBackend
from qcypher.registry import QueryRegistry


QUERY_ROOT = Path(__file__).parent / "queries"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--execute-cypher",
        action="store_true",
        help="Execute the example query using read-only Neo4j credentials.",
    )
    args = parser.parse_args()

    print("=== Named Cypher query ===")
    cypher_registry = QueryRegistry(QUERY_ROOT / "cypher")
    cypher, _ = cypher_registry.load("people.find_by_name")
    print(cypher)

    label_query, _ = cypher_registry.load(
        "identifiers.by_label", identifiers={"label": "Person"}
    )
    print("Cypher after identifier replacement:")
    print(label_query)

    if args.execute_cypher:
        backend = Neo4jBackend(
            path=str(QUERY_ROOT),
            settings=SimpleNamespace(
                neo4j_uri=os.environ["NEO4J_RO_URI"],
                neo4j_username=os.environ["NEO4J_RO_USERNAME"],
                neo4j_password=os.environ["NEO4J_RO_PASSWORD"],
                neo4j_database=os.environ["NEO4J_RO_DATABASE"],
            ),
        )
        try:
            result = backend.execute(
                "people.find_by_name",
                name=os.environ.get("EXAMPLE_PERSON_NAME", "Ada"),
            )
            print(f"Neo4j result: {result}")
        finally:
            backend.close()

    print("\n=== Text prompt ===")
    prompt_backend = LangChainBackend(str(QUERY_ROOT))
    text_prompt = prompt_backend.execute("summarize")
    assert isinstance(text_prompt, PromptTemplate)
    print(text_prompt.invoke({"text": "Hybrid search combines vector and text search."}).to_string())

    print("\n=== Chat prompt with history ===")
    chat_prompt = prompt_backend.execute("conversation")
    assert isinstance(chat_prompt, ChatPromptTemplate)
    messages = chat_prompt.invoke(
        {
            "history": [
                ("human", "What can you help me search for?"),
                ("ai", "I can help search the knowledge base."),
            ],
            "question": "Explain it briefly.",
        }
    ).to_messages()
    for message in messages:
        print(f"{message.type.upper()}: {message.content}")


if __name__ == "__main__":
    main()