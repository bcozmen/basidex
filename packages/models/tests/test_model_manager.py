from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from langchain_core.messages import AIMessageChunk, ToolMessage

from models import model_manager as model_manager_module
from models.model_manager import ModelManager


@pytest.fixture
def manager_environment() -> SimpleNamespace:
    return SimpleNamespace(
        llm_url="http://llm.test/v1",
        embedding_url="http://embedding.test/v1",
        reranker_url="http://reranker.test",
        openai_api_key="EMPTY",
        neo4j_uri="bolt://neo4j-read.test:7687",
        neo4j_username="read-user",
        neo4j_password="read-password",
        neo4j_database="read-db",
    )


@pytest.fixture
def initialized_manager(
    monkeypatch: pytest.MonkeyPatch,
    manager_environment: SimpleNamespace,
) -> tuple[ModelManager, dict[str, Any]]:
    chat_models: list[object] = []

    def create_chat(**kwargs: Any) -> object:
        model = object()
        chat_models.append(model)
        return model

    clients = {
        "chat": Mock(side_effect=create_chat),
        "chat_models": chat_models,
        "embedding": Mock(return_value=Mock()),
        "reranker": Mock(return_value=Mock()),
        "get_model_name": Mock(side_effect=lambda url: f"model-for-{url}"),
    }
    monkeypatch.setattr(model_manager_module, "ChatOpenAI", clients["chat"])
    monkeypatch.setattr(model_manager_module, "OpenAIEmbeddings", clients["embedding"])
    monkeypatch.setattr(model_manager_module, "Reranker", clients["reranker"])
    monkeypatch.setattr(model_manager_module, "get_model_name", clients["get_model_name"])

    return ModelManager(manager_environment), clients


