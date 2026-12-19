TOKEN_LIMIT_ERROR_MARKERS = (
    "context length",
    "context window",
    "available context size",
    "exceeds the available context",
    "context_length_exceeded",
    "too many tokens",
    "token limit",
    "token_limit",
    "max_tokens",
    "prompt is too long",
    "reduce the length",
)


def is_token_limit_error(error: Exception) -> bool:
    """Return whether an LLM/provider exception indicates a context/token cap."""
    error_text = f"{type(error).__name__}: {error}".lower()
    return any(marker in error_text for marker in TOKEN_LIMIT_ERROR_MARKERS)
