from typing import Any

import pytest

from tools.search.search_tools import SearchTools


def backend_row(
    document_id: str,
    embedding: list[float] | None = None,
    score: float | None = None,
) -> dict[str, Any]:
    return {
        "node": {
            "id": f"element-{document_id}",
            "labels": ["Document"],
            "properties": {
                "id": document_id,
                "body": f"Body {document_id}",
                "date": "2026-12-17",
                "file_name": f"{document_id}.txt",
                "subject": f"Subject {document_id}",
                "raw_text": f"Raw text {document_id}",
                "embedding": embedding,
            },
        },
        "score": score,
    }


class FakeBackend:
    def __init__(self) -> None:
        self.vector_rows: list[dict[str, Any]] = []
        self.full_text_rows: list[dict[str, Any]] = []
        self.query_response: dict[str, Any] = {"data": [], "notifications": []}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def execute(self, query_name: str, **params: Any) -> dict[str, Any]:
        self.calls.append((query_name, params))
        if query_name == "search.vector":
            return {"data": self.vector_rows, "notifications": []}
        if query_name == "search.fulltext":
            return {"data": self.full_text_rows, "notifications": []}
        return self.query_response

    def execute_safe(self, query: str, **params: Any) -> dict[str, Any]:
        if not query.startswith("\\"):
            raise ValueError("Direct queries must be prefixed with a backslash")
        return self.execute(query, **params)


class FakeEmbedder:
    def __init__(self, vector: list[float] | None = None) -> None:
        self.vector = vector or [1.0, 0.0]
        self.calls: list[tuple[str, str]] = []

    def embed_query(self, query: str, instruction: str) -> list[float]:
        self.calls.append((query, instruction))
        return self.vector


class FakeReranker:
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[Any], int]] = []
        self.reverse_results = False

    def rerank(self, query: str, documents: list[Any], top_n: int) -> list[Any]:
        self.calls.append((query, documents, top_n))
        if self.reverse_results:
            documents = list(reversed(documents))
        return documents[:top_n]


class FakeModelManager:
    def __init__(self, embedder: FakeEmbedder, reranker: FakeReranker) -> None:
        self.embedder = embedder
        self.reranker = reranker

    def embed_query(self, query: str, instruction: str) -> list[float]:
        return self.embedder.embed_query(query, instruction)

    def rerank_documents(
        self, query: str, documents: list[Any], top_n: int = 10
    ) -> list[Any]:
        return self.reranker.rerank(query, documents, top_n)


@pytest.fixture
def search_tools() -> tuple[SearchTools, FakeBackend, FakeEmbedder, FakeReranker]:
    backend = FakeBackend()
    embedder = FakeEmbedder()
    reranker = FakeReranker()
    model_manager = FakeModelManager(embedder, reranker)
    tools = SearchTools(
        backend=backend,
        model_manager=model_manager,
        instruction="Find useful information",
        max_results=5,
        candidate_multiplier=3,
        mmr_lambda=0.3,
    )
    return tools, backend, embedder, reranker


def test_get_tools_returns_public_search_methods(search_tools: tuple[Any, ...]) -> None:
    tools, _, _, _ = search_tools

    assert tools.get_tools() == (
        tools.vector_search,
        tools.full_text_search,
        tools.hybrid_search,
        tools.query_search,
    )


@pytest.mark.parametrize(
    ("top_k", "expected"),
    [(None, 5), (1, 1), (5, 5), (20, 5)],
)
def test_limit_top_k_defaults_and_caps_results(
    search_tools: tuple[Any, ...], top_k: int | None, expected: int
) -> None:
    tools, _, _, _ = search_tools

    assert tools._limit_top_k(top_k) == expected


@pytest.mark.parametrize("top_k", [0, -1, -100])
def test_limit_top_k_rejects_non_positive_values(
    search_tools: tuple[Any, ...], top_k: int
) -> None:
    tools, _, _, _ = search_tools

    with pytest.raises(ValueError, match="top_k must be positive"):
        tools._limit_top_k(top_k)


