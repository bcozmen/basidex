# Archivist

Archivist is planned as Basidex's offline knowledge-base processing and enrichment app. It will take an initial Neo4j graph, use the model and retrieval components to identify and extract useful information, and write an enriched graph for Librarian to query.

## Planned workflow

1. Process a bulk document collection after initial ingestion.
2. Enrich graph records with extracted facts and relationships.
3. Process later additions so the knowledge base can improve over time.

The offline enrichment workflow is **not implemented yet**. The current `archivist` command is only a packaging scaffold and prints a greeting; it does not connect to Neo4j or modify data.

## Development

From the workspace root:

```sh
uv sync --all-packages --locked
uv run --package archivist archivist
```

The app entry point is in `src/archivist/__init__.py`. The reusable model, search, and Neo4j components are documented in [Models](../../packages/models/README.md), [Tools](../../packages/tools/README.md), and [qcypher](../../packages/qcypher/README.md).
