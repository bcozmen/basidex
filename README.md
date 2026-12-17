# Basidex

**An agentic, knowledge-graph RAG system for documents that keep changing.**

Basidex is designed to turn a growing collection of business documents into a searchable, richly connected knowledge base. A document-ingestion workflow will extract and normalize content, a background enrichment workflow will improve the graph over time, and a RAG agent will answer questions with evidence from that graph.

> **Project status:** active development. The RAG building blocks and runnable examples exist, but the end-user apps, ingestion pipeline, enrichment workflow, and chat UI are not implemented yet. This repository is not currently a ready-to-use document upload product.

## The idea

```mermaid
flowchart LR
    U[Documents, uploaded over time] --> C[Clerk · ingestion]
    C --> G[(Neo4j knowledge graph)]
    G --> A[Archivist · offline enrichment]
    A --> G
    G --> L[Librarian · RAG agent]
    L --> Q[Answers with document evidence]
    L --> V[Cypher and graph exploration · planned]
```

- **Clerk** is the planned ingestion entry point. It is intended to accept common office files, PDFs, images, HTML, and structured data; use Docling, OCR/table/formula extraction, and vision-language models as appropriate; produce a canonical representation; and store graph-ready, embedded content. Users should be able to add more documents later. The ingestion pipeline is not implemented yet.
- **Archivist** is the planned offline processing and enrichment app. It will use the RAG/model and graph tools to extract additional information from an initial database and later uploads, producing a richer graph. This workflow is not implemented yet.
- **Librarian** is the planned user-facing RAG app. The core agent, retrieval tools, model manager, and Neo4j/query components are available as libraries and examples. The `librarian` CLI itself is still a scaffold; there is no chat frontend yet. A future interface is intended to show answers with citations, make agent activity and evidence inspectable, and support Cypher queries with graph visualization.

## Repository map

| Project | Role | Current status |
| --- | --- | --- |
| [Clerk](apps/clerk/README.md) | Document ingestion app | Placeholder CLI; ingestion planned |
| [Archivist](apps/archivist/README.md) | Offline graph enrichment app | Placeholder CLI; workflow planned |
| [Librarian](apps/librarian/README.md) | User-facing RAG app | Placeholder CLI; agent example is runnable |
| [Docuflow](packages/docuflow/README.md) | Document parsing experiments | Early parser prototype |
| [Models](packages/models/README.md) | LLM, embedding, reranking, and agent setup | Reusable implementation |
| [Tools](packages/tools/README.md) | Search and retrieval tools | Reusable implementation |
| [qcypher](packages/qcypher/README.md) | Query registry and Neo4j/LangChain backends | Reusable implementation |
| [RAG agent example](examples/rag_agent/README.md) | Working example composition | Requires configured model services and Neo4j |

The repository is a [uv](https://docs.astral.sh/uv/) Python workspace. Each app and library is an independent project. The root [pyproject.toml](pyproject.toml) manages the workspace and shared development tools.

## Get started

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/).

From the repository root:

```sh
uv python install 3.12
uv sync --all-packages --locked
uv run pytest
```

This installs all workspace projects and development dependencies. To try the retrieval algorithms without external services or a database:

```sh
uv run --package tools python packages/tools/examples/example.py
```

To run the RAG agent example, first configure model endpoints and Neo4j in a dotenv file (the default path is `.env.dev`; alternatively set `BASIDEX_ENV_FILE`). The required variables are `LLM_URL`, `EMBEDDING_URL`, `RERANKER_URL`, `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, and `NEO4J_DATABASE`. The configured services must be reachable. For the agent's read-only graph access, use `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE` when separate read-only credentials are available.

The graph must already contain the expected `Document` data and Neo4j indexes (`document_embeddings` vector index and `document_fulltext` full-text index). See the [RAG example setup](examples/rag_agent/README.md) for the expected document properties and run commands.

## Run the examples

The RAG example can be run from the workspace root:

```sh
uv run python -m examples.rag_agent.embedding_example
uv run python -m examples.rag_agent.agent_example
```

The embedding example contacts the model services. The agent example additionally connects to Neo4j and demonstrates vector, full-text, and hybrid retrieval through an agent. The model, query, and search packages also include offline examples; see their READMEs for details.

The app commands are present for packaging smoke tests, but currently only print placeholder greetings:

```sh
uv run --package clerk clerk
uv run --package archivist archivist
uv run --package librarian librarian
```

## Development

```sh
uv run pytest                 # tests
uv build --all-packages       # build workspace distributions
uv run pre-commit run --all-files
```

CI runs tests and builds packages on Python 3.12, 3.13, and 3.14 on Linux; see the [workflow](.github/workflows/ci.yml). Workspace-wide mypy currently reports existing typing issues and duplicate example-module names, so it is not a CI gate yet. Keep dependency changes in the relevant project's `pyproject.toml` and update the committed [uv.lock](uv.lock) with uv. Do not edit the lockfile by hand.

## Documentation

- [Clerk](apps/clerk/README.md) · [Archivist](apps/archivist/README.md) · [Librarian](apps/librarian/README.md)
- [Docuflow](packages/docuflow/README.md) · [Models](packages/models/README.md) · [Tools](packages/tools/README.md) · [qcypher](packages/qcypher/README.md)
- [RAG agent example](examples/rag_agent/README.md)
