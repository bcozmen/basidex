import numpy as np
from schemas.documents import InternalDocument

EPSILON = 1e-10


def mmr(
    query_embedding, results: list[InternalDocument], top_k, lambda_param
) -> list[InternalDocument]:
    """
    Maximal Marginal Relevance.

    Balances query relevance against redundancy between documents.

    Requires each result to contain an 'embedding' field.
    Uses cosine similarity.
    """

    # Extract embeddings
    embeddings = np.asarray([doc.embedding for doc in results], dtype=np.float32)
    if embeddings.ndim != 2 or embeddings.shape[1] != query_embedding.shape[0]:
        raise ValueError(
            "Embeddings must be a 2D array with the same dimension as the query embedding."
        )
    query_embedding = np.asarray(query_embedding, dtype=np.float32).reshape(-1)

    # Normalize embeddings for cosine similarity
    embeddings /= np.maximum(np.linalg.norm(embeddings, axis=1, keepdims=True), EPSILON)
    query_embedding /= max(np.linalg.norm(query_embedding), EPSILON)

    # Query-document similarities (N,)
    relevance = embeddings @ query_embedding

    # Maximum similarity to any previously selected document
    redundancy = np.zeros(len(results), dtype=np.float32)

    selected = np.zeros(len(results), dtype=bool)
    selected_indices = []

    for iteration in range(min(top_k, len(results))):
        # MMR score
        mmr_scores = lambda_param * relevance - (1 - lambda_param) * redundancy

        # First document should always be the most relevant
        if iteration == 0:
            best_idx = int(np.argmax(relevance))
        else:
            mmr_scores[selected] = -np.inf
            best_idx = int(np.argmax(mmr_scores))

        selected[best_idx] = True
        selected_indices.append(best_idx)

        # Update redundancy using the newly selected document
        similarities = embeddings @ embeddings[best_idx]
        redundancy = np.maximum(redundancy, similarities)

    return [results[i] for i in selected_indices][:top_k]
