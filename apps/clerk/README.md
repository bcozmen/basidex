# Clerk

Clerk is planned as Basidex's document-ingestion entry point: add documents to a knowledge base now and continue adding them as the collection grows.

## Planned responsibilities

- Accept common document formats such as PDF, DOCX, XLSX, images, HTML, CSV, and JSON.
- Extract text, layout, tables, and formulas with document-parsing tools such as Docling, OCR when needed, and vision-language models for image understanding.
- Convert extracted content into a canonical representation, attach metadata and embeddings, and write graph-ready records to Neo4j.
- Support later uploads as additions to an existing knowledge base.

These ingestion features are **not implemented yet**. The current `clerk` command is only a packaging scaffold and prints a greeting; it does not accept or process files.

## Development

From the workspace root:

```sh
uv sync --all-packages --locked
uv run --package clerk clerk
```

The app entry point is in `src/clerk/__init__.py`. See [Docuflow](../../packages/docuflow/README.md) for the early parsing prototype and the [workspace overview](../../README.md) for Basidex's planned architecture.
