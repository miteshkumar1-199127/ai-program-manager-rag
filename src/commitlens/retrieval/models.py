from __future__ import annotations

from pydantic import BaseModel, Field


class QueryFilters(BaseModel):
    document_types: list[str] = Field(default_factory=list)
    statuses: list[str] = Field(default_factory=list)
    authors: list[str] = Field(default_factory=list)
    date_from: str | None = None
    date_to: str | None = None


class RetrievedChunk(BaseModel):
    chunk_id: str
    score: float
    text: str
    metadata: dict
    retrieval_sources: list[str] = Field(default_factory=list)
    semantic_score: float | None = None
    lexical_score: float | None = None
    rerank_score: float | None = None
    rerank_reasons: list[str] = Field(default_factory=list)


class RetrievalResult(BaseModel):
    query: str
    top_k: int
    filters: QueryFilters
    matches: list[RetrievedChunk]
