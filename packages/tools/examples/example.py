"""Exercise SearchTools with deterministic in-memory dependencies.

Run from the workspace root with:
``uv run --package tools python packages/tools/examples/example.py``
"""

from __future__ import annotations

import json
from typing import Any

from tools.search.search_tools import SearchTools


def _row(document_id: str, embedding: list[float], score: float) -> dict[str, Any]:
    return {
        "node": {
            "id": f"element-{document_id}",
            "labels": ["Document"],
            "properties": {
                "id": document_id,
                "body": f"A sample passage about {document_id}.",
                "date": "2026-12-17",
                "file_name": f"{document_id}.txt",
                "subject": f"Sample {document_id}",
                "raw_text": f"Full sample text for {document_id}.",
                "embedding": embedding,
            },
        },
        "score": score,
    }


class DemoBackend:
    """Return small fixture results in the shape expected from Neo4jBackend."""

    def __init__(self) -> None:
        self.rows = [
            _row("vector-search", [1.0, 0.0], 0.95),
            _row("hybrid-search", [0.7, 0.7], 0.87),
            _row("full-text-search", [0.0, 1.0], 0.78),
        ]

    def execute(
        self,
        query_name: str,
        identifiers: dict[str, str] | None = None,
        **params: Any,
    ) -> dict[str, Any]:
        del identifiers, params
        if query_name == "search.fulltext":
            rows = list(reversed(self.rows))
        else:
            rows = self.rows
        return {"data": rows, "notifications": []}


class DemoModelManager:
    def embed_query(self, query: str, instruction: str) -> list[float]:
        print(f"Embedding query with instruction: {instruction}")
        print(f"Query: {query}")
        return [1.0, 0.0]

    def rerank_documents(
        self, query: str, documents: list[Any], top_n: int = 10
    ) -> list[Any]:
        del query
        return documents[:top_n]


def main() -> None:
    search = SearchTools(
        backend=DemoBackend(),
        model_manager=DemoModelManager(),
        max_results=3,
    )

    for name, result in (
        ("Vector search", search.vector_search("vector retrieval", top_k=2)),
        ("Full-text search", search.full_text_search("full text retrieval", top_k=2)),
        ("Hybrid search", search.hybrid_search("combine retrieval methods", top_k=2)),
        ("Query search", search.query_search("\\RETURN 1 AS value")),
    ):
        print(f"\n=== {name} ===")
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()