from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from langchain_openai import OpenAIEmbeddings

from commitlens.config import Settings

from .models import ChunkRecord, EmbeddedChunk, EmbeddingReport


class EmbeddingClient(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...


def nebius_embeddings(settings: Settings) -> OpenAIEmbeddings:
    """Build LangChain's OpenAI-compatible client for Nebius Token Factory."""
    if not settings.nebius_api_key:
        raise ValueError("NEBIUS_API_KEY is required for embedding")
    return OpenAIEmbeddings(
        model=settings.nebius_embedding_model,
        api_key=settings.nebius_api_key,
        base_url=settings.nebius_base_url,
        dimensions=settings.embedding_dimension,
        check_embedding_ctx_length=False,
    )


def read_chunks(path: Path) -> list[ChunkRecord]:
    chunks: list[ChunkRecord] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if line.strip():
                try:
                    chunks.append(ChunkRecord.model_validate_json(line))
                except Exception as exc:
                    raise ValueError(f"Invalid chunk JSON at line {line_number}: {exc}") from exc
    return chunks


def embed_chunks(
    chunks: Sequence[ChunkRecord],
    client: EmbeddingClient,
    *,
    model: str,
    expected_dimension: int,
    batch_size: int = 16,
) -> tuple[list[EmbeddedChunk], EmbeddingReport]:
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")

    embedded: list[EmbeddedChunk] = []
    batches = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        vectors = client.embed_documents([chunk.text for chunk in batch])
        batches += 1
        if len(vectors) != len(batch):
            raise ValueError(
                f"Embedding service returned {len(vectors)} vectors for {len(batch)} chunks"
            )
        for chunk, vector in zip(batch, vectors, strict=True):
            if len(vector) != expected_dimension:
                raise ValueError(
                    f"Chunk {chunk.chunk_id} has dimension {len(vector)}; "
                    f"expected {expected_dimension}"
                )
            embedded.append(
                EmbeddedChunk(
                    chunk_id=chunk.chunk_id,
                    values=vector,
                    text=chunk.text,
                    metadata=chunk.metadata,
                )
            )

    return embedded, EmbeddingReport(
        model=model,
        chunks=len(embedded),
        dimension=expected_dimension,
        batches=batches,
    )


def write_embeddings(records: Sequence[EmbeddedChunk], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record.model_dump(mode="json"), ensure_ascii=False) + "\n")
