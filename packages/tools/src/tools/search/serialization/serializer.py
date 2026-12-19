from typing import Any

from ..schemas import InternalDocument, SearchResult

_SENSITIVE_PROPERTY_NAMES = {"embedding", "raw_text"}


def _strip_sensitive_properties(value: Any) -> Any:
    """Remove internal document fields from any nested query-result shape."""
    if isinstance(value, dict):
        return {
            key: _strip_sensitive_properties(item)
            for key, item in value.items()
            if not isinstance(key, str) or key.lower() not in _SENSITIVE_PROPERTY_NAMES
        }
    if isinstance(value, list):
        return [_strip_sensitive_properties(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_strip_sensitive_properties(item) for item in value)
    return value


def _document_properties(result: dict) -> dict:
    node = result.get("node")
    if not isinstance(node, dict):
        return {}
    properties = node.get("properties", node)
    return properties if isinstance(properties, dict) else {}


def _normalize_query_result(result: dict) -> dict:
    """
    Convert document-shaped query results while preserving arbitrary Cypher rows.
    """

    result = _strip_sensitive_properties(result)
    node = result.get("node")
    if not isinstance(node, dict):
        return result

    document = node.get("properties", node)
    required_fields = {"body", "date", "file_name", "subject"}
    if not isinstance(document, dict) or not required_fields.issubset(document):
        return result

    return SearchResult(
        id=str(document.get("id", node.get("id"))),
        body=document["body"],
        date=document["date"],
        file_name=document["file_name"],
        subject=document["subject"],
    ).model_dump()


def normalize_serialize_query_results(results: dict) -> dict:
    return {
        "data": [
            _normalize_query_result(result) for result in results.get("data", [])
        ],
        "notifications": results.get("notifications", []),
    }


def _normalize_result(result: dict) -> InternalDocument:
    """
    Convert backend documents into the internal document format.
    """
    node = result.get("node")
    node = node if isinstance(node, dict) else {}
    document = _document_properties(result)
    document_id = (
        document.get("id")
        or node.get("id")
        or document.get("file_name")
        or "unknown"
    )
    file_name = str(document.get("file_name") or document_id)
    subject = str(document.get("subject") or file_name)
    body = document.get("body")
    raw_text = document.get("raw_text")
    return InternalDocument(
        id=str(document_id),
        body=body if isinstance(body, str) else "",
        date=str(document.get("date") or ""),
        file_name=file_name,
        subject=subject,
        raw_text=raw_text if isinstance(raw_text, str) else "",
        embedding=document.get("embedding"),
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
