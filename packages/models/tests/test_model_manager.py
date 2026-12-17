from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from langchain_core.messages import AIMessageChunk

from models import model_manager as model_manager_module
from models.model_manager import ModelManager


@pytest.fixture
def manager_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    values = {
        "LLM_URL": "http://llm.test/v1",
        "EMBEDDING_URL": "http://embedding.test/v1",
        "RERANKER_URL": "http://reranker.test",
        "NEO4J_URI": "bolt://neo4j-write.test:7687",
        "NEO4J_USERNAME": "write-user",
        "NEO4J_PASSWORD": "write-password",
        "NEO4J_DATABASE": "write-db",
        "NEO4J_RO_URI": "bolt://neo4j-read.test:7687",
        "NEO4J_RO_USERNAME": "read-user",
        "NEO4J_RO_PASSWORD": "read-password",
        "NEO4J_RO_DATABASE": "read-db",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)


@pytest.fixture
def initialized_manager(
    monkeypatch: pytest.MonkeyPatch,
    manager_environment: None,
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
        "load_dotenv": Mock(),
        "get_model_name": Mock(side_effect=lambda url: f"model-for-{url}"),
    }
    monkeypatch.setattr(model_manager_module, "ChatOpenAI", clients["chat"])
    monkeypatch.setattr(model_manager_module, "OpenAIEmbeddings", clients["embedding"])
    monkeypatch.setattr(model_manager_module, "Reranker", clients["reranker"])
    monkeypatch.setattr(model_manager_module, "load_dotenv", clients["load_dotenv"])
    monkeypatch.setattr(model_manager_module, "get_model_name", clients["get_model_name"])

    return ModelManager("test.env"), clients


def test_init_loads_env_and_constructs_clients_without_network(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, clients = initialized_manager

    clients["load_dotenv"].assert_called_once_with("test.env", override=False)
    assert manager.llm is clients["chat_models"][0]
    assert manager.embedding is clients["embedding"].return_value
    assert manager.reranker is clients["reranker"].return_value
    assert manager.neo4j_ro_uri == "bolt://neo4j-read.test:7687"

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


def test_embedding_methods_forward_inputs_and_instruction(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager
    manager.embedding.embed_query.return_value = [0.1, 0.2]
    manager.embedding.embed_documents.return_value = [[0.3, 0.4]]

    query_vector = manager.embed_query("question")
    document_vectors = manager.embed_documents(["document"])

    assert query_vector == [0.1, 0.2]
    manager.embedding.embed_query.assert_called_once_with(
        "Instruct: Given a question, retrieve passages that answer the question.\n"
        "Query: question"
    )
    assert document_vectors == [[0.3, 0.4]]
    manager.embedding.embed_documents.assert_called_once_with(["document"])


def test_embed_query_accepts_custom_instruction(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, _ = initialized_manager

    manager.embed_query("query", instruction="custom instruction")

    manager.embedding.embed_query.assert_called_once_with(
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


def test_get_new_llm_caches_nested_default_arguments_and_respects_overrides(
    initialized_manager: tuple[ModelManager, dict[str, Any]],
) -> None:
    manager, clients = initialized_manager

    assert manager.get_new_llm() is manager.llm
    custom_llm = manager.get_new_llm(temperature=0.25)

    assert manager.get_new_llm(temperature=0.25) is custom_llm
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
        uri="bolt://neo4j-read.test:7687",
        username="read-user",
        password="read-password",
        database="read-db",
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


def test_read_only_environment_defaults_to_primary_neo4j_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    values = {
        "LLM_URL": "http://llm.test/v1",
        "EMBEDDING_URL": "http://embedding.test/v1",
        "RERANKER_URL": "http://reranker.test",
        "NEO4J_URI": "bolt://neo4j.test:7687",
        "NEO4J_USERNAME": "neo4j-user",
        "NEO4J_PASSWORD": "neo4j-password",
        "NEO4J_DATABASE": "neo4j-db",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    for key in (
        "NEO4J_RO_URI",
        "NEO4J_RO_USERNAME",
        "NEO4J_RO_PASSWORD",
        "NEO4J_RO_DATABASE",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(model_manager_module, "load_dotenv", Mock())
    monkeypatch.setattr(model_manager_module, "get_model_name", Mock(return_value="model"))
    monkeypatch.setattr(model_manager_module, "ChatOpenAI", Mock(return_value=object()))
    monkeypatch.setattr(model_manager_module, "OpenAIEmbeddings", Mock(return_value=object()))
    monkeypatch.setattr(model_manager_module, "Reranker", Mock(return_value=object()))

    manager = ModelManager("test.env")

    assert manager.neo4j_ro_uri == manager.neo4j_uri
    assert manager.neo4j_ro_username == manager.neo4j_username
    assert manager.neo4j_ro_password == manager.neo4j_password
    assert manager.neo4j_ro_database == manager.neo4j_database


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


