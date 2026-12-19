from pathlib import Path

import qcypher
from langchain.tools import tool
import json
from neo4j.exceptions import CypherSyntaxError, Neo4jError

from models import ModelManager
from tools import SearchTools
from .default_tools import build_default_langchain_tools
from .research_budget import claim_research_call, stream_with_research_budget

PROMPT_QUERY_ROOT = Path(__file__).parent / "queries"
CYPHER_QUERY_ROOT = Path(qcypher.__file__).resolve().parent / "queries"
MAX_RESEARCH_QUERIES = 10


def _research_limit_result() -> str:
    return json.dumps(
        {
            "status": "limit_reached",
            "message": (
                "The 10-call research limit for this question has been reached. "
                "Answer now using the evidence already gathered and state any limitations."
            ),
        }
    )

class Librarian:
    def __init__(self, settings):
        self.settings = settings
        self.model_manager = ModelManager(settings, **settings.llm_arguments)
        self.neo4j_ro_backend = self.model_manager.get_backend(
            str(CYPHER_QUERY_ROOT), "neo4j"
        )
        self.prompt_backend = self.model_manager.get_backend(
            str(PROMPT_QUERY_ROOT), "langchain"
        )
        health = self.model_manager.health(self.neo4j_ro_backend)
        while health["status"] != "healthy":
            sleep(1)
            health = self.model_manager.health(self.neo4j_ro_backend)
        if health["status"] != "healthy":
            raise RuntimeError(f"Librarian dependencies are unhealthy: {health['checks']}")

        self.system_prompt_template = self.prompt_backend.execute("librarian")
        #self.system_prompt = self.system_prompt_template.format()

        self.search = SearchTools(
            backend=self.neo4j_ro_backend,
            model_manager=self.model_manager,
            max_results=5,
        )

        @tool
        def vector_search(query: str, top_k: int = 5) -> str:
            """Find documents by semantic similarity to the user's question.

            Prefer this for paraphrases, concepts, themes, and questions whose
            answers may use different wording from the query. It searches
            embedded :Document nodes, so it is not reliable for exact
            identifiers, exhaustive lists, or graph relationships. Some
            documents, including Calendar documents, may not have embeddings.
            Candidates are diversified and reranked before returning up to 5
            documents. Each result includes id, file_name, subject, date, body,
            and a retrieval score when available.

            Args:
                query: A natural-language question or concise semantic query.
                top_k: Number of final documents to return; defaults to 5 and
                    is capped at 5 in this application.
            """
            if not claim_research_call():
                return _research_limit_result()
            return json.dumps(self.search.vector_search(query, top_k=top_k), ensure_ascii=False, default=str)

        @tool
        def full_text_search(query: str, top_k: int = 5) -> str:
            """Find indexed documents containing matching words and phrases.

            Prefer this for exact names, phrases, identifiers, subject terms,
            and distinctive keywords. Fuzzy matching is supported by appending
            ~ to a term (for example Micheal~); ~1 requests a tighter edit
            distance. This is lexical matching, not semantic similarity; use
            vector_search for conceptual questions. Results are ordered by the
            full-text index and include id, file_name, subject, date, body, and
            a retrieval score when available. Up to 5 documents are returned.

            Args:
                query: Search terms or a phrase for the configured full-text
                    index.
                top_k: Number of documents to return; defaults to 5 and is
                    capped at 5 in this application.
            """
            if not claim_research_call():
                return _research_limit_result()
            return json.dumps(self.search.full_text_search(query, top_k=top_k), ensure_ascii=False, default=str)

        @tool
        def hybrid_search(query: str, top_k: int = 5) -> str:
            """Combine semantic and lexical retrieval for document search.

            Use when both the exact wording and conceptual meaning may help,
            or when neither vector_search nor full_text_search alone is likely
            to find all relevant documents. It fuses candidates from both
            indexes and reranks the combined set. It is not a graph query or a
            guarantee of exhaustive coverage. Each result includes id,
            file_name, subject, date, body, and a retrieval score when
            available. Up to 5 documents are returned.

            Args:
                query: A natural-language question or concise description of
                    the information to retrieve.
                top_k: Number of final documents to return; defaults to 5 and
                    is capped at 5 in this application.
            """
            if not claim_research_call():
                return _research_limit_result()
            return json.dumps(self.search.hybrid_search(query, top_k=top_k), ensure_ascii=False, default=str)

        @tool
        def query_search(query: str, top_k: int = 10) -> str:
            """Query graph structure with a read-only Cypher statement.

            Use for people, departments, teams, document types, relationships,
            filters, rosters, counts, and aggregations. The configured Neo4j
            database must be read-only. Bind variables in MATCH or OPTIONAL
            MATCH before RETURN; do not introduce new, unbound patterns in a
            RETURN expression. Use labels(node) for labels, type(rel) for the
            relationship type, CONTAINS for substring matching, and
            date('YYYY-MM-DD') when comparing Document.date. Return only the
            fields needed. Embedding and raw_text are forbidden: they are
            stripped from returned graph objects, and queries that explicitly
            access them are rejected. For graph
            visualization, return bound node and relationship values directly;
            for counts or tabular answers, return clearly named scalar fields.
            The default result limit is 10 rows and this tool returns at most
            100 rows. For paging, the valid RETURN clause order is ORDER BY,
            then SKIP, then LIMIT (for example ORDER BY name SKIP 100 LIMIT
            100). Results preserve arbitrary Cypher columns and normalize Neo4j
            nodes, relationships, and paths for display. Cypher errors are
            returned as structured tool results so a syntax error can be
            corrected without terminating the response stream.

            Args:
                query: One read-only Cypher query, such as MATCH/WHERE/RETURN.
                top_k: Maximum number of returned rows; defaults to 10 and is
                    capped at 100.
            """
            if not claim_research_call():
                return _research_limit_result()
            try:
                result = self.search.query_search(query, top_k=top_k)
            except (Neo4jError, ValueError) as error:
                result = {
                    "status": "error",
                    "error_type": type(error).__name__,
                    "error_code": getattr(error, "code", None),
                    "message": str(error),
                    "retryable": isinstance(error, CypherSyntaxError),
                }
            return json.dumps(result, ensure_ascii=False, default=str)

        self.agent = self.model_manager.create_agent(
            tools=[
                vector_search,
                full_text_search,
                hybrid_search,
                query_search,
                *build_default_langchain_tools(),
            ],
            system_prompt=self.system_prompt_template.format(),
        )
    def ask(self, question: str, history: list[dict[str, str]] | None = None):
        return stream_with_research_budget(
            self.agent.ask_stream(question, history=history),
            max_calls=MAX_RESEARCH_QUERIES,
        )