def test_vector_search_embeds_retrieves_diversifies_reranks_and_serializes(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, embedder, reranker = search_tools
    backend.vector_rows = [
        backend_row("doc-1", [1.0, 0.0], 0.95),
        backend_row("doc-2", [0.99, 0.1], 0.90),
        backend_row("doc-3", [0.0, 1.0], 0.80),
    ]

    results = tools.vector_search("find a document", top_k=2)

    assert embedder.calls == [("find a document", "Find useful information")]
    assert backend.calls == [
        (
            "search.vector",
            {
                "identifiers": {
                    "label": "Document",
                    "index_name": "document_embeddings",
                },
                "query_embedding": [1.0, 0.0],
                "limit": 12,
            },
        )
    ]
    assert reranker.calls[0][0] == "find a document"
    assert [document.id for document in reranker.calls[0][1]] == [
        "doc-1",
        "doc-3",
        "doc-2",
    ]
    assert reranker.calls[0][2] == 2
    assert results == [
        {
            "id": "doc-1",
            "body": "Body doc-1",
            "date": "2026-12-17",
            "file_name": "doc-1.txt",
            "subject": "Subject doc-1",
            "score": 0.95,
        },
        {
            "id": "doc-3",
            "body": "Body doc-3",
            "date": "2026-12-17",
            "file_name": "doc-3.txt",
            "subject": "Subject doc-3",
            "score": 0.8,
        },
    ]


def test_vector_search_empty_backend_result_returns_empty_list(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools

    assert tools.vector_search("no matches", top_k=3) == []
    assert backend.calls[0][1]["limit"] == 18


def test_vector_search_rejects_mismatched_embedding_dimensions(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools
    backend.vector_rows = [backend_row("bad-vector", [1.0, 0.0, 0.0], 0.9)]

    with pytest.raises(ValueError, match="same dimension as the query embedding"):
        tools.vector_search("query", top_k=1)


def test_vector_search_uses_reranker_order_in_public_results(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, reranker = search_tools
    reranker.reverse_results = True
    backend.vector_rows = [
        backend_row("doc-1", [1.0, 0.0], 0.9),
        backend_row("doc-2", [0.0, 1.0], 0.8),
    ]

    results = tools.vector_search("reranked query", top_k=1)

    assert reranker.calls[0][0] == "reranked query"
    assert [result["id"] for result in results] == ["doc-2"]


def test_full_text_search_normalizes_before_slicing_and_serializing(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools
    backend.full_text_rows = [
        backend_row("doc-1", score=0.9),
        backend_row("doc-2", score=0.8),
        backend_row("doc-3", score=0.7),
    ]

    results = tools.full_text_search("search terms", top_k=2)

    assert backend.calls == [
        (
            "search.fulltext",
            {
                "identifiers": {
                    "label": "Document",
                    "index_name": "document_fulltext",
                },
                "search_query": "search terms",
                "limit": 2,
            },
        )
    ]
    assert [result["id"] for result in results] == ["doc-1", "doc-2"]
    assert all("raw_text" not in result and "embedding" not in result for result in results)


def test_full_text_search_tolerates_documents_without_body_or_internal_fields(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools
    backend.full_text_rows = [
        {
            "node": {
                "id": "element-partial",
                "labels": ["Document"],
                "properties": {
                    "id": "partial",
                    "date": "2026-12-17",
                    "file_name": "partial.txt",
                    "subject": "Partial document",
                },
            },
            "score": 0.75,
        }
    ]

    results = tools.full_text_search("search terms", top_k=1)

    assert results == [
        {
            "id": "partial",
            "body": "",
            "date": "2026-12-17",
            "file_name": "partial.txt",
            "subject": "Partial document",
            "score": 0.75,
        }
    ]


@pytest.mark.parametrize(
    ("element_id", "expected_id"),
    [("4:ab12cd34:57", "4:ab12cd34:57"), (None, "graph-id-fallback.txt")],
)
def test_search_uses_stable_id_when_document_has_no_id_property(
    search_tools: tuple[Any, ...],
    element_id: str | None,
    expected_id: str,
) -> None:
    tools, backend, _, _ = search_tools
    result = backend_row("graph-id-fallback", [1.0, 0.0], 0.9)
    result["node"]["id"] = element_id
    del result["node"]["properties"]["id"]
    backend.vector_rows = [result]

    assert tools.vector_search("graph schema", top_k=1)[0]["id"] == expected_id


@pytest.mark.parametrize("top_k", [None, 50])
def test_full_text_search_applies_default_and_maximum_result_cap(
    search_tools: tuple[Any, ...], top_k: int | None
) -> None:
    tools, backend, _, _ = search_tools
    backend.full_text_rows = [backend_row(f"doc-{i}") for i in range(1, 7)]

    results = tools.full_text_search("search terms", top_k=top_k)

    assert backend.calls[0][1]["limit"] == 5
    assert len(results) == 5


def test_hybrid_search_fuses_both_sources_then_reranks(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, reranker = search_tools
    backend.vector_rows = [
        backend_row("doc-1", [1.0, 0.0], 0.9),
        backend_row("doc-2", [0.0, 1.0], 0.8),
        backend_row("doc-3", [-1.0, 0.0], 0.7),
    ]
    backend.full_text_rows = [
        backend_row("doc-2", score=0.95),
        backend_row("doc-2", score=0.90),
        backend_row("doc-4", score=0.85),
    ]

    results = tools.hybrid_search("hybrid query", top_k=2)

    assert [call[0] for call in backend.calls] == ["search.vector", "search.fulltext"]
    assert backend.calls[0][1]["limit"] == 12
    assert backend.calls[1][1]["limit"] == 6
    assert reranker.calls[0][0] == "hybrid query"
    assert reranker.calls[0][2] == 2
    assert [document.id for document in reranker.calls[0][1]][:2] == ["doc-2", "doc-1"]
    assert [result["id"] for result in results] == ["doc-2", "doc-1"]
    assert len({result["id"] for result in results}) == len(results)


def test_query_search_tool_runs_direct_query_and_normalizes_response(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools
    backend.query_response = {
        "data": [
            {
                "node": {
                    "id": "element-123",
                    "labels": ["Document"],
                    "properties": {
                        "id": 123,
                        "body": "A result",
                        "date": "2026-12-17",
                        "file_name": "result.txt",
                        "subject": "Result",
                        "embedding": [0.1, 0.2],
                        "raw_text": "internal text",
                    },
                }
            }
        ],
        "notifications": ["Read-only query"],
    }

    query_search = tools.get_tools()[-1]
    response = query_search("\\MATCH (n) RETURN n")

    assert backend.calls == [("\\MATCH (n) RETURN n", {})]
    assert response == {
        "data": [
            {
                "id": "123",
                "body": "A result",
                "date": "2026-12-17",
                "file_name": "result.txt",
                "subject": "Result",
                "score": None,
            }
        ],
        "notifications": ["Read-only query"],
    }


def test_query_search_adds_direct_query_marker_when_omitted(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools

    tools.query_search("MATCH (n) RETURN count(n)")

    assert backend.calls == [("\\MATCH (n) RETURN count(n)", {})]


def test_query_search_preserves_generic_cypher_rows(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools
    backend.query_response = {
        "data": [{"count(n)": 0}],
        "notifications": [],
    }

    response = tools.query_search("MATCH (n) RETURN count(n)")

    assert response == {"data": [{"count(n)": 0}], "notifications": []}


def test_query_search_strips_sensitive_fields_recursively(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools
    backend.query_response = {
        "data": [
            {
                "person": {
                    "id": "person-1",
                    "labels": ["Person"],
                    "properties": {
                        "name": "Flor Wauthier",
                        "raw_text": "hidden person data",
                    },
                },
                "relationship": {"id": "rel-1", "type": "SENT", "properties": {}},
                "document": {
                    "id": "document-1",
                    "labels": ["Document", "Email"],
                    "properties": {
                        "file_name": "mail.eml",
                        "embedding": [0.1, 0.2],
                        "raw_text": "hidden document data",
                    },
                },
                "metadata": {"embedding": "hidden", "keep": "visible"},
            }
        ],
        "notifications": [],
    }

    response = tools.query_search(
        "MATCH (p:Person)-[r]->(n:Document) RETURN p, r, n"
    )
    row = response["data"][0]

    assert row["person"]["properties"] == {"name": "Flor Wauthier"}
    assert row["document"]["properties"] == {"file_name": "mail.eml"}
    assert row["metadata"] == {"keep": "visible"}


@pytest.mark.parametrize(
    "query",
    [
        "MATCH (n:Document) RETURN n.embedding AS vector",
        "MATCH (n:Document) RETURN n.raw_text AS content",
        "MATCH (n:Document) RETURN n['embedding'] AS vector",
        'MATCH (n:Document) RETURN n["raw_text"] AS content',
        "MATCH (n:Document) RETURN n[$field] AS value",
    ],
)
def test_query_search_rejects_sensitive_or_dynamic_property_access(
    search_tools: tuple[Any, ...], query: str
) -> None:
    tools, backend, _, _ = search_tools

    with pytest.raises(ValueError, match="(embedding|raw_text|Dynamic property)"):
        tools.query_search(query)

    assert backend.calls == []


def test_query_search_caps_results_at_top_k(search_tools: tuple[Any, ...]) -> None:
    tools, backend, _, _ = search_tools
    backend.query_response = {
        "data": [{"row": index} for index in range(12)],
        "notifications": [],
    }

    response = tools.query_search("RETURN 1 AS row", top_k=3)

    assert response["data"] == [{"row": 0}, {"row": 1}, {"row": 2}]


def test_query_search_rejects_non_positive_top_k(search_tools: tuple[Any, ...]) -> None:
    tools, backend, _, _ = search_tools

    with pytest.raises(ValueError, match="top_k must be positive"):
        tools.query_search("RETURN 1 AS row", top_k=0)

    assert backend.calls == []


def test_query_search_rejects_empty_query(search_tools: tuple[Any, ...]) -> None:
    tools, backend, _, _ = search_tools

    with pytest.raises(ValueError, match="query must not be empty"):
        tools.query_search("  ")

    assert backend.calls == []


def test_search_methods_reject_invalid_top_k_before_backend_call(
    search_tools: tuple[Any, ...],
) -> None:
    tools, backend, _, _ = search_tools

    for search in (tools.vector_search, tools.full_text_search, tools.hybrid_search):
        with pytest.raises(ValueError, match="top_k must be positive"):
            search("query", top_k=0)

    assert backend.calls == []
