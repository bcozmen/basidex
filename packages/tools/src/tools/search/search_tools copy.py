from collections.abc import Sequence
from typing import Any

# TODO
# Check if backend is read only mode?


class SearchTools:
    def __init__(
        self,
        backend: Any,
        embedder: Any,
        reranker: Any,
        instruction: str = "Search for relevant documents:",
        max_results: int = 10,
        candidate_multiplier: int = 10,
        mmr_lambda: float = 0.5,
    ):
        self.backend: Any = backend
        self.embedder: Any = embedder
        self.reranker: Any = reranker
        self.instruction: str = instruction

        self.max_results: int = max_results
        self.candidate_multiplier: int = candidate_multiplier
        self.mmr_lambda: float = mmr_lambda

    def vector_search(
        self, query: str, top_k: int | None = None, rerank: bool = True, mmr: bool = True
    ) -> list[dict[str, Any]]:
        instructed_query = f"Instruct: {self.instruction}\n\nQuery: {query}"
        query_embedding = self.embedder.embed_query(instructed_query)

        if top_k is None:
            top_k = self.max_results
        top_k = min(top_k, self.max_results)
        retrieve = (
            top_k
            * (self.candidate_multiplier if rerank else 1)
            * (self.candidate_multiplier if mmr else 1)
        )

        # returns a list of (node, score) dictionaries
        results = self.backend.execute(
            "search.vector",
            identifiers={"index_name": "document_embeddings"},
            query_embedding=query_embedding,
            limit=retrieve,
        )

        if mmr:
            results = self._mmr(
                query_embedding,
                results,
                top_k=top_k * (self.candidate_multiplier if rerank else 1),
                lambda_param=self.mmr_lambda,
            )
        if rerank:
            results = self._rerank(query, results, top_k=top_k)

        return results[:top_k]

    def full_text_search(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        top_k = min(top_k or self.max_results, self.max_results)
        # returns a list of (node, score) dictionaries
        results = self.backend.execute(
            "search.fulltext",
            identifiers={"index_name": "document_fulltext"},
            search_query=query,
            limit=top_k,
        )
        return results[:top_k]

    def query_search(self, query: str) -> list[dict[str, Any]]:
        results = self.backend.execute(query)
        return results

    def rrf_hybrid_search(
        self, query: str, top_k: int | None = None, rerank: bool = True, mmr: bool = True
    ) -> list[dict[str, Any]]:
        vector_results = self.vector_search(query, top_k=top_k, rerank=rerank, mmr=mmr)
        fulltext_results = self.full_text_search(query, top_k=top_k)
        results = self._rrf_fusion([vector_results, fulltext_results], k=60)
        return results[:top_k]

    def _rerank(
        self, query: str, results: Sequence[dict[str, Any]], top_k: int | None = None
    ) -> list[dict[str, Any]]:
        """
        Rerank retrieved documents according to their relevance to a query.

        Internal method. Not intended to be called directly by an agent.

        Args:
            query: Original search query.
            results: Candidate document dictionaries to rerank.
            top_k: Maximum number of reranked documents to return.

        Returns:
            List of reranked document dictionaries.
        """
        pass

    def _mmr(
        self,
        query_embeddings: Any,
        results: Sequence[dict[str, Any]],
        top_k: int | None = None,
        lambda_param: float = 0.5,
    ) -> list[dict[str, Any]]:

        pass

    def _rrf_fusion(
        self, results_list: Sequence[Sequence[dict[str, Any]]], k: int = 60
    ) -> list[dict[str, Any]]:
        scores: dict[str, float] = {}
        documents: dict[str, dict[str, Any]] = {}

        for results in results_list:
            for rank, doc in enumerate(results):
                doc_id: str = str(doc["id"])

                scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)

                if doc_id not in documents:
                    documents[doc_id] = doc

        ranked_ids: list[str] = sorted(
            scores,
            key=scores.get,
            reverse=True,
        )

        return [{**documents[doc_id], "score": scores[doc_id]} for doc_id in ranked_ids]
