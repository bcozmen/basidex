import requests


class Reranker:
    def __init__(self, url: str, model: str):
        self.url = url
        self.model = model

    def health(self) -> None:
        response = requests.post(
            f"{self.url}/v1/rerank",
            json={
                "model": self.model,
                "query": "health check",
                "documents": ["health check"],
                "top_n": 1,
            },
            timeout=10,
        )
        response.raise_for_status()

        results = response.json().get("results")
        if not isinstance(results, list) or not results:
            raise RuntimeError("Reranker returned no results")

    def rerank(self, query: str, documents, top_n: int = 10):

        if not documents:
            return []

        texts = [f"Subject: {doc.subject}\nDate: {doc.date}\nBody: {doc.body}" for doc in documents]

        response = requests.post(
            f"{self.url}/v1/rerank",
            json={
                "model": self.model,
                "query": query,
                "documents": texts,
                "top_n": min(top_n, len(documents)),
            },
            timeout=60,
        )

        response.raise_for_status()

        results = response.json()["results"]

        reranked_documents = []

        for result in results:
            doc = documents[result["index"]].model_copy(deep=True)
            doc.score = result["relevance_score"]

            reranked_documents.append(doc)

        return reranked_documents
