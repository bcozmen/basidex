from typing import Any, Literal, NotRequired, TypedDict


class ParsedMessage(TypedDict):
    """Normalized message/event shared by direct LLM and agent parsers."""

    type: Literal[
        "reasoning",
        "answer",
        "tool_call",
        "tool_result",
        "system",
        "user",
    ]
    content: Any
    id: NotRequired[str | None]
    name: NotRequired[str | None]
    tool_call_id: NotRequired[str | None]
    status: NotRequired[str | None]
    index: NotRequired[int | None]
    message_id: NotRequired[str | None]
    node: NotRequired[str | None]


class ParsedOutput(TypedDict):
    """Common envelope returned by direct LLM and agent output parsers."""

    messages: list[ParsedMessage]
    is_streaming: bool
    token_usage: dict[str, Any]
    context_window_tokens: NotRequired[int]
    full_messages: NotRequired[list[ParsedMessage]]


class ParsedStreamEvent(TypedDict):
    """One structured event emitted from a streamed agent run."""

    event_type: Literal["messages", "updates"]
    node: str | None
    message_id: str | None
    messages: list[ParsedMessage]
    is_streaming: bool
    token_usage: dict[str, Any]
    full_messages: NotRequired[list[ParsedMessage]]
