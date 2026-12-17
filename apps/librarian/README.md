# Librarian

Librarian is the planned user-facing RAG app. The reusable agent and vector, full-text, and hybrid retrieval components are demonstrated in the [RAG example](../../examples/rag_agent/README.md).

**Status:** the CLI is a greeting-only scaffold; there is no chat UI. Authentication and per-user authorization are also not implemented. Do not expose the current demo to multiple users or restricted documents. See the [authorization notes](../../README.md#authorization) in the workspace overview.

Run the current example from the workspace root with `uv run --group examples python -m examples.rag_agent.agent_example` after configuring its services. The eventual app is intended to show cited answers and inspectable evidence; graph exploration is under consideration.
