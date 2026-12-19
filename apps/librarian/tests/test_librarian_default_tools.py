import json

from librarian.services.default_tools import build_default_langchain_tools
from librarian.services.errors import is_token_limit_error
from librarian.services.research_budget import research_budget
from librarian.services import librarian as librarian_service


def test_librarian_default_tools_are_registered_with_operation_schemas() -> None:
    tools = build_default_langchain_tools()
    assert [item.name for item in tools] == [
        "math_operations",
        "data_operations",
        "date_operations",
        "text_operations",
        "validation_operations",
    ]
    assert all("operation" in item.args for item in tools)
    math_tool = tools[0]
    assert json.loads(math_tool.invoke({"operation": "calculate", "expression": "6 * 7"})) == 42
    assert "restricted arithmetic parser" in tools[0].description


def test_context_overflow_error_is_classified_as_token_limit() -> None:
    error = RuntimeError(
        "Error code: 400 - request (136240 tokens) exceeds the available "
        "context size (65536 tokens), try increasing it"
    )

    assert is_token_limit_error(error)
    assert not is_token_limit_error(RuntimeError("upstream service unavailable"))


def test_default_utility_calls_do_not_consume_research_budget() -> None:
    tools = {item.name: item for item in build_default_langchain_tools()}
    with research_budget(1) as budget:
        assert json.loads(tools["math_operations"].invoke({"operation": "sum", "values": [1, 2]})) == 3
        assert json.loads(tools["text_operations"].invoke({"operation": "count", "text": "one two", "mode": "words"})) == {"count": 2}
        assert budget.calls == 0


def test_librarian_registers_default_tools_with_its_agent(monkeypatch) -> None:
    class FakeBackend:
        def execute(self, *_args, **_kwargs):
            return "system prompt"

    class FakeModelManager:
        registered_tools = []

        def __init__(self, _settings, **llm_arguments):
            self.llm_arguments = llm_arguments

        def get_backend(self, *_args):
            return FakeBackend()

        def health(self, _backend):
            return {"status": "healthy", "checks": {}}

        def create_agent(self, tools, system_prompt):
            self.registered_tools = tools
            return object()

    monkeypatch.setattr(librarian_service, "ModelManager", FakeModelManager)
    settings = type("Settings", (), {"llm_arguments": {"max_tokens": 24000}})()
    instance = librarian_service.Librarian(settings=settings)

    assert instance.model_manager.llm_arguments == {"max_tokens": 24000}
    names = [item.name for item in instance.model_manager.registered_tools]
    assert names == [
        "vector_search",
        "full_text_search",
        "hybrid_search",
        "query_search",
        "math_operations",
        "data_operations",
        "date_operations",
        "text_operations",
        "validation_operations",
    ]