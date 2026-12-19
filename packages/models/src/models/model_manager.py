import json
from collections.abc import Iterator, Mapping, Sequence
from typing import Any, Protocol, cast

from langchain.agents import create_agent as build_agent
from langchain_openai import OpenAIEmbeddings
from qcypher import LangChainBackend, Neo4jBackend

from .utils import Parser, get_model_name, Reranker
from .utils.reasoning_chat_openai import ReasoningChatOpenAI as ChatOpenAI
from .utils.scheme import ParsedStreamEvent


class ModelSettings(Protocol):
    llm_url: str
    embedding_url: str
    reranker_url: str
    openai_api_key: str
    neo4j_uri: str
    neo4j_username: str
    neo4j_password: str
    neo4j_database: str


class ModelManager:
    """
    A class to manage and load models.
    """

    LLM_DEFAULT_ARGUMENTS = {
        "temperature": 1.0,
        "stream_usage": True,
        "extra_body": {
            "chat_template_kwargs": {
                "reasoning_effort": "high",
                "preserve_thinking": True,
            }
        },
    }
    THINKING_PATTERN = r"<think>(.*?)</think>"

    def __init__(self, settings: ModelSettings, **llm_arguments: Any):
        self.settings = settings
        self.llm_arguments = {**self.LLM_DEFAULT_ARGUMENTS, **llm_arguments}

        self._backend_cache = {}
        self._llm_cache = {}
        self.parser = Parser()

        self.llm_url = settings.llm_url
        self.embedder_url = settings.embedding_url
        self.reranker_url = settings.reranker_url

        self.neo4j_uri = settings.neo4j_uri
        self.neo4j_username = settings.neo4j_username
        self.neo4j_password = settings.neo4j_password
        self.neo4j_database = settings.neo4j_database

        self.llm = self.get_llm()
        self.embedder = self._create_embedding_model()
        self.reranker = Reranker(url=self.reranker_url, model=get_model_name(self.reranker_url))
    # ======================= RERANKING METHODS ==========================
    def rerank_documents(self, query: str, documents, top_n: int = 10):
        return self.reranker.rerank(query=query, documents=documents, top_n=top_n)
    # ====================== EMBEDDING METHODS ==========================
    def _create_embedding_model(self) -> OpenAIEmbeddings:
        return OpenAIEmbeddings(
            model=get_model_name(self.embedder_url),
            base_url=self.embedder_url,
            api_key="EMPTY",
        )

    def embed_query(self, query: str,
                        instruction: str = "Given a question, retrieve passages that answer the question.",
                    ) -> list[float]:
        query_with_instruction = f"Instruct: {instruction}\nQuery: {query}"
        return self.embedder.embed_query(query_with_instruction)

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        return self.embedder.embed_documents(documents)

    # ====================== LLM METHODS ==========================
    def get_llm(self, **kwargs) -> ChatOpenAI:
        args = {
            "api_key": self.settings.openai_api_key,
            **self.llm_arguments,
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

        def build_messages(
            question: str, history: Sequence[Mapping[str, str]] | None = None
        ) -> list[dict[str, str]]:
            messages = [
                {"role": message["role"], "content": message["content"]}
                for message in history or ()
                if message.get("role") in {"user", "assistant"}
                and isinstance(message.get("content"), str)
            ]
            messages.append({"role": "user", "content": question})
            return messages

        def ask(
            question: str, history: Sequence[Mapping[str, str]] | None = None
        ) -> Any:
            return agent.invoke(
                {"messages": build_messages(question, history)}
            )

        def ask_stream(
            question: str, history: Sequence[Mapping[str, str]] | None = None
        ) -> Iterator[ParsedStreamEvent]:
            stream_parser = Parser()
            for event in agent.stream(
                {"messages": build_messages(question, history)},
                stream_mode=["messages", "updates"],version="v2"):
                parsed = stream_parser.parse(event)
                if parsed is not None:
                    yield cast(ParsedStreamEvent, parsed)

        setattr(agent, "ask", ask)
        setattr(agent, "ask_stream", ask_stream)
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

    def health(self, backend: Any | None = None) -> dict[str, Any]:
        """Probe model services and, optionally, a backend.

        Each dependency is checked independently. The result contains an overall
        status and per-component status; error details are limited to exception
        types so this can be safely exposed through an application health route.
        """
        checks: dict[str, dict[str, str]] = {}

        def run_check(name: str, check: Any) -> None:
            try:
                check()
            except Exception as error:
                checks[name] = {"status": "error", "error": type(error).__name__}
            else:
                checks[name] = {"status": "ok"}

        def check_llm() -> None:
            response = self.get_llm(
                temperature=0,
                max_tokens=8,
                extra_body={
                    "chat_template_kwargs": {
                        "reasoning_effort": "off",
                        "enable_thinking": False,
                        "preserve_thinking": False,
                    }
                },
            ).invoke("Reply with OK.")
            if not getattr(response, "content", None):
                raise RuntimeError("LLM returned an empty response")

        def check_embedder() -> None:
            if not self.embed_query("health check"):
                raise RuntimeError("Embedder returned an empty vector")

        run_check("llm", check_llm)
        run_check("embedder", check_embedder)
        run_check("reranker", self.reranker.health)

        if backend is not None:
            backend_health = getattr(backend, "health", None)
            if not callable(backend_health):
                def missing_backend_health() -> None:
                    raise TypeError("Backend does not provide a health() probe")

                run_check("backend", missing_backend_health)
            else:
                run_check("backend", backend_health)

        return {
            "status": (
                "healthy"
                if all(check["status"] == "ok" for check in checks.values())
                else "unhealthy"
            ),
            "checks": checks,
        }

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
            backend = Neo4jBackend(
                path=queries_path,
                settings=self.settings,
            )
        else:
            raise ValueError(f"Unsupported backend type: {backend_type}")

        # Cache and return backend
        self._backend_cache[cache_key] = backend

        return backend
