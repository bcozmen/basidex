# RAG agent examples

These examples use `ModelManager` for the configured chat model and embeddings,
`SearchTools` for retrieval, and qcypher's `Neo4jBackend` and
`LangChainBackend` for the Cypher queries and system prompt. LangChain's
`create_agent` accepts a string or `SystemMessage` as `system_prompt`, not a
`ChatPromptTemplate`, so the system instructions are loaded from
`queries/prompts/rag_system.prompt` and passed directly to agent creation. The
example then invokes the agent with two separate user questions. Search queries
are loaded from `queries/cypher`.

## Configure services

The root `.env.dev` file is loaded by default. Update its local service URLs
and Neo4j credentials as needed, or set `BASIDEX_ENV_FILE` to use another
dotenv file.

Use a Neo4j account restricted to read-only access. The database must have the
`Document` label, `document_embeddings` vector index, and
`document_fulltext` full-text index expected by the query files. Documents are
expected to expose `body`, `date`, `file_name`, `subject`, `raw_text`, and
`embedding` properties.

## Run

Run these commands from the workspace root:

```sh
uv run python -m examples.rag_agent.llm_example
uv run python -m examples.rag_agent.embedding_example
uv run python -m examples.rag_agent.agent_example
```

The first two examples contact the local model services. The agent example also
connects to Neo4j. It prints parsed user-facing/tool events and omits reasoning
text.