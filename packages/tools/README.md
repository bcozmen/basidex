# Tools

The `tools` package contains retrieval tools and supporting document/result schemas for Basidex agents. Its current search implementation is designed to work with the `qcypher` Neo4j backend, an embedder, and a reranker.

## Search tools

`SearchTools` provides:

- **Vector search:** embed a query, retrieve candidates from the `Document` vector index, diversify with maximal marginal relevance (MMR), and rerank.
- **Full-text search:** retrieve matches from a Neo4j full-text index.
- **Hybrid search:** combine vector and full-text results with reciprocal rank fusion, then rerank.
- **Query search:** execute a supplied query through the configured backend and normalize the result. This method is not exposed by the current RAG agent example; do not pass untrusted Cypher to a database with write privileges.

The default maximum result count is 10 (the agent example sets it to 5). Vector and hybrid modes retrieve additional candidates before diversification/reranking. Result rows are normalized into typed document and result structures for serialization.

## Run the offline example

```sh
uv run --package tools python packages/tools/examples/example.py
```

The example uses deterministic in-memory backend, embedder, and reranker fixtures, so it does not need Neo4j or model services. It demonstrates vector, full-text, and hybrid search result handling.

## Development

```sh
uv run pytest packages/tools
```

See [RAG agent examples](../../examples/rag_agent/README.md) for a live composition with `models` and `qcypher`.
