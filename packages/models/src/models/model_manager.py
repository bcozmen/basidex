import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from qcypher import LangChainBackend, Neo4jBackend

from .reranker import Reranker
from .utils import get_model_name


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
            }
        },
    }

    def __init__(self, env_file):
        load_dotenv(env_file, override=False)

        self._backend_cache = {}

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

    def embed_query(
        self,
        query: str,
        instruction: str = "Given a question, retrieve passages that answer the question.",
    ) -> list[float]:
        query_with_instruction = f"Instruct: {instruction}\nQuery: {query}"
        return self.embedding.embed_query(query_with_instruction)

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        return self.embedding.embed_documents(documents)

    def rerank_documents(self, query: str, documents, top_n: int = 10):
        return self.reranker.rerank(query=query, documents=documents, top_n=top_n)

    def _create_embedding_model(self) -> OpenAIEmbeddings:
        return OpenAIEmbeddings(
            model=get_model_name(self.embedding_url),
            base_url=self.embedding_url,
            api_key="EMPTY",
        )

    def get_new_llm(self, **kwargs) -> ChatOpenAI:
        return ChatOpenAI(
            model=get_model_name(self.llm_url),
            base_url=self.llm_url,
            **(self.LLM_DEFAULT_ARGUMENTS | kwargs),
        )

    def get_backend(self, queries_path: str, backend_type: str, read_only: bool = True):
        cache_key = (queries_path, backend_type, read_only)

        # Return cached backend if available
        if cache_key in self._backend_cache:
            return self._backend_cache[cache_key]

        # Create new backend
        if backend_type == "langchain":
            backend = LangChainBackend(path=queries_path)

        elif read_only:
            backend = Neo4jBackend(
                uri=self.neo4j_ro_uri,
                username=self.neo4j_ro_username,
                password=self.neo4j_ro_password,
                database=self.neo4j_ro_database,
            )

        else:
            backend = Neo4jBackend(
                uri=self.neo4j_uri,
                username=self.neo4j_username,
                password=self.neo4j_password,
                database=self.neo4j_database,
            )

        # Cache and return backend
        self._backend_cache[cache_key] = backend

        return backend
