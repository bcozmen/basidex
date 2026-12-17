# Models

Shared model utilities for Librarian and Archivist: OpenAI-compatible chat and embeddings, reranking, LangChain agent construction, and model-output parsing.

`ModelManager` loads `.env.dev` by default; set `BASIDEX_ENV_FILE` to use another file. It requires `LLM_URL`, `EMBEDDING_URL`, `RERANKER_URL`, and `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` at initialization. The Neo4j settings are required even for model-only examples. Optional `NEO4J_RO_*` variables configure a separate read-only backend.

Run the service-backed example from the workspace root:

```sh
uv run --package models python packages/models/examples/example.py
```

See [RAG agent setup](../../examples/rag_agent/README.md) for a complete example and [tests](../../packages/models/tests/) for package checks.
