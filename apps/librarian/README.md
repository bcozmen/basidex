# Librarian

Librarian is the planned user-facing RAG app. The reusable agent and vector, full-text, and hybrid retrieval components are demonstrated in the [RAG example](../../examples/rag_agent/README.md).

**Status:** the CLI is a greeting-only scaffold; there is no chat UI. Authentication and per-user authorization are also not implemented. Do not expose the current demo to multiple users or restricted documents. See the [authorization notes](../../README.md#authorization) in the workspace overview.

## Streaming API

Start the API from the workspace root after configuring `.env.dev` and starting the model and Neo4j services. Select the Librarian workspace package so uv uses its registered command. `librarian-api` reads `LIBRARIAN_API_PORT` from `.env.dev` (default: `8000`):

```sh
uv run --package librarian librarian-api
```

In another terminal, POST a JSON question. `curl -N` disables client-side buffering so Server-Sent Events appear as they arrive:

```sh
curl -N --fail-with-body http://127.0.0.1:8008/ask \
	-H 'Content-Type: application/json' \
	--data '{"question":"What does the knowledge base say about hybrid search?"}'
```

Each `data:` line contains a JSON `ParsedStreamEvent` with message deltas or completed updates. Message deltas can include `reasoning`, `answer`, and partial `tool_call` messages; update events include completed tool calls and `tool_result` messages. The event also includes `is_streaming`, `node`, `message_id`, `token_usage`, `context_window_tokens`, and the accumulated `full_messages` snapshot. Configure `LLM_MAX_TOKENS` (default: `60000`) for the generation cap passed to the model and `LLM_CONTEXT_WINDOW_TOKENS` (default: `65536`) for the model's total context window. Token-limit failures return a user-readable warning in the `message` field of an `error` event.

Authentication and per-user retrieval authorization are not implemented; keep this API private and use read-only Neo4j credentials.

Run the current example from the workspace root with `uv run --group examples python -m examples.rag_agent.agent_example` after configuring its services. The eventual app is intended to show cited answers and inspectable evidence; graph exploration is under consideration.
