import os
import json
from collections.abc import Sequence
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent as build_agent
from langchain_openai import OpenAIEmbeddings
from qcypher import LangChainBackend, Neo4jBackend

from .utils import Parser, get_model_name, Reranker
from .utils.reasoning_chat_openai import ReasoningChatOpenAI as ChatOpenAI

class ModelManager:
    """
    A class to manage and load models.
    """

    LLM_DEFAULT_ARGUMENTS = {
        "temperature": 1.0,
        "max_tokens": 60000,
        "stream_usage": True,
        "extra_body": {
            "chat_template_kwargs": {
                "reasoning_effort": "high",
                "preserve_thinking": True,
            }
        },
    }
    THINKING_PATTERN = r"<think>(.*?)</think>"

    def __init__(self, env_file: str | None = ".env.dev"):
        load_dotenv(env_file, override=False)

        self._backend_cache = {}
        self._llm_cache = {}
        self.parser = Parser()

        self.llm_url = os.environ["LLM_URL"]
        self.embedding_url = os.environ["EMBEDDING_URL"]
        self.reranker_url = os.environ["RERANKER_URL"]

        self.neo4j_uri = os.environ["NEO4J_URI"]
        self.neo4j_username = os.environ["NEO4J_USERNAME"]
        self.neo4j_password = os.environ["NEO4J_PASSWORD"]
        self.neo4j_database = os.environ["NEO4J_DATABASE"]

        self.neo4j_ro_uri = os.environ.get("NEO4J_RO_URI", self.neo4j_uri)
        self.neo4j_ro_username = os.environ.get("NEO4J_RO_USERNAME", self.neo4j_username)
        self.neo4j_ro_password = os.environ.get("NEO4J_RO_PASSWORD", self.neo4j_password)
        self.neo4j_ro_database = os.environ.get("NEO4J_RO_DATABASE", self.neo4j_database)

        self.llm = self.get_new_llm()
        self.embedding = self._create_embedding_model()
        self.reranker = Reranker(url=self.reranker_url, model=get_model_name(self.reranker_url))
    # ======================= RERANKING METHODS ==========================
    def rerank_documents(self, query: str, documents, top_n: int = 10):
        return self.reranker.rerank(query=query, documents=documents, top_n=top_n)
    # ====================== EMBEDDING METHODS ==========================
    def _create_embedding_model(self) -> OpenAIEmbeddings:
        return OpenAIEmbeddings(
            model=get_model_name(self.embedding_url),
            base_url=self.embedding_url,
            api_key="EMPTY",
        )

    def embed_query(self, query: str,
                        instruction: str = "Given a question, retrieve passages that answer the question.",
                    ) -> list[float]:
        query_with_instruction = f"Instruct: {instruction}\nQuery: {query}"
        return self.embedding.embed_query(query_with_instruction)

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        return self.embedding.embed_documents(documents)

    # ====================== LLM METHODS ==========================
    def get_new_llm(self, **kwargs) -> ChatOpenAI:
        args = {
            "api_key": os.environ.get("OPENAI_API_KEY", "EMPTY"),
            **self.LLM_DEFAULT_ARGUMENTS,
            **kwargs,
        }

        cache_key = json.dumps(args, sort_keys=True, default=repr)
        if cache_key in self._llm_cache:
            return self._llm_cache[cache_key]
        llm = ChatOpenAI(
            model=get_model_name(self.llm_url),
            base_url=self.llm_url,
            **args,
        )
        self._llm_cache[cache_key] = llm
        return llm

    def create_agent(self, tools: Sequence[Any] | None = None, **agent_kwargs: Any) -> Any:
        """Create a LangChain graph agent with an ``ask(question)`` shortcut."""
        agent = build_agent(model=self.llm, tools=tools, **agent_kwargs)

        def ask(question: str) -> Any:
            return agent.invoke(
                {"messages": [{"role": "user", "content": question}]}
            )

        setattr(agent, "ask", ask)
        return agent

    def parse_output(self, output: Any) -> dict[str, Any] | None:
        """Parse LLM/agent output and accumulate streaming messages."""
        return self.parser.parse(output)

    def parse_llm_output(self, response: Any) -> dict[str, Any] | None:
        """Compatibility wrapper around the unified stateful parser."""
        return self.parse_output(response)

    def clear_parser(self) -> None:
        """Reset the parser's accumulated streaming state."""
        self.parser.clear()

    # ====================== BACKEND METHODS ==========================
    def get_backend(self, queries_path: str, backend_type: str, read_only: bool = True):
        cache_key = (queries_path, backend_type, read_only)
        if not read_only:
            raise ValueError("Only read-only mode can be used for this service")
        # Return cached backend if available
        if cache_key in self._backend_cache:
            return self._backend_cache[cache_key]

        # Create new backend
        if backend_type == "langchain":
            backend = LangChainBackend(path=queries_path)
        elif backend_type == "neo4j":
            backend_args = {
                "uri": self.neo4j_ro_uri,
                "username": self.neo4j_ro_username,
                "password": self.neo4j_ro_password,
                "database": self.neo4j_ro_database,
            }
            backend = Neo4jBackend(
                path=queries_path,
                **backend_args,
            )
        else:
            raise ValueError(f"Unsupported backend type: {backend_type}")

        # Cache and return backend
        self._backend_cache[cache_key] = backend

        return backend
