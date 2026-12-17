# qcypher examples

Run the example from the workspace root:

```sh
uv run --package qcypher python packages/qcypher/examples/example.py
```

Without extra options, it demonstrates loading a named Cypher query, replacing a label identifier, and formatting `.chat` and `.prompt` templates. This mode does not connect to Neo4j.

To execute its example Cypher query, add `--execute-cypher` and configure `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE` for a read-only Neo4j account. See the [qcypher README](../README.md) for library behavior.