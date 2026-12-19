"""Run a ModelManager agent with Neo4j-backed retrieval tools."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool
from qcypher import LangChainBackend, Neo4jBackend
from tools.search.search_tools import SearchTools

from .common import create_manager, print_visible_output


QUERY_ROOT = Path(__file__).parent / "queries"


def main() -> None:
    manager = create_manager()
    neo4j_backend = manager.get_backend(str(QUERY_ROOT), "neo4j")
    prompt_backend = manager.get_backend(str(QUERY_ROOT), "langchain")

    try:
        assert isinstance(neo4j_backend, Neo4jBackend)
        assert isinstance(prompt_backend, LangChainBackend)

        system_prompt_template = prompt_backend.execute("rag_system")
        assert isinstance(system_prompt_template, PromptTemplate)
        system_prompt = system_prompt_template.format()

        search = SearchTools(
            backend=neo4j_backend,
            model_manager=manager,
            max_results=5,
        )

        @tool
        def vector_search(query: str, top_k: int = 5) -> str:
            """Find semantically similar knowledge-base documents."""
            return json.dumps(
                search.vector_search(query, top_k=top_k),
                ensure_ascii=False,
                default=str,
            )

        @tool
        def full_text_search(query: str, top_k: int = 5) -> str:
            """Find knowledge-base documents matching exact words and phrases."""
            return json.dumps(
                search.full_text_search(query, top_k=top_k),
                ensure_ascii=False,
                default=str,
            )

        @tool
        def hybrid_search(query: str, top_k: int = 5) -> str:
            """Combine semantic and full-text search, then rerank the results."""
            return json.dumps(
                search.hybrid_search(query, top_k=top_k),
                ensure_ascii=False,
                default=str,
            )

        @tool
        def query_search(query: str) -> str:
            """Run a read-only Cypher query prefixed with a backslash."""
            return json.dumps(
                search.query_search(query),
                ensure_ascii=False,
                default=str,
            )

        agent = manager.create_agent(
            tools=[vector_search, full_text_search, hybrid_search, query_search],
            system_prompt=system_prompt,
        )
        questions = [
            "What does our knowledge base say about hybrid search?",
            "How does vector search find relevant documents?",
        ]
        for question in questions:
            print(f"\n=== Question: {question} ===")
            result = agent.ask(question)
            print_visible_output(manager, result)
    finally:
        neo4j_backend.close()


if __name__ == "__main__":
    main()