# RAG agent example

Runnable composition of `ModelManager`, `SearchTools`, and qcypher. It demonstrates an agent using vector, full-text, and hybrid search; it is a script with sample questions, not a chat app.

## Setup

Configure `.env.dev` at the workspace root (or set `BASIDEX_ENV_FILE`) with `LLM_URL`, `EMBEDDING_URL`, `RERANKER_URL`, `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, and `NEO4J_DATABASE`. Optional `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE` select read-only credentials.

Neo4j must already have `Document` nodes, a `document_embeddings` vector index, and a `document_fulltext` full-text index. Expected properties include `body`, `date`, `file_name`, `subject`, `raw_text`, and `embedding`; this repo does not provision them.

**Security:** the example has no authentication or per-user authorization. It can read all data visible to its Neo4j identity. Use private, non-sensitive test data only; read-only credentials do not enforce user-level access.

## Run

From the workspace root:

```sh
uv run --group examples python -m examples.rag_agent.llm_example
uv run --group examples python -m examples.rag_agent.embedding_example
uv run --group examples python -m examples.rag_agent.agent_example
```

The first two call model services; the agent example also requires Neo4j. See [Librarian](../../apps/librarian/README.md) for status and [the workspace README](../../README.md) for the roadmap.