# Clerk

Clerk is planned as Basidex's document-ingestion entry point. It will parse common files (PDF, Office, images, HTML, and structured data), normalize their content, and add graph-ready documents to Neo4j over time. Source permissions and provenance must be preserved for later authorization.

**Status:** not implemented. The current CLI only prints a greeting; it does not accept or process files. The [Docuflow prototype](../../packages/docuflow/README.md) explores parsing.

Run the scaffold from the workspace root with `uv run --package clerk clerk`. See the [workspace overview](../../README.md).
