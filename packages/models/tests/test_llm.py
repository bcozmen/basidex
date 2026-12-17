from langchain_core.messages import AIMessage, AIMessageChunk

from models.utils import parse_llm_output


class NormalizedMessage(AIMessage):
    @property
    def content_blocks(self):
        return [
            {"type": "reasoning", "reasoning": "check sources"},
            {"type": "text", "text": "The answer is 42."},
        ]


class NormalizedChunk(AIMessageChunk):
    @property
    def content_blocks(self):
        return [
            {"type": "text", "text": "partial answer"},
            {"type": "reasoning", "reasoning": "partial reasoning"},
        ]


def test_parse_llm_output_returns_ordered_reasoning_and_answer_messages():
    parsed = parse_llm_output(NormalizedMessage(content="raw"))

    assert parsed["messages"] == [
        {"type": "reasoning", "content": "check sources"},
        {"type": "answer", "content": "The answer is 42."},
    ]
    assert parsed["is_streaming"] is False
    assert "token_usage" in parsed


def test_parse_llm_output_preserves_stream_chunk_order():
    parsed = parse_llm_output(NormalizedChunk(content="raw"))

    assert parsed["messages"] == [
        {"type": "answer", "content": "partial answer"},
        {"type": "reasoning", "content": "partial reasoning"},
    ]
    assert parsed["is_streaming"] is True


def test_parse_llm_output_falls_back_to_provider_reasoning_metadata():
    message = AIMessage(
        content="Visible answer.",
        additional_kwargs={"reasoning_content": "provider reasoning"},
    )

    parsed = parse_llm_output(message)

    assert parsed["messages"] == [
        {"type": "reasoning", "content": "provider reasoning"},
        {"type": "answer", "content": "Visible answer."},
    ]


def test_parse_llm_output_normalizes_tool_call_chunks():
    chunk = AIMessageChunk(
        content="",
        tool_call_chunks=[
            {
                "name": "lookup_weather",
                "args": '{"city":',
                "id": "call-1",
                "index": 0,
                "type": "tool_call_chunk",
            }
        ],
    )

    parsed = parse_llm_output(chunk)

    assert parsed["messages"] == [
        {
            "type": "tool_call",
            "content": '{"city":',
            "id": "call-1",
            "name": "lookup_weather",
            "index": 0,
        }
    ]
