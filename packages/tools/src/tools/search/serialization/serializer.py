from ..schemas import InternalDocument, SearchResult


def _document_properties(result: dict) -> dict:
    node = result["node"]
    return node.get("properties", node)


def _normalize_query_result(result: dict) -> SearchResult:
    """
    Convert backend query results into the public search result format.
    """
    node = result["node"]
    document = _document_properties(result)
    return SearchResult(
        id=str(document.get("id", node.get("id"))),
        body=document["body"],
        date=document["date"],
        file_name=document["file_name"],
        subject=document["subject"],
    )


def normalize_serialize_query_results(results: dict) -> list[SearchResult]:
    return {
        "data": [
            _normalize_query_result(result).model_dump() for result in results.get("data", [])
        ],
        "notifications": results.get("notifications", []),
    }


def _normalize_result(result: dict) -> InternalDocument:
    """
    Convert backend documents into the internal document format.
    """
    node = result["node"]
    document = _document_properties(result)
    document_id = document.get("id") or node.get("id") or document["file_name"]
    return InternalDocument(
        id=str(document_id),
        body=document["body"],
        date=document["date"],
        file_name=document["file_name"],
        subject=document["subject"],
        raw_text=document["raw_text"],
        embedding=document["embedding"],
        score=result.get("score"),
    )


def normalize_results(results: dict) -> list[InternalDocument]:
    return [_normalize_result(result) for result in results.get("data", [])]


def _serialize_internal_document(document: InternalDocument) -> SearchResult:
    """
    Convert an internal document into a public search result.
    """
    return SearchResult(
        id=document.id,
        body=document.body,
        date=document.date,
        file_name=document.file_name,
        subject=document.subject,
        score=document.score,
    ).model_dump()


def serialize_internal_documents(documents: list[InternalDocument]) -> list[dict]:
    return [_serialize_internal_document(doc) for doc in documents]
