"""Bounded, literal text normalization, counting, extraction, and comparison."""

from typing import Any

_MAX_TEXT_LENGTH = 100_000


def _text(value: str | None, name: str = "text") -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    if len(value) > _MAX_TEXT_LENGTH:
        raise ValueError("text inputs must not exceed 100000 characters")
    return value


def _bounded_output(value: str) -> str:
    if len(value) > _MAX_TEXT_LENGTH:
        raise ValueError("text operation output must not exceed 100000 characters")
    return value


def text_operations(
    operation: str,
    text: str | None = None,
    other: str | None = None,
    mode: str | None = None,
    old: str | None = None,
    new: str = "",
    start: int | None = None,
    end: int | None = None,
    separator: str | None = None,
    parts: list[str] | None = None,
) -> Any:
    """Dispatch safe text operations using literal matching, never arbitrary regex."""
    if operation == "join":
        if parts is None or not all(isinstance(part, str) for part in parts):
            raise ValueError("parts must be a list of strings for join")
        joiner = separator or ""
        output_length = sum(map(len, parts)) + len(joiner) * max(0, len(parts) - 1)
        if output_length > _MAX_TEXT_LENGTH:
            raise ValueError("text operation output must not exceed 100000 characters")
        return joiner.join(parts)
    text = _text(text)
    if operation == "normalize":
        if mode == "lower":
            return _bounded_output(text.lower())
        if mode == "upper":
            return _bounded_output(text.upper())
        if mode == "trim":
            return _bounded_output(text.strip())
        if mode == "collapse_whitespace":
            return _bounded_output(" ".join(text.split()))
        raise ValueError("normalize mode must be lower, upper, trim, or collapse_whitespace")
    if operation == "count":
        if mode == "characters":
            return {"count": len(text)}
        if mode == "words":
            return {"count": len(text.split())}
        if mode == "lines":
            return {"count": len(text.splitlines())}
        raise ValueError("count mode must be characters, words, or lines")
    if operation == "compare":
        other = _text(other, "other")
        if mode == "exact":
            return text == other
        if mode == "case_insensitive":
            return text.casefold() == other.casefold()
        if mode == "contains":
            return other in text
        if mode == "starts_with":
            return text.startswith(other)
        if mode == "ends_with":
            return text.endswith(other)
        raise ValueError("compare mode must be exact, case_insensitive, contains, starts_with, or ends_with")
    if operation == "replace":
        if old is None or old == "":
            raise ValueError("old must be a non-empty literal string for replace")
        output_length = len(text) + text.count(old) * (len(new) - len(old))
        if output_length > _MAX_TEXT_LENGTH:
            raise ValueError("text operation output must not exceed 100000 characters")
        return text.replace(old, new)
    if operation == "split":
        return text.split(separator)
    if operation == "extract":
        if start is None:
            raise ValueError("start is required for extract; end is optional")
        return text[start:end]
    raise ValueError(f"unsupported text operation: {operation}")
