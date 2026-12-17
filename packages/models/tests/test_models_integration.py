from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from qcypher.backends.neo4j_backend import neo4j_backend as neo4j_module
from tools.search.search_tools import SearchTools

from models.model_manager import ModelManager
from models.utils import Parser


QUERY_ROOT = Path(__file__).parents[2] / "qcypher" / "src" / "qcypher" / "queries"
DOCUMENT = {
    "id": "offline-doc",
    "body": "Offline integration fixture.",
    "date": "2026-12-17",
    "file_name": "offline.txt",
    "subject": "Offline integration",
}


class FakeSummary:
    gql_status_objects: list[Any] = []


class FakeResult:
    def data(self) -> list[dict[str, Any]]:
        return [{"node": DOCUMENT.copy()}]

    def consume(self) -> FakeSummary:
        return FakeSummary()

    def single(self) -> dict[str, str]:
        return {"access": "read-only"}


class FakeSession:
    def __init__(self, driver: FakeDriver, database: str | None) -> None:
        self.driver = driver
        self.database = database

    def __enter__(self) -> FakeSession:
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def run(self, query: str, **params: Any) -> FakeResult:
        self.driver.calls.append((self.database, query, params))
        return FakeResult()


class FakeDriver:
    def __init__(self) -> None:
        self.calls: list[tuple[str | None, str, dict[str, Any]]] = []
        self.connectivity_verified = False

    def verify_connectivity(self) -> None:
        self.connectivity_verified = True

    def session(self, *, database: str | None = None) -> FakeSession:
        return FakeSession(self, database)

    def close(self) -> None:
        return None


class ToolCapableFakeModel(GenericFakeChatModel):
    def bind_tools(self, tools: list[Any], **kwargs: Any) -> ToolCapableFakeModel:
        return self


def test_model_manager_qcypher_tools_and_agent_work_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    driver = FakeDriver()
    monkeypatch.setattr(
        neo4j_module.GraphDatabase,
        "driver",
        staticmethod(lambda uri, auth: driver),
    )

    fake_model = ToolCapableFakeModel(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "search_sample_document",
                            "args": {},
                            "id": "tool-call-1",
                            "type": "tool_call",
                        }
                    ],
                ),
                AIMessage(content="Found offline-doc."),
            ]
        )
    )
    manager = ModelManager.__new__(ModelManager)
    manager.llm = fake_model
    manager._backend_cache = {}
    manager.neo4j_ro_uri = "bolt://fake-neo4j"
    manager.neo4j_ro_username = "readonly"
    manager.neo4j_ro_password = "secret"
    manager.neo4j_ro_database = "test"
    manager.parser = Parser()

    backend = manager.get_backend(str(QUERY_ROOT), "neo4j")
    assert backend._is_read_only is True
    assert driver.connectivity_verified is True
    search_tools = SearchTools(
        backend=backend,
        embedder=object(),
        reranker=object(),
    )

    @tool
    def search_sample_document() -> str:
        """Find the fixed offline test document."""
        results = search_tools.query_search(
            "\\RETURN {id: 'offline-doc', body: 'Offline integration fixture.', "
            "date: '2026-12-17', file_name: 'offline.txt', "
            "subject: 'Offline integration'} AS node"
        )
        return results["data"][0]["id"]

    agent = manager.create_agent(
        tools=[search_sample_document],
        system_prompt="Always call search_sample_document before answering.",
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Find the test document."}]}
    )
    parsed = manager.parse_output(result)

    assert parsed is not None
    message_types = [message["type"] for message in parsed["messages"]]
    assert message_types == ["user", "tool_call", "tool_result", "answer"]
    tool_result = parsed["messages"][2]
    assert tool_result["name"] == "search_sample_document"
    assert tool_result["content"] == "offline-doc"
    assert parsed["messages"][3]["content"] == "Found offline-doc."
    assert any("RETURN {id: 'offline-doc'" in query for _, query, _ in driver.calls)
