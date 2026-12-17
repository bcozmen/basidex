from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from models.utils import parse_agent_output, parse_agent_stream_chunk


def test_parse_agent_output_includes_final_answer_and_tool_history():
    messages = [
        SystemMessage(content="Use tools when needed."),
        HumanMessage(content="What is the weather in Berlin?"),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "lookup_weather",
                    "args": {"city": "Berlin"},
                    "id": "call-1",
                    "type": "tool_call",
                }
            ],
        ),
        ToolMessage(
            content="Berlin is sunny.",
            tool_call_id="call-1",
            name="lookup_weather",
        ),
        AIMessage(content="Berlin is sunny."),
    ]

    parsed = parse_agent_output({"messages": messages})

    assert parsed["is_streaming"] is False
    assert [message["type"] for message in parsed["messages"]] == [
        "system",
        "user",
        "tool_call",
        "tool_result",
        "answer",
    ]
    assert parsed["messages"][2] == {
        "type": "tool_call",
        "content": {"city": "Berlin"},
        "id": "call-1",
        "name": "lookup_weather",
        "message_id": messages[2].id,
    }
    assert parsed["messages"][3]["content"] == "Berlin is sunny."
    assert parsed["messages"][4]["content"] == "Berlin is sunny."


def test_parse_agent_stream_message_includes_answer_and_tool_call_chunks():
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

    parsed = parse_agent_stream_chunk(
        {
            "type": "messages",
            "data": (chunk, {"langgraph_node": "model"}),
        }
    )

    assert parsed is not None
    assert parsed["is_streaming"] is True
    assert parsed["node"] == "model"
    assert parsed["messages"] == [
        {
            "type": "tool_call",
            "content": '{"city":',
            "id": "call-1",
            "name": "lookup_weather",
            "index": 0,
            "message_id": chunk.id,
        }
    ]


def test_parse_agent_stream_updates_includes_tool_result():
    parsed = parse_agent_stream_chunk(
        {
            "type": "updates",
            "data": {
                "tools": {
                    "messages": [
                        ToolMessage(
                            content="Berlin is sunny.",
                            tool_call_id="call-1",
                            name="lookup_weather",
                        )
                    ]
                }
            },
        }
    )

    assert parsed is not None
    assert parsed["event_type"] == "updates"
    tool_result = parsed["messages"][0]
    assert tool_result["type"] == "tool_result"
    assert tool_result["content"] == "Berlin is sunny."
    assert tool_result["tool_call_id"] == "call-1"
    assert tool_result["name"] == "lookup_weather"
    assert tool_result["node"] == "tools"


def test_parse_agent_stream_ignores_non_message_events():
    assert parse_agent_stream_chunk({"type": "custom", "data": {}}) is None
