# Docuflow

Docuflow is the early document-parsing area of Basidex. Its long-term purpose is to turn heterogeneous files into a consistent, canonical representation that Clerk can store in the knowledge graph.

## Current status

Parsing and ingestion are still under development. The current `parser.py` is an exploratory parser for email/calendar-style text, based on the CorporateBench-style data described in the source. It is not a general PDF, office-document, image, or structured-data ingestion pipeline, and it is not yet integrated with Clerk. The prototype currently imports document types from `clerk.model`, which is not part of the current Clerk scaffold, so it is not a standalone runnable API yet.

The planned ingestion direction is to combine document-layout extraction (for example, Docling), OCR and table/formula recognition when needed, and vision-language models for image understanding, then normalize the results for graph storage and embedding.

## Development

From the workspace root, install the workspace and run the test suite:

```sh
uv sync --all-packages --locked
uv run pytest
```

There is no supported Docuflow command or stable public parser API yet. See [Clerk](../../apps/clerk/README.md) for the planned ingestion workflow.
