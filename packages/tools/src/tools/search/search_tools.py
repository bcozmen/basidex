from .ranking import mmr as mmr_select, rrf_fusion
from .serialization.serializer import (
    normalize_results,
    normalize_serialize_query_results,
    serialize_internal_documents,
)


class SearchTools:
    def __init__(
        self,
        backend,
        embedder,
        reranker,
        instruction="Search for relevant documents:",
        max_results=10,
        candidate_multiplier=4,
        mmr_lambda=0.5,
    ):

        self.backend = backend
        self.embedder = embedder
        self.reranker = reranker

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
        reranked = self.reranker.rerank(query, results, top_k)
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
        reranked = self.reranker.rerank(query, fused, top_k)
        return serialize_internal_documents(reranked)

    def query_search(self, query):
        # TODO add validation, max limits etc
        return self._query(query)

    # ========================== Backend Search Methods ==========================
    def _embed_query(self, query):
        return self.embedder.embed_query(query, instruction=self.instruction)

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

    def _query(self, query):
        results = self.backend.execute(query)
        return normalize_serialize_query_results(results)
