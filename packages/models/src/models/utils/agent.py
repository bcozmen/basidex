from collections.abc import Mapping
from typing import Any

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from .llm import parse_llm_output
from .scheme import ParsedMessage, ParsedOutput, ParsedStreamEvent


def parse_agent_output(result: Mapping[str, Any]) -> ParsedOutput:
    """Normalize an agent's invoke state into ordered message events."""
    source_messages = result.get("messages") or []
    messages: list[ParsedMessage] = []
    final_message = next(
        (
            message
            for message in reversed(source_messages)
            if isinstance(message, AIMessage) and not message.tool_calls
        ),
        None,
    )

    for message in source_messages:
        messages.extend(_parse_agent_message(message))

    token_usage = (
        parse_llm_output(final_message)["token_usage"]
        if final_message is not None
        else {}
    )
    return {
        "messages": messages,
        "is_streaming": False,
        "token_usage": token_usage,
    }


def parse_agent_stream_chunk(
    event: Mapping[str, Any],
) -> ParsedStreamEvent | None:
    """Parse a LangGraph v2 event from ``stream_mode=['messages', 'updates']``.

    Message events preserve incremental text and tool-call argument fragments.
    Update events expose completed AI and tool messages, including tool results.
    """
    event_type = event.get("type")
    if event_type == "messages":
        data = event.get("data")
        if not isinstance(data, (tuple, list)) or len(data) != 2:
            return None

        token, metadata = data
        if not isinstance(token, AIMessageChunk):
            return None

        parsed = parse_llm_output(token)
        metadata = metadata if isinstance(metadata, Mapping) else {}
        return {
            "event_type": "messages",
            "node": metadata.get("langgraph_node"),
            "message_id": token.id,
            "messages": [
                {**message, "message_id": token.id}
                for message in parsed["messages"]
            ],
            "is_streaming": True,
            "token_usage": parsed["token_usage"],
        }

    if event_type == "updates":
        data = event.get("data")
        if not isinstance(data, Mapping):
            return None

        message_events: list[ParsedMessage] = []
        token_usage = {}
        for node, update in data.items():
            if not isinstance(update, Mapping):
                continue
            for message in update.get("messages") or []:
                parsed_messages = _parse_agent_message(message)
                for parsed_message in parsed_messages:
                    message_events.append(
                        {**parsed_message, "node": node}
                    )
                if isinstance(message, AIMessage):
                    token_usage = parse_llm_output(message)["token_usage"]

        if not message_events:
            return None

        return {
            "event_type": "updates",
            "node": None,
            "message_id": None,
            "is_streaming": False,
            "token_usage": token_usage,
            "messages": message_events,
        }

    return None


def _parse_agent_message(message: Any) -> list[ParsedMessage]:
    if isinstance(message, SystemMessage):
        return [{"type": "system", "content": message.content, "id": message.id}]

    if isinstance(message, HumanMessage):
        return [{"type": "user", "content": message.content, "id": message.id}]

    if isinstance(message, AIMessage):
        parsed = parse_llm_output(message)
        return [
            {**part, "message_id": message.id}
            for part in parsed["messages"]
        ]

    if isinstance(message, ToolMessage):
        return [_serialize_tool_result(message)]

    return []


def _serialize_tool_result(message: ToolMessage) -> ParsedMessage:
    return {
        "type": "tool_result",
        "content": message.content,
        "tool_call_id": message.tool_call_id,
        "name": message.name,
        "status": message.status,
        "id": message.id,
    }
