# Archivist

Archivist is planned as Basidex's offline graph-enrichment app. It will process bulk documents and later additions, extract facts and relationships, and update Neo4j for Librarian to query. Derived facts must retain source provenance and access restrictions.

**Status:** not implemented. The current CLI only prints a greeting and does not connect to Neo4j. Run it from the workspace root with `uv run --package archivist archivist`.

See the [workspace overview](../../README.md) and the [Models](../../packages/models/README.md), [Tools](../../packages/tools/README.md), and [qcypher](../../packages/qcypher/README.md) libraries.
