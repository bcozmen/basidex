# Tools

Retrieval tools for Basidex agents. `SearchTools` supports vector search (MMR-diversified and reranked), full-text search, hybrid search (reciprocal-rank fusion), and query-result normalization.

**Authorization is not implemented:** search has no user or policy context. Do not expose it to multiple users over restricted data. Future access filters must constrain each retrieval operation before results reach the agent; read the [workspace security notes](../../README.md#authorization).

Run the offline demo with `uv run --package tools python packages/tools/examples/example.py`. It uses in-memory fixtures and needs no Neo4j or model service. See the [RAG example](../../examples/rag_agent/README.md) for integration.
