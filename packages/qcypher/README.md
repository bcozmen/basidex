# qcypher

Query utilities for Basidex: discovers named Cypher and prompt files, substitutes validated identifiers, executes queries through Neo4j, and builds LangChain prompts.

**Security:** read-only credentials restrict writes, not which records a user may read. qcypher does not implement per-user authorization; user-facing services must enforce access in server-controlled queries. See the [RAG example](../../examples/rag_agent/README.md).

Run `uv run --package qcypher python packages/qcypher/examples/example.py` from the workspace root to see query and prompt loading without Neo4j. Add `--execute-cypher` to connect with `NEO4J_RO_URI`, `NEO4J_RO_USERNAME`, `NEO4J_RO_PASSWORD`, and `NEO4J_RO_DATABASE`. More in [examples](examples/README.md).
