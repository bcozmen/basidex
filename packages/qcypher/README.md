# qcypher

`qcypher` is Basidex's query-loading and graph-access library. It keeps Cypher and prompt templates in files, loads them by name, and provides backends for Neo4j execution and LangChain prompt construction.

## Features

- Discover `.cypher`, `.prompt`, and `.chat` files under a configured query directory and address them by dotted path, such as `search.vector`.
- Replace validated query identifiers from an explicit mapping and pass ordinary Cypher values as query parameters.
- Execute named Cypher through `Neo4jBackend` and normalize Neo4j records for downstream use.
- Load text and chat templates with `LangChainBackend`.
- Run a read-only safety check using `BaseBackend.execute_safe()`; configure Neo4j with restricted read-only credentials for retrieval workloads.

The library is a backend component, not a database setup or ingestion tool. Index creation and the document schema expected by the RAG example are described in [that example's README](../../examples/rag_agent/README.md).

## Run the examples

The default example only loads and formats queries and prompts, so it does not need a database:

```sh
uv run --package qcypher python packages/qcypher/examples/example.py
```

To also execute its named Cypher query, pass `--execute-cypher` and set `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE`. Use a least-privilege read-only account.

## Development

```sh
uv run pytest packages/qcypher
```

See [examples/README.md](examples/README.md) for the example overview and [the query registry](src/qcypher/registry/registry.py) for how query files are discovered and named.
