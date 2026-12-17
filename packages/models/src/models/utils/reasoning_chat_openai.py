from collections.abc import Mapping
from typing import Any

from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_openai import ChatOpenAI


class ReasoningChatOpenAI(ChatOpenAI):
    """ChatOpenAI adapter that preserves provider reasoning fields.

    langchain-openai currently converts standard text/tool fields but drops the
    OpenAI-compatible ``reasoning_content`` extension used by local providers.
    Capture it before that conversion loses the field for both invoke and stream.
    """

    def _create_chat_result(
        self,
        response: dict[str, Any] | Any,
        generation_info: dict[str, Any] | None = None,
    ) -> ChatResult:
        result = super()._create_chat_result(response, generation_info)
        choices = _get_field(response, "choices") or []

        for generation, choice in zip(result.generations, choices):
            raw_message = _get_field(choice, "message")
            reasoning = _get_reasoning(raw_message)
            if reasoning and isinstance(generation.message, AIMessage):
                generation.message.additional_kwargs["reasoning_content"] = reasoning

        return result

    def _convert_chunk_to_generation_chunk(
        self,
        chunk: dict[str, Any],
        default_chunk_class: type[Any],
        base_generation_info: dict[str, Any] | None,
    ) -> ChatGenerationChunk | None:
        generation = super()._convert_chunk_to_generation_chunk(
            chunk, default_chunk_class, base_generation_info
        )
        if generation is None or not isinstance(generation.message, AIMessageChunk):
            return generation

        choices = chunk.get("choices") or chunk.get("chunk", {}).get("choices", [])
        if choices:
            reasoning = _get_reasoning(_get_field(choices[0], "delta"))
            if reasoning:
                generation.message.additional_kwargs["reasoning_content"] = reasoning

        return generation


def _get_field(value: Any, key: str) -> Any:
    if isinstance(value, Mapping):
        return value.get(key)
    return getattr(value, key, None)


def _get_reasoning(value: Any) -> str | None:
    for key in ("reasoning_content", "reasoning"):
        reasoning = _get_field(value, key)
        if isinstance(reasoning, str) and reasoning:
            return reasoning
    return None
