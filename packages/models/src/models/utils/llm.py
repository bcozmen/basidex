from typing import Any

from langchain_core.messages import AIMessage, AIMessageChunk

from .scheme import ParsedMessage, ParsedOutput


def parse_llm_output(response: AIMessage | AIMessageChunk) -> ParsedOutput:
    """
    Unified parser for AIMessage and AIMessageChunk.

    Returns:
        {
            "messages": list[ParsedMessage],
            "is_streaming": bool,
            "token_usage": dict
        }
    """

    token_usage = _get_token_usage(response)

    is_streaming = isinstance(response, AIMessageChunk)
    return {
        "messages": _parse_llm_messages(response),
        "is_streaming": is_streaming,
        "token_usage": token_usage,
    }


def _get_token_usage(response: AIMessage | AIMessageChunk) -> dict[str, Any]:
    """
    Extract token usage from an AIMessage or AIMessageChunk.
    """

    usage = getattr(response, "usage_metadata", None) or {}

    input_tokens = usage.get("input_tokens", 0)
    output_tokens = usage.get("output_tokens", 0)
    total_tokens = usage.get(
        "total_tokens",
        input_tokens + output_tokens
    )

    output_details = usage.get("output_token_details") or {}

    thinking_tokens = None
    for key in ("reasoning", "reasoning_tokens"):
        if key in output_details and output_details[key] is not None:
            thinking_tokens = output_details[key]
            break

    # This subtraction is only an estimate: providers may classify output
    # tokens differently, so do not infer answer tokens without this metadata.
    answer_tokens = (
        max(0, output_tokens - thinking_tokens)
        if thinking_tokens is not None
        else None
    )

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "thinking_tokens": thinking_tokens,
        "answer_tokens": answer_tokens,
    }


def _get_content_messages(
    response: AIMessage | AIMessageChunk,
) -> list[ParsedMessage] | None:
    """Convert normalized LangChain text/reasoning blocks in their original order."""
    try:
        blocks = response.content_blocks
    except (AttributeError, NotImplementedError, TypeError):
        return None

    if not blocks:
        return None

    messages: list[ParsedMessage] = []

    for block in blocks:
        if not isinstance(block, dict):
            continue

        if block.get("type") == "reasoning":
            reasoning = block.get("reasoning")
            if isinstance(reasoning, str):
                messages.append({"type": "reasoning", "content": reasoning})
        elif block.get("type") == "text":
            text = block.get("text")
            if isinstance(text, str):
                messages.append({"type": "answer", "content": text})

    if not messages:
        return None

    return messages


def _parse_llm_messages(response: AIMessage | AIMessageChunk) -> list[ParsedMessage]:
    messages = _get_content_messages(response) or []
    additional_kwargs = getattr(response, "additional_kwargs", {}) or {}
    reasoning = (
        additional_kwargs.get("reasoning_content")
        or additional_kwargs.get("reasoning")
        or getattr(response, "reasoning_content", None)
    )
    if (
        isinstance(reasoning, str)
        and reasoning
        and not any(message["type"] == "reasoning" for message in messages)
    ):
        messages.insert(0, {"type": "reasoning", "content": reasoning})

    if not any(message["type"] == "answer" for message in messages):
        content = response.content
        if isinstance(content, str) and content:
            messages.append({"type": "answer", "content": content})
        elif isinstance(content, list):
            for block in content:
                if isinstance(block, str) and block:
                    messages.append({"type": "answer", "content": block})
                elif isinstance(block, dict):
                    if block.get("type") == "reasoning" and isinstance(
                        block.get("reasoning"), str
                    ) and not any(
                        message["type"] == "reasoning" for message in messages
                    ):
                        messages.append(
                            {"type": "reasoning", "content": block["reasoning"]}
                        )
                    elif block.get("type") == "text" and isinstance(
                        block.get("text"), str
                    ):
                        messages.append(
                            {"type": "answer", "content": block["text"]}
                        )

    if isinstance(response, AIMessageChunk):
        for call in response.tool_call_chunks:
            messages.append(
                {
                    "type": "tool_call",
                    "content": call.get("args"),
                    "id": call.get("id"),
                    "name": call.get("name"),
                    "index": call.get("index"),
                }
            )
    else:
        for call in response.tool_calls:
            messages.append(
                {
                    "type": "tool_call",
                    "content": call.get("args"),
                    "id": call.get("id"),
                    "name": call.get("name"),
                }
            )

    return messages
