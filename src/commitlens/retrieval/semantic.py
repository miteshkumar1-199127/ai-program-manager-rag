from __future__ import annotations

from typing import Any, Protocol

from pinecone import Pinecone

from commitlens.config import Settings
from commitlens.ingestion.embedding import nebius_embeddings

from .models import QueryFilters, RetrievedChunk, RetrievalResult


class QueryEmbedder(Protocol):
    def embed_query(self, text: str) -> list[float]: ...


def build_pinecone_filter(filters: QueryFilters) -> dict[str, Any] | None:
    clauses: list[dict[str, Any]] = []
    for field, values in (
        ("document_type", filters.document_types),
        ("status", filters.statuses),
        ("author", filters.authors),
    ):
        if values:
            clauses.append({field: {"$in": values}})

    date_constraint: dict[str, str] = {}
    if filters.date_from:
        date_constraint["$gte"] = filters.date_from
    if filters.date_to:
        date_constraint["$lte"] = filters.date_to
    if date_constraint:
        clauses.append({"document_date": date_constraint})

    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


class SemanticRetriever:
    def __init__(
        self,
        settings: Settings,
        *,
        embedder: QueryEmbedder | None = None,
        index: Any | None = None,
    ) -> None:
        if not settings.pinecone_api_key and index is None:
            raise ValueError("PINECONE_API_KEY is required for retrieval")
        self.settings = settings
        self.embedder = embedder or nebius_embeddings(settings)
        self.index = index or Pinecone(api_key=settings.pinecone_api_key).Index(
            settings.pinecone_index_name
        )
        self._query_vector_cache: dict[str, list[float]] = {}

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        filters: QueryFilters | None = None,
    ) -> RetrievalResult:
        clean_query = query.strip()
        if not clean_query:
            raise ValueError("Query cannot be empty")
        requested_k = top_k or self.settings.retrieval_top_k
        if requested_k < 1:
            raise ValueError("top_k must be at least 1")
        applied_filters = filters or QueryFilters()

        vector = self._query_vector_cache.get(clean_query)
        if vector is None:
            vector = self.embedder.embed_query(clean_query)
            self._query_vector_cache[clean_query] = vector
        if len(vector) != self.settings.embedding_dimension:
            raise ValueError(
                f"Query vector has dimension {len(vector)}; "
                f"expected {self.settings.embedding_dimension}"
            )

        response = self.index.query(
            namespace=self.settings.pinecone_namespace,
            vector=vector,
            top_k=requested_k,
            include_metadata=True,
            filter=build_pinecone_filter(applied_filters),
        )
        matches = [
            RetrievedChunk(
                chunk_id=match.id,
                score=float(match.score),
                text=(match.metadata or {}).get("text", ""),
                metadata={
                    key: value
                    for key, value in (match.metadata or {}).items()
                    if key != "text"
                },
            )
            for match in response.matches
        ]
        return RetrievalResult(
            query=clean_query,
            top_k=requested_k,
            filters=applied_filters,
            matches=matches,
        )
