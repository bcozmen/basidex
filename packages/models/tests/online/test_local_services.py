"""Opt-in integration tests for local services.

Run with RUN_ONLINE_TESTS=1 and local services on ports 8005-8007 and 7688.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from langchain_core.tools import tool

from models.model_manager import ModelManager
from tools.search.schemas.documents import InternalDocument
from tools.search.search_tools import SearchTools


pytestmark = [
    pytest.mark.integration,
    pytest.mark.online,
    pytest.mark.slow,
    pytest.mark.skipif(
        os.environ.get("RUN_ONLINE_TESTS") != "1",
        reason="set RUN_ONLINE_TESTS=1 to contact local services",
    ),
]

LLM_URL = "http://127.0.0.1:8005/v1"
EMBEDDING_URL = "http://127.0.0.1:8006/v1"
RERANKER_URL = "http://127.0.0.1:8007"
NEO4J_URI = "bolt://localhost:7688"
QUERY_ROOT = Path(__file__).parents[3] / "qcypher" / "src" / "qcypher" / "queries"


@pytest.fixture
def manager() -> ModelManager:
    settings = SimpleNamespace(
        llm_url=LLM_URL,
        embedding_url=EMBEDDING_URL,
        reranker_url=RERANKER_URL,
        openai_api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"),
        neo4j_uri=NEO4J_URI,
        neo4j_username="neo4j",
        neo4j_password="password",
        neo4j_database="neo4j",
    )

    instance = ModelManager(settings)
    instance.llm = instance.get_llm(max_tokens=160, temperature=0)
    return instance


def test_local_llm_invoke_and_stream(manager: ModelManager) -> None:
    response = manager.llm.invoke("Reply with the short phrase: online model ready")
    parsed = manager.parse_output(response)

    assert parsed is not None
    assert parsed["is_streaming"] is False
    assert any(message["type"] == "answer" for message in parsed["messages"])

    manager.clear_parser()
    final_chunk = None
    for chunk in manager.llm.stream("Reply with the short phrase: streaming model ready"):
        final_chunk = manager.parse_output(chunk)

    assert final_chunk is not None
    assert final_chunk["is_streaming"] is True
    assert any(message["type"] == "answer" for message in final_chunk["full_messages"])


def test_local_llm_with_reasoning_disabled(manager: ModelManager) -> None:
    llm = manager.get_llm(
        temperature=0,
        max_tokens=160,
        extra_body={
            "chat_template_kwargs": {
                "reasoning_effort": "off",
                "enable_thinking": False,
                "preserve_thinking": False,
            }
        },
    )

    response = llm.invoke("What is 23 times 17? Answer with the number only.")
    parsed = manager.parse_output(response)

    assert parsed is not None
    assert [message["type"] for message in parsed["messages"]] == ["answer"]
    assert "391" in parsed["messages"][0]["content"]

    manager.clear_parser()
    for chunk in llm.stream("What is 23 times 17? Answer with the number only."):
        final_chunk = manager.parse_output(chunk)

    assert final_chunk is not None
    assert [message["type"] for message in final_chunk["full_messages"]] == ["answer"]
    assert "391" in final_chunk["full_messages"][0]["content"]


def test_local_embedding_and_reranker(manager: ModelManager) -> None:
    query_vector = manager.embed_query("What is the weather in Berlin?")
    document_vectors = manager.embed_documents(
        ["Berlin is sunny.", "Tokyo is rainy."]
    )

    assert query_vector
    assert len(document_vectors) == 2
    assert all(len(vector) == len(query_vector) for vector in document_vectors)

    documents = [
        InternalDocument(
            id="berlin",
            body="Berlin is sunny.",
            date="2026-12-17",
            file_name="berlin.txt",
            subject="Berlin weather",
            raw_text="Berlin sunny weather",
        ),
        InternalDocument(
            id="tokyo",
            body="Tokyo is rainy.",
            date="2026-12-17",
            file_name="tokyo.txt",
            subject="Tokyo weather",
            raw_text="Tokyo rainy weather",
        ),
    ]
    ranked = manager.rerank_documents("weather in Berlin", documents, top_n=2)

    assert len(ranked) == 2
    assert {document.id for document in ranked} == {"berlin", "tokyo"}
    assert all(document.score is not None for document in ranked)


def test_health_checks_all_local_services(manager: ModelManager) -> None:
    backend = manager.get_backend(str(QUERY_ROOT), "neo4j")
    try:
        result = manager.health(backend)
    finally:
        backend.close()

    assert result["status"] == "healthy"
    assert result["checks"] == {
        "llm": {"status": "ok"},
        "embedder": {"status": "ok"},
        "reranker": {"status": "ok"},
        "backend": {"status": "ok"},
    }


def test_local_neo4j_tools_and_agent_integration(manager: ModelManager) -> None:
    backend = manager.get_backend(str(QUERY_ROOT), "neo4j")
    try:
        assert backend._is_read_only is True
        with backend.driver.session(database="system") as session:
            database = session.run(
                "SHOW DATABASES YIELD name, currentStatus "
                "WHERE name = $database RETURN currentStatus",
                database=manager.neo4j_database,
            ).single()
        if database is None or database["currentStatus"] != "online":
            status = None if database is None else database["currentStatus"]
            pytest.skip(f"Neo4j database is not online (currentStatus={status!r})")

        search_tools = SearchTools(
            backend=backend,
            model_manager=manager,
            max_results=2,
        )

        @tool
        def lookup_sample_document() -> str:
            """Fetch a fixed read-only sample record from Neo4j."""
            query = (
                "\\RETURN {id: 'online-doc', body: 'Online integration fixture.', "
                "date: '2026-12-17', file_name: 'online.txt', "
                "subject: 'Online integration'} AS node"
            )
            return json.dumps(search_tools.query_search(query))

        agent = manager.create_agent(
            tools=[lookup_sample_document],
            system_prompt=(
                "Always call lookup_sample_document before answering. "
                "Keep the final answer to one sentence."
            ),
        )
        result = agent.invoke(
            {"messages": [{"role": "user", "content": "Find the sample record."}]}
        )
        parsed = manager.parse_output(result)

        assert parsed is not None
        message_types = [message["type"] for message in parsed["messages"]]
        assert "tool_call" in message_types
        assert "tool_result" in message_types
        assert "answer" in message_types
        tool_result = next(
            message for message in parsed["messages"]
            if message["type"] == "tool_result"
        )
        assert "online-doc" in tool_result["content"]
    finally:
        backend.close()
        manager._backend_cache.clear()
