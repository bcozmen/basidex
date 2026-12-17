from collections.abc import Mapping
from copy import deepcopy
from typing import Any

from langchain_core.messages import AIMessage, AIMessageChunk

from .llm import parse_llm_output
from .scheme import ParsedMessage


class Parser:
    """Normalize LLM and agent output and accumulate streamed messages."""

    def __init__(self) -> None:
        self._full_messages: list[ParsedMessage] = []
        self._message_positions: dict[tuple[Any, ...], int] = {}
        self._anonymous_message_id = 0

    @property
    def full_messages(self) -> list[ParsedMessage]:
        """A copy of all messages accumulated from streaming output."""
        return deepcopy(self._full_messages)

    def parse(self, output: Any) -> dict[str, Any] | None:
        """Parse an LLM message, agent result, or LangGraph v2 stream event.

        Streaming results include both the current ``messages`` delta and a
        ``full_messages`` snapshot accumulated by this Parser instance.
        """
        if isinstance(output, (AIMessage, AIMessageChunk)):
            parsed = parse_llm_output(output)
            if not parsed["is_streaming"]:
                return parsed

            messages = [
                {**message, "message_id": output.id}
                for message in parsed["messages"]
            ]
            return self._record_stream(
                {**parsed, "messages": messages},
                append=True,
            )

        if isinstance(output, Mapping):
            if "type" in output and "data" in output:
                from .agent import parse_agent_stream_chunk

                parsed_event = parse_agent_stream_chunk(output)
                if parsed_event is None:
                    return None
                return self._record_stream(
                    parsed_event,
                    append=parsed_event["is_streaming"],
                )

            if "messages" in output:
                from .agent import parse_agent_output

                return parse_agent_output(output)

        raise TypeError(
            "Parser.parse() expects an AIMessage/AIMessageChunk, an agent result, "
            "or a LangGraph v2 stream event"
        )

    def clear(self) -> None:
        """Forget all accumulated stream messages."""
        self._full_messages.clear()
        self._message_positions.clear()
        self._anonymous_message_id = 0

    def reset(self) -> None:
        """Alias for clear()."""
        self.clear()

    def _record_stream(
        self,
        parsed: dict[str, Any],
        *,
        append: bool,
    ) -> dict[str, Any]:
        messages = parsed.get("messages", [])
        event_message_id = parsed.get("message_id")
        if event_message_id is None and append:
            if self._anonymous_message_id == 0:
                self._anonymous_message_id = 1
            event_message_id = f"anonymous-{self._anonymous_message_id}"

        for message in messages:
            if event_message_id is not None and message.get("message_id") is None:
                message["message_id"] = event_message_id
            self._merge_message(message, append=append)

        result = dict(parsed)
        result["messages"] = messages
        result["full_messages"] = self.full_messages
        return result

    def _merge_message(self, message: ParsedMessage, *, append: bool) -> None:
        message_id = message.get("message_id") or message.get("id")
        kind = message["type"]
        if kind == "tool_call":
            identities = [message.get("id"), message.get("index")]
        elif kind == "tool_result":
            identities = [message.get("tool_call_id"), message.get("id")]
        else:
            identities = [None]

        keys = [
            (message_id, kind, identity)
            for identity in identities
            if identity is not None
        ] or [(message_id, kind, None)]
        existing_index = next(
            (self._message_positions[key] for key in keys if key in self._message_positions),
            None,
        )
        if existing_index is None:
            existing_index = len(self._full_messages)
            self._full_messages.append(dict(message))
            for key in keys:
                self._message_positions[key] = existing_index
            return
        for key in keys:
            self._message_positions[key] = existing_index

        existing = self._full_messages[existing_index]
        if append:
            for field in ("content", "name"):
                old_value = existing.get(field)
                new_value = message.get(field)
                if isinstance(old_value, str) and isinstance(new_value, str):
                    existing[field] = old_value + new_value
                elif new_value is not None and old_value is None:
                    existing[field] = new_value
            for field, value in message.items():
                if field not in {"content", "name"} and value is not None:
                    existing[field] = value
        else:
            self._full_messages[existing_index] = dict(message)
