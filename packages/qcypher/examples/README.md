# qcypher examples

From the workspace root, run the examples with:

```sh
uv run --package qcypher python packages/qcypher/examples/example.py
```

This demonstrates loading parameterized Cypher, replacing an identifier, and
formatting both `.chat` and `.prompt` files through `LangChainBackend`. These
examples run without a database. To execute the Cypher example, use
`--execute-cypher` and set `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`,
`NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE` to a read-only Neo4j account.