from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from langchain_core.documents import Document
from pydantic import BaseModel, Field


BUSINESS_FIELDS = (
    "document_id",
    "document_type",
    "title",
    "date",
    "status",
    "author",
)


class ExtractedMetadata(BaseModel):
    document_id: str | None = None
    document_type: str | None = None
    title: str | None = None
    date: str | None = None
    status: str | None = None
    author: str | None = None
    field_confidence: dict[str, float] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class SidecarMetadata(ExtractedMetadata):
    metadata_source: Literal["llm_extracted"] = "llm_extracted"
    review_status: Literal["pending", "approved"] = "pending"
    source_hash: str
    schema_version: str
    prompt_version: str
    model: str


class LoadedSource(BaseModel):
    path: Path
    relative_path: str
    source_hash: str
    metadata: dict[str, Any]
    documents: list[Document]
    warnings: list[str] = Field(default_factory=list)

    model_config = {"arbitrary_types_allowed": True}


class LoadFailure(BaseModel):
    path: str
    error_type: str
    message: str


class LoadReport(BaseModel):
    corpus_root: str
    discovered: int
    loaded: int
    failed: int
    documents: list[dict[str, Any]] = Field(default_factory=list)
    failures: list[LoadFailure] = Field(default_factory=list)


class ValidationIssue(BaseModel):
    path: str
    field: str
    code: str
    message: str
    severity: Literal["error", "warning"]


class ValidationReport(BaseModel):
    checked: int
    valid: int
    invalid: int
    errors: int
    warnings: int
    issues: list[ValidationIssue] = Field(default_factory=list)


class NormalizationReport(BaseModel):
    processed: int
    changed: int
    authority_counts: dict[str, int] = Field(default_factory=dict)
    alias_replacements: int = 0


class ChunkRecord(BaseModel):
    chunk_id: str
    text: str
    token_count: int
    metadata: dict[str, Any]


class ChunkingReport(BaseModel):
    documents: int
    chunks: int
    min_tokens: int
    max_tokens: int
    average_tokens: float
    chunks_by_type: dict[str, int] = Field(default_factory=dict)


class EmbeddedChunk(BaseModel):
    chunk_id: str
    values: list[float]
    text: str
    metadata: dict[str, Any]


class EmbeddingReport(BaseModel):
    model: str
    chunks: int
    dimension: int
    batches: int


class StorageReport(BaseModel):
    project_label: str
    index_name: str
    namespace: str
    dimension: int
    attempted: int
    stored: int
    batches: int
    index_created: bool
