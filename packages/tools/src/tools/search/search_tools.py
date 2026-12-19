import re
from typing import Any, Protocol

from .ranking import mmr as mmr_select, rrf_fusion
from .serialization.serializer import (
    normalize_results,
    normalize_serialize_query_results,
    serialize_internal_documents,
)

_SENSITIVE_PROPERTY_ACCESS = re.compile(
    r"(?:\.\s*`?(?:embedding|raw_text)`?(?![A-Za-z0-9_])"
    r"|\[\s*['\"](?:embedding|raw_text)['\"]\s*\])",
    re.IGNORECASE,
)
_DYNAMIC_PROPERTY_ACCESS = re.compile(
    r"\b[A-Za-z_]\w*\s*\[\s*(?!\d+\s*\])[^\]]+\]",
    re.IGNORECASE,
)


class SearchModelManager(Protocol):
    def embed_query(self, query: str, instruction: str) -> list[float]: ...

    def rerank_documents(
        self, query: str, documents: list[Any], top_n: int = 10
    ) -> list[Any]: ...


class SearchTools:
    def __init__(
        self,
        backend,
        model_manager: SearchModelManager,
        instruction="Search for relevant documents:",
        max_results=10,
        candidate_multiplier=4,
        mmr_lambda=0.5,
    ):

        self.backend = backend
        self.model_manager = model_manager

        self.instruction = instruction
        self.max_results = max_results
        self.candidate_multiplier = candidate_multiplier
        self.mmr_lambda = mmr_lambda

    def get_tools(self):
        return self.vector_search, self.full_text_search, self.hybrid_search, self.query_search

    # ======================== HELPER METHODS ==========================
    def _limit_top_k(self, top_k):
        if top_k is None:
            return self.max_results

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        return min(top_k, self.max_results)

    # ======================== TOOLS ==========================
    # 2CN -> CN
    def vector_search(self, query, top_k=None):
        top_k = self._limit_top_k(top_k)
        candidate_k = top_k * self.candidate_multiplier

        results = self._vector(query, candidate_k, mmr=True)
        reranked = self.model_manager.rerank_documents(query, results, top_n=top_k)
        return serialize_internal_documents(reranked)

    # CN -> CN
    def full_text_search(self, query, top_k=None):
        top_k = self._limit_top_k(top_k)
        results = self._full_text(query, top_k)
        return serialize_internal_documents(results)

    def hybrid_search(self, query, top_k=None):
        top_k = self._limit_top_k(top_k)
        candidate_k = top_k * self.candidate_multiplier

        vector_results = self._vector(query, candidate_k, mmr=True)
        text_results = self._full_text(query, candidate_k)
        fused = rrf_fusion([vector_results, text_results], candidate_k, k=60)
        reranked = self.model_manager.rerank_documents(query, fused, top_n=top_k)
        return serialize_internal_documents(reranked)

    def query_search(self, query, top_k=10):
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        return self._query(query, top_k=min(top_k, 100))

    # ========================== Backend Search Methods ==========================
    def _embed_query(self, query):
        return self.model_manager.embed_query(query, instruction=self.instruction)

    def _vector(self, query, top_k, mmr=True):
        query_embedding = self._embed_query(query)

        results = self.backend.execute(
            "search.vector",
            identifiers={"label": "Document", "index_name": "document_embeddings"},
            query_embedding=query_embedding,
            limit=top_k * (2 if mmr else 1),
        )
        results = normalize_results(results)

        if mmr and results:
            results = mmr_select(query_embedding, results, top_k, lambda_param=self.mmr_lambda)
        return results[:top_k]

    def _full_text(self, query, top_k):
        results = self.backend.execute(
            "search.fulltext",
            identifiers={"label": "Document", "index_name": "document_fulltext"},
            search_query=query,
            limit=top_k,
        )
        return normalize_results(results)[:top_k]

    def _query(self, query, top_k=10):
        direct_query = query.strip()
        if not direct_query:
            raise ValueError("query must not be empty")
        if _SENSITIVE_PROPERTY_ACCESS.search(direct_query):
            raise ValueError(
                "Queries must not access the embedding or raw_text properties. "
                "They are internal fields and are never available to the agent."
            )
        if _DYNAMIC_PROPERTY_ACCESS.search(direct_query):
            raise ValueError(
                "Dynamic property indexing is not supported in query_search. "
                "Use explicit property names instead."
            )
        if not direct_query.startswith("\\"):
            direct_query = f"\\{direct_query}"

        safe_execute = getattr(self.backend, "execute_safe", None)
        if not callable(safe_execute):
            raise TypeError("Backend does not support safe direct queries")

        results = safe_execute(direct_query)
        limited_results = {
            **results,
            "data": results.get("data", [])[:top_k],
        }
        return normalize_serialize_query_results(limited_results)