def test_init_uses_settings_and_constructs_clients_without_network(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, clients = initialized_manager

    assert manager.llm is clients["chat_models"][0]
    assert manager.embedder is clients["embedding"].return_value
    assert manager.reranker is clients["reranker"].return_value
    assert manager.neo4j_uri == "bolt://neo4j-read.test:7687"

    clients["chat"].assert_called_once_with(
        model="model-for-http://llm.test/v1",
        base_url="http://llm.test/v1",
        api_key="EMPTY",
        **ModelManager.LLM_DEFAULT_ARGUMENTS,
    )
    clients["embedding"].assert_called_once_with(
        model="model-for-http://embedding.test/v1",
        base_url="http://embedding.test/v1",
        api_key="EMPTY",
    )
    clients["reranker"].assert_called_once_with(
        url="http://reranker.test",
        model="model-for-http://reranker.test",
    )


def test_init_uses_passed_llm_arguments_as_defaults(
    monkeypatch: pytest.MonkeyPatch,
    manager_environment: SimpleNamespace,
) -> None:
    chat = Mock(return_value=object())
    monkeypatch.setattr(model_manager_module, "ChatOpenAI", chat)
    monkeypatch.setattr(model_manager_module, "OpenAIEmbeddings", Mock(return_value=Mock()))
    monkeypatch.setattr(model_manager_module, "Reranker", Mock(return_value=Mock()))
    monkeypatch.setattr(
        model_manager_module,
        "get_model_name",
        Mock(side_effect=lambda url: f"model-for-{url}"),
    )

    manager = ModelManager(manager_environment, max_tokens=24000)

    assert manager.llm_arguments["max_tokens"] == 24000
    assert chat.call_args.kwargs["max_tokens"] == 24000


def test_embedding_methods_forward_inputs_and_instruction(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager
    manager.embedder.embed_query.return_value = [0.1, 0.2]
    manager.embedder.embed_documents.return_value = [[0.3, 0.4]]

    query_vector = manager.embed_query("question")
    document_vectors = manager.embed_documents(["document"])

    assert query_vector == [0.1, 0.2]
    manager.embedder.embed_query.assert_called_once_with(
        "Instruct: Given a question, retrieve passages that answer the question.\n"
        "Query: question"
    )
    assert document_vectors == [[0.3, 0.4]]
    manager.embedder.embed_documents.assert_called_once_with(["document"])


def test_embed_query_accepts_custom_instruction(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager

    manager.embed_query("query", instruction="custom instruction")

    manager.embedder.embed_query.assert_called_once_with(
        "Instruct: custom instruction\nQuery: query"
    )


def test_rerank_documents_forwards_arguments(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager
    documents = [object(), object()]
    manager.reranker.rerank.return_value = documents[:1]

    result = manager.rerank_documents("query", documents, top_n=1)

    assert result == documents[:1]
    manager.reranker.rerank.assert_called_once_with(
        query="query", documents=documents, top_n=1
    )


def test_get_llm_caches_nested_default_arguments_and_respects_overrides(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, clients = initialized_manager

    assert manager.get_llm() is manager.llm
    custom_llm = manager.get_llm(temperature=0.25)

    assert manager.get_llm(temperature=0.25) is custom_llm
    assert custom_llm is not manager.llm
    assert clients["chat"].call_count == 2
    assert clients["chat"].call_args.kwargs["temperature"] == 0.25


def test_create_agent_uses_manager_llm_and_passes_options(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    expected_agent = SimpleNamespace(invoke=Mock(return_value={"messages": []}))
    build_agent = Mock(return_value=expected_agent)
    monkeypatch.setattr(model_manager_module, "build_agent", build_agent)
    tools = [object()]

    agent = manager.create_agent(tools=tools, system_prompt="Be helpful.")

    assert agent is expected_agent
    assert agent.ask("hello") == {"messages": []}
    expected_agent.invoke.assert_called_once_with(
        {"messages": [{"role": "user", "content": "hello"}]}
    )
    build_agent.assert_called_once_with(
        model=manager.llm,
        tools=tools,
        system_prompt="Be helpful.",
    )


def test_agent_ask_stream_includes_conversation_history(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    expected_agent = SimpleNamespace(invoke=Mock(), stream=Mock(return_value=iter(())))
    monkeypatch.setattr(model_manager_module, "build_agent", Mock(return_value=expected_agent))
    agent = manager.create_agent()
    history = [
        {"role": "user", "content": "What is the alert threshold?"},
        {"role": "assistant", "content": "It was discussed in the weekly review."},
    ]

    assert list(agent.ask_stream("Who discussed it?", history=history)) == []

    expected_agent.stream.assert_called_once_with(
        {
            "messages": [
                *history,
                {"role": "user", "content": "Who discussed it?"},
            ]
        },
        stream_mode=["messages", "updates"],
        version="v2",
    )


def test_agent_ask_stream_yields_parsed_message_and_update_events(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    stream_events = [
        {
            "type": "messages",
            "data": (
                AIMessageChunk(
                    content="Hello",
                    id="answer-1",
                    additional_kwargs={"reasoning_content": "Thinking"},
                ),
                {"langgraph_node": "model"},
            ),
        },
        {
            "type": "messages",
            "data": (
                AIMessageChunk(
                    content="",
                    id="call-1",
                    tool_call_chunks=[
                        {
                            "name": "search",
                            "args": '{"query":',
                            "id": "call-1",
                            "index": 0,
                            "type": "tool_call_chunk",
                        }
                    ],
                ),
                {"langgraph_node": "model"},
            ),
        },
        {
            "type": "updates",
            "data": {
                "tools": {
                    "messages": [
                        ToolMessage(
                            content="Found a document",
                            tool_call_id="call-1",
                            name="search",
                        )
                    ]
                }
            },
        },
    ]
    expected_agent = SimpleNamespace(
        invoke=Mock(), stream=Mock(return_value=iter(stream_events))
    )
    build_agent = Mock(return_value=expected_agent)
    monkeypatch.setattr(model_manager_module, "build_agent", build_agent)

    agent = manager.create_agent()

    events = list(agent.ask_stream("hello"))
    assert [event["event_type"] for event in events] == [
        "messages",
        "messages",
        "updates",
    ]
    assert [message["type"] for message in events[0]["messages"]] == [
        "reasoning",
        "answer",
    ]
    assert events[0]["messages"][0]["content"] == "Thinking"
    assert events[0]["messages"][1]["content"] == "Hello"
    assert events[1]["messages"][0]["type"] == "tool_call"
    assert events[2]["messages"][0]["type"] == "tool_result"
    assert events[2]["messages"][0]["content"] == "Found a document"
    expected_agent.stream.assert_called_once_with(
        {"messages": [{"role": "user", "content": "hello"}]},
        stream_mode=["messages", "updates"],
        version="v2",
    )


def test_get_backend_uses_read_only_credentials_and_caches(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    backend = object()
    neo4j_backend = Mock(return_value=backend)
    monkeypatch.setattr(model_manager_module, "Neo4jBackend", neo4j_backend)
    query_path = "/queries"

    first = manager.get_backend(query_path, "neo4j")
    second = manager.get_backend(query_path, "neo4j")

    assert first is second is backend
    neo4j_backend.assert_called_once_with(
        path=query_path,
        settings=manager.settings,
    )


def test_get_backend_supports_langchain_backend_and_cache(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    backend = object()
    langchain_backend = Mock(return_value=backend)
    monkeypatch.setattr(model_manager_module, "LangChainBackend", langchain_backend)

    assert manager.get_backend("/prompts", "langchain") is backend
    assert manager.get_backend("/prompts", "langchain") is backend
    langchain_backend.assert_called_once_with(path="/prompts")


def test_get_backend_rejects_writable_or_unknown_backends(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager

    with pytest.raises(ValueError, match="Only read-only mode"):
        manager.get_backend("/queries", "neo4j", read_only=False)
    with pytest.raises(ValueError, match="Unsupported backend type: unknown"):
        manager.get_backend("/queries", "unknown")


def test_read_only_settings_are_used_by_manager(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager

    assert manager.neo4j_uri == "bolt://neo4j-read.test:7687"
    assert manager.neo4j_username == "read-user"
    assert manager.neo4j_password == "read-password"
    assert manager.neo4j_database == "read-db"


def test_health_checks_services_and_optional_backend(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    llm = SimpleNamespace(invoke=Mock(return_value=SimpleNamespace(content="OK")))
    get_llm = Mock(return_value=llm)
    embed_query = Mock(return_value=[0.1, 0.2])
    monkeypatch.setattr(manager, "get_llm", get_llm)
    monkeypatch.setattr(manager, "embed_query", embed_query)
    backend_health = Mock()
    backend = SimpleNamespace(health=backend_health)

    result = manager.health(backend)

    assert result == {
        "status": "healthy",
        "checks": {
            "llm": {"status": "ok"},
            "embedder": {"status": "ok"},
            "reranker": {"status": "ok"},
            "backend": {"status": "ok"},
        },
    }
    get_llm.assert_called_once()
    llm.invoke.assert_called_once_with("Reply with OK.")
    embed_query.assert_called_once_with("health check")
    manager.reranker.health.assert_called_once_with()
    backend_health.assert_called_once_with()


def test_health_reports_failures_without_skipping_other_checks(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, _ = initialized_manager
    monkeypatch.setattr(
        manager,
        "get_llm",
        Mock(return_value=SimpleNamespace(invoke=Mock(return_value=SimpleNamespace(content="")))),
    )
    embed_query = Mock(side_effect=ConnectionError)
    monkeypatch.setattr(manager, "embed_query", embed_query)
    manager.reranker.health.side_effect = TimeoutError

    result = manager.health(backend=object())

    assert result == {
        "status": "unhealthy",
        "checks": {
            "llm": {"status": "error", "error": "RuntimeError"},
            "embedder": {"status": "error", "error": "ConnectionError"},
            "reranker": {"status": "error", "error": "TimeoutError"},
            "backend": {"status": "error", "error": "TypeError"},
        },
    }
    embed_query.assert_called_once_with("health check")
    manager.reranker.health.assert_called_once_with()


def test_parse_output_accumulates_stream_and_clear_resets_it(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager

    first = manager.parse_output(AIMessageChunk(content="hello ", id="run-1"))
    second = manager.parse_llm_output(AIMessageChunk(content="world", id="run-1"))

    assert first is not None and second is not None
    assert second["full_messages"][0]["content"] == "hello world"
    manager.clear_parser()
    assert manager.parser.full_messages == []


