from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate

from qcypher.backends.langchain_backend.langchain_backend import LangChainBackend


QUERY_ROOT = Path(__file__).parent / "queries"


@pytest.fixture
def backend() -> LangChainBackend:
    return LangChainBackend(str(QUERY_ROOT))


def test_prompt_file_builds_prompt_template(backend: LangChainBackend) -> None:
    prompt = backend.execute("summarize")

    assert isinstance(prompt, PromptTemplate)
    assert prompt.input_variables == ["text"]
    assert prompt.format(text="A short story") == "Summarize this text: A short story\n"


def test_prompt_identifiers_return_replaced_source(backend: LangChainBackend) -> None:
    source = backend.execute("summarize", identifiers={"text": "injected text"})

    assert source == "Summarize this text: injected text\n"


def test_chat_file_builds_messages_with_placeholder(backend: LangChainBackend) -> None:
    prompt = backend.execute("conversation")

    assert isinstance(prompt, ChatPromptTemplate)
    assert prompt.input_variables == ["history", "text"]
    messages = prompt.format_messages(history=[("ai", "Earlier answer")], text="Hello")

    assert [type(message) for message in messages] == [SystemMessage, AIMessage, HumanMessage]
    assert [message.content for message in messages] == [
        "You are a concise assistant.",
        "Earlier answer",
        "Hello",
    ]


def test_chat_identifiers_return_replaced_source(backend: LangChainBackend) -> None:
    source = backend.execute("conversation", identifiers={"text": "Hi there"})

    assert "\\human\nHi there" in source
    assert "\\placeholder{history}" in source


def test_langchain_backend_is_read_only(backend: LangChainBackend) -> None:
    assert backend._is_read_only is True


def test_chat_without_message_markers_raises(backend: LangChainBackend) -> None:
    with pytest.raises(ValueError, match="No message markers found"):
        backend.execute("no_markers")


def test_chat_with_text_before_first_message_raises(backend: LangChainBackend) -> None:
    with pytest.raises(ValueError, match="Text found outside a message"):
        backend.execute("outside_text")


def test_unknown_prompt_raises_with_registry_error(backend: LangChainBackend) -> None:
    with pytest.raises(ValueError, match="Query 'missing' not found"):
        backend.execute("missing")
