# RAG agent example

This is the current runnable demonstration of the Librarian RAG composition. It uses `ModelManager` for chat, embeddings, and reranking; `SearchTools` for retrieval; and qcypher's `Neo4jBackend` and `LangChainBackend` for graph queries and the system prompt. The example exposes vector, full-text, and hybrid search as agent tools and asks two sample questions. It is not yet an interactive app or frontend.

## Configure services and data

The `ModelManager` loads `.env.dev` from the workspace root by default. Set `BASIDEX_ENV_FILE` to use another dotenv file. Required variables are:

- `LLM_URL` — OpenAI-compatible chat endpoint base URL
- `EMBEDDING_URL` — OpenAI-compatible embeddings endpoint base URL
- `RERANKER_URL` — reranker service URL
- `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` — Neo4j connection settings

For retrieval, configure a restricted read-only identity with `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE`. If these are omitted, `ModelManager` falls back to the regular Neo4j values. Do not use write-privileged credentials for a user-facing read/query interface.

The Neo4j database must already contain the expected indexes: a vector index named `document_embeddings` and a full-text index named `document_fulltext`, both over `Document` nodes. Current query and result handling expects document properties including `body`, `date`, `file_name`, `subject`, `raw_text`, and `embedding`. Basidex does not yet create this graph or its indexes automatically.

## Run

From the workspace root:

```sh
uv run python -m examples.rag_agent.llm_example
uv run python -m examples.rag_agent.embedding_example
uv run python -m examples.rag_agent.agent_example
```

The LLM and embedding examples contact model services. The agent example also connects to Neo4j, prints parsed user-facing and tool events, and omits reasoning text. Query templates are stored under `queries/cypher`; the system prompt is in `queries/prompts/rag_system.prompt`.

## Current limitations

- Questions are hard-coded in the demo; there is no chat UI or persistent conversation interface.
- The example provides retrieval tools, but not the planned extra utilities (such as calculations/date operations), visual query history, or graph visualization.
- Documents and indexes must be provisioned separately. Clerk ingestion and Archivist enrichment are planned, not implemented.

See the [Librarian app README](../../apps/librarian/README.md) and [workspace overview](../../README.md) for the broader product plan and implementation status.