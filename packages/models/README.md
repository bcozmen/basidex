# Models

The `models` package provides shared access to chat models, embeddings, reranking, agent construction, and structured parsing of model/agent output. It is a building block for Librarian and the future Archivist workflow, rather than a standalone end-user application.

## What it provides

- `ModelManager` configures OpenAI-compatible chat and embedding endpoints and a reranker endpoint.
- Query and document embedding helpers, including an instruction-prefixed query embedding.
- LangChain agent construction with an `ask(question)` shortcut.
- Output parsing helpers for model and agent messages.
- Cached, read-only backend access through the `qcypher` package.

## Configuration

`ModelManager` loads `.env.dev` by default without overriding variables already in the process environment. Set `BASIDEX_ENV_FILE` to select another dotenv file. The following variables are required when constructing the manager:

| Variable | Purpose |
| --- | --- |
| `LLM_URL` | OpenAI-compatible chat endpoint base URL |
| `EMBEDDING_URL` | OpenAI-compatible embeddings endpoint base URL |
| `RERANKER_URL` | Reranker service URL |
| `NEO4J_URI` | Neo4j connection URI |
| `NEO4J_USERNAME` | Neo4j username |
| `NEO4J_PASSWORD` | Neo4j password |
| `NEO4J_DATABASE` | Neo4j database name |

The Neo4j values are needed by `ModelManager` even if an example only calls the model or embedding methods. Separate read-only graph credentials can be supplied with `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE`; if omitted, the manager falls back to the regular Neo4j settings. `OPENAI_API_KEY` defaults to `EMPTY`, which is suitable for local OpenAI-compatible services that do not require a key.

## Run the example

From the workspace root, after configuring the environment:

```sh
uv run --package models python packages/models/examples/example.py
```

The example demonstrates a direct LLM call, query embedding, and an agent using a small local tool. It contacts configured model services.

## Development

```sh
uv run pytest packages/models
```

The main implementation is in [`src/models/model_manager.py`](src/models/model_manager.py). See [RAG agent examples](../../examples/rag_agent/README.md) for how this package is composed with search tools and Neo4j.
