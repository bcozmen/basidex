from schemas.documents import InternalDocument


def rrf_fusion(
    result_lists: list[list[InternalDocument]], top_k: int, k: int = 60
) -> list[InternalDocument]:
    """
    Reciprocal Rank Fusion.

    Combines multiple ranked result lists using reciprocal rank scores.

    Each document must contain a unique 'id' field.

    Returns:
        Documents sorted by RRF score, limited to top_k.
    """
    scores = {}
    documents = {}

    for results in result_lists:
        seen = set()

        for rank, doc in enumerate(results, start=1):
            doc_id = str(doc.id)

            # Avoid counting duplicate documents within one result list
            if doc_id in seen:
                continue

            seen.add(doc_id)

            # Accumulate reciprocal rank score
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)

            # Preserve the original document
            if doc_id not in documents:
                documents[doc_id] = doc

    # Sort documents by accumulated RRF score
    ranked_ids = sorted(scores, key=scores.get, reverse=True)

    fused_results = []
    for doc_id in ranked_ids[:top_k]:
        document = documents[doc_id]
        fused_results.append(document.model_copy(update={"score": scores[doc_id]}))

    return fused_results
