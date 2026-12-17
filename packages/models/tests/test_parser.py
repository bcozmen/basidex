from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage

from models.utils import Parser


def test_parser_accumulates_streamed_text_by_message_id():
    parser = Parser()

    first = parser.parse(AIMessageChunk(content="Hello ", id="message-1"))
    second = parser.parse(AIMessageChunk(content="world!", id="message-1"))

    assert first is not None
    assert second is not None
    assert second["messages"] == [
        {
            "type": "answer",
            "content": "world!",
            "message_id": "message-1",
        }
    ]
    assert second["full_messages"] == [
        {
            "type": "answer",
            "content": "Hello world!",
            "message_id": "message-1",
        }
    ]


def test_parser_merges_tool_call_fragments_and_final_update():
    parser = Parser()
    parser.parse(
        AIMessageChunk(
            content="",
            id="assistant-1",
            tool_call_chunks=[
                {
                    "name": "lookup_weather",
                    "args": '{"ci',
                    "id": "call-1",
                    "index": 0,
                    "type": "tool_call_chunk",
                }
            ],
        )
    )
    parser.parse(
        AIMessageChunk(
            content="",
            id="assistant-1",
            tool_call_chunks=[
                {
                    "name": None,
                    "args": 'ty":"Berlin"}',
                    "id": None,
                    "index": 0,
                    "type": "tool_call_chunk",
                }
            ],
        )
    )

    parsed = parser.parse(
        {
            "type": "updates",
            "data": {
                "model": {
                    "messages": [
                        AIMessage(
                            content="",
                            id="assistant-1",
                            tool_calls=[
                                {
                                    "name": "lookup_weather",
                                    "args": {"city": "Berlin"},
                                    "id": "call-1",
                                    "type": "tool_call",
                                }
                            ],
                        )
                    ]
                }
            },
        }
    )

    assert parsed is not None
    tool_calls = [
        message for message in parsed["full_messages"]
        if message["type"] == "tool_call"
    ]
    assert tool_calls == [
        {
            "type": "tool_call",
            "content": {"city": "Berlin"},
            "id": "call-1",
            "name": "lookup_weather",
            "message_id": "assistant-1",
            "node": "model",
        }
    ]


def test_parser_handles_tool_results_and_agent_invoke_outputs():
    parser = Parser()
    parsed = parser.parse(
        {
            "messages": [
                AIMessage(content="Done.", id="assistant-1"),
                ToolMessage(
                    content="tool output",
                    tool_call_id="call-1",
                    name="lookup_weather",
                ),
            ]
        }
    )

    assert parsed is not None
    assert parsed["messages"][0]["type"] == "answer"
    assert parsed["messages"][1]["type"] == "tool_result"
    assert parsed["messages"][1]["content"] == "tool output"
    assert "full_messages" not in parsed


def test_parser_clear_resets_accumulated_messages():
    parser = Parser()
    parser.parse(AIMessageChunk(content="old", id="message-1"))
    parser.clear()

    parsed = parser.parse(AIMessageChunk(content="new", id="message-2"))

    assert parsed is not None
    assert parsed["full_messages"] == [
        {"type": "answer", "content": "new", "message_id": "message-2"}
    ]


def test_parser_groups_chunks_without_provider_message_ids():
    parser = Parser()
    parser.parse(AIMessageChunk(content="first ", id=None))

    parsed = parser.parse(AIMessageChunk(content="second", id=None))

    assert parsed is not None
    assert parsed["full_messages"] == [
        {
            "type": "answer",
            "content": "first second",
            "message_id": "anonymous-1",
        }
    ]


def test_parser_ignores_unrelated_langgraph_events():
    assert Parser().parse({"type": "custom", "data": {}}) is None
