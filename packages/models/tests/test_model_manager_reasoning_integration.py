from typing import Any
from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessageChunk

from models import model_manager as model_manager_module
from models.model_manager import ModelManager
from models.utils.reasoning_chat_openai import ReasoningChatOpenAI


def make_test_settings() -> SimpleNamespace:
    return SimpleNamespace(
        llm_url="http://llm.test/v1",
        embedding_url="http://embedding.test/v1",
        reranker_url="http://reranker.test",
        openai_api_key="EMPTY",
        neo4j_uri="bolt://neo4j.test:7687",
        neo4j_username="neo4j",
        neo4j_password="password",
        neo4j_database="neo4j",
    )


def test_model_manager_preserves_reasoning_for_invoke_and_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        model_manager_module, "get_model_name", lambda _url: "test-model"
    )
    monkeypatch.setattr(
        model_manager_module, "OpenAIEmbeddings", lambda **_kwargs: object()
    )
    monkeypatch.setattr(model_manager_module, "Reranker", lambda **_kwargs: object())

    manager = ModelManager(make_test_settings())
    assert isinstance(manager.llm, ReasoningChatOpenAI)

    raw_response: dict[str, Any] = {
        "id": "completion-1",
        "object": "chat.completion",
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": "The answer is 42.",
                    "reasoning_content": "provider reasoning",
                },
            }
        ],
    }
    invoke_result = manager.llm._create_chat_result(raw_response)
    invoke_parsed = manager.parse_output(invoke_result.generations[0].message)

    assert invoke_parsed is not None
    assert [message["type"] for message in invoke_parsed["messages"]] == [
        "reasoning",
        "answer",
    ]
    assert invoke_parsed["messages"][0]["content"] == "provider reasoning"
    assert invoke_parsed["messages"][1]["content"] == "The answer is 42."

    manager.clear_parser()
    stream_result = manager.llm._convert_chunk_to_generation_chunk(
        {
            "choices": [
                {
                    "index": 0,
                    "finish_reason": None,
                    "delta": {
                        "role": "assistant",
                        "content": "The answer is 42.",
                        "reasoning_content": "provider reasoning",
                    },
                }
            ]
        },
        AIMessageChunk,
        None,
    )
    assert stream_result is not None

    stream_parsed = manager.parse_output(stream_result.message)

    assert stream_parsed is not None
    assert [message["type"] for message in stream_parsed["messages"]] == [
        "reasoning",
        "answer",
    ]
    assert stream_parsed["full_messages"] == stream_parsed["messages"]


def test_model_manager_handles_reasoning_disabled_for_invoke_and_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        model_manager_module, "get_model_name", lambda _url: "test-model"
    )
    monkeypatch.setattr(
        model_manager_module, "OpenAIEmbeddings", lambda **_kwargs: object()
    )
    monkeypatch.setattr(model_manager_module, "Reranker", lambda **_kwargs: object())

    manager = ModelManager(make_test_settings())
    reasoning_off = {
        "chat_template_kwargs": {
            "reasoning_effort": "off",
            "enable_thinking": False,
            "preserve_thinking": False,
        }
    }
    llm = manager.get_llm(extra_body=reasoning_off)
    manager.llm = llm
    assert llm.extra_body == reasoning_off

    raw_response: dict[str, Any] = {
        "id": "completion-no-reasoning",
        "object": "chat.completion",
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": "The answer is 42.",
                },
            }
        ],
    }
    invoke_result = manager.llm._create_chat_result(raw_response)
    invoke_parsed = manager.parse_output(invoke_result.generations[0].message)

    assert invoke_parsed is not None
    assert [message["type"] for message in invoke_parsed["messages"]] == ["answer"]
    assert invoke_parsed["messages"][0]["content"] == "The answer is 42."

    manager.clear_parser()
    stream_result = manager.llm._convert_chunk_to_generation_chunk(
        {
            "choices": [
                {
                    "index": 0,
                    "finish_reason": None,
                    "delta": {"role": "assistant", "content": "The answer is 42."},
                }
            ]
        },
        AIMessageChunk,
        None,
    )
    assert stream_result is not None

    stream_parsed = manager.parse_output(stream_result.message)

    assert stream_parsed is not None
    assert [message["type"] for message in stream_parsed["messages"]] == ["answer"]
    assert stream_parsed["messages"][0]["content"] == "The answer is 42."
