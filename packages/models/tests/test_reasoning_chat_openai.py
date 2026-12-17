from langchain_core.messages import AIMessage, AIMessageChunk

from models.utils.llm import parse_llm_output
from models.utils.reasoning_chat_openai import ReasoningChatOpenAI


def _client() -> ReasoningChatOpenAI:
    return ReasoningChatOpenAI(model="test-model", api_key="EMPTY")


def test_chat_result_preserves_provider_reasoning_content() -> None:
    client = _client()
    response = {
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

    result = client._create_chat_result(response)
    message = result.generations[0].message

    assert isinstance(message, AIMessage)
    assert message.additional_kwargs["reasoning_content"] == "provider reasoning"
    assert parse_llm_output(message)["messages"] == [
        {"type": "reasoning", "content": "provider reasoning"},
        {"type": "answer", "content": "The answer is 42."},
    ]


def test_stream_chunk_preserves_provider_reasoning_delta() -> None:
    client = _client()
    generation = client._convert_chunk_to_generation_chunk(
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

    assert generation is not None
    message = generation.message
    assert isinstance(message, AIMessageChunk)
    assert message.additional_kwargs["reasoning_content"] == "provider reasoning"
    assert parse_llm_output(message)["messages"] == [
        {"type": "reasoning", "content": "provider reasoning"},
        {"type": "answer", "content": "The answer is 42."},
    ]