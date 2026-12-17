"""Generate query and document embeddings with ModelManager."""

from __future__ import annotations

from .common import create_manager


def main() -> None:
    manager = create_manager()

    query = "How does hybrid search combine retrieval methods?"
    query_embedding = manager.embed_query(
        query,
        instruction="Given a question, retrieve passages that answer it.",
    )
    document_embeddings = manager.embed_documents(
        [
            "Vector search retrieves semantically similar passages.",
            "Full-text search matches terms and phrases.",
        ]
    )

    print(f"Query vector dimensions: {len(query_embedding)}")
    print(f"Document vectors: {len(document_embeddings)}")
    print(
        "All vectors have matching dimensions:",
        all(len(vector) == len(query_embedding) for vector in document_embeddings),
    )


if __name__ == "__main__":
    main()