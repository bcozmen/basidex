# Librarian

Librarian is planned as Basidex's user-facing RAG application: users ask questions about their knowledge base and receive answers grounded in retrieved documents.

## Current capabilities and status

The building blocks are implemented in reusable packages and demonstrated by the [RAG agent example](../../examples/rag_agent/README.md): a LangChain agent, model and embedding access, reranking, and Neo4j-backed vector, full-text, and hybrid search. Additional operations—such as counting, calculations, and date utilities—are planned.

The `librarian` app itself is **not yet connected to this agent**. Its current CLI only prints a greeting, and there is no frontend. A future chat interface is intended to show answers with document citations, let users inspect agent activity and evidence, and support direct Cypher queries with graph visualization. Neo4j Bloom is one option being considered for graph exploration.

## Try the current agent example

Configure the required model service and Neo4j variables as described in the [RAG example setup](../../examples/rag_agent/README.md), then run from the workspace root:

```sh
uv run python -m examples.rag_agent.agent_example
```

This example currently runs a small set of predefined questions; it is not an interactive chat UI.

## Development

```sh
uv sync --all-packages --locked
uv run --package librarian librarian
```

The app entry point is in `src/librarian/__init__.py`. See the [workspace overview](../../README.md) for project status and architecture.
