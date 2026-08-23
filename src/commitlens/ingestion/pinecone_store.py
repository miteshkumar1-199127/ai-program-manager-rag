from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pinecone import Pinecone, ServerlessSpec

from commitlens.config import Settings

from .models import EmbeddedChunk, StorageReport


def read_embeddings(path: Path) -> list[EmbeddedChunk]:
    records: list[EmbeddedChunk] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if line.strip():
                try:
                    records.append(EmbeddedChunk.model_validate_json(line))
                except Exception as exc:
                    raise ValueError(f"Invalid embedding JSON at line {line_number}: {exc}") from exc
    return records


def pinecone_metadata(record: EmbeddedChunk) -> dict[str, Any]:
    """Keep Pinecone-compatible scalar/list metadata and attach retrievable text."""
    metadata: dict[str, Any] = {"text": record.text}
    for key, value in record.metadata.items():
        if value is None:
            continue
        if isinstance(value, (str, bool, int, float)):
            metadata[key] = value
        elif isinstance(value, list) and all(isinstance(item, str) for item in value):
            metadata[key] = value
        else:
            metadata[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return metadata


def ensure_index(pc: Pinecone, settings: Settings) -> bool:
    created = False
    if not pc.has_index(settings.pinecone_index_name):
        pc.create_index(
            name=settings.pinecone_index_name,
            vector_type="dense",
            dimension=settings.embedding_dimension,
            metric="cosine",
            spec=ServerlessSpec(
                cloud=settings.pinecone_cloud,
                region=settings.pinecone_region,
            ),
            deletion_protection="disabled",
            tags={"application": settings.pinecone_project_name},
        )
        created = True

    description = pc.describe_index(settings.pinecone_index_name)
    if description.dimension != settings.embedding_dimension:
        raise ValueError(
            f"Pinecone index dimension is {description.dimension}; "
            f"expected {settings.embedding_dimension}"
        )
    if str(description.metric).lower() != "cosine":
        raise ValueError(f"Pinecone index metric is {description.metric}; expected cosine")
    return created


def store_embeddings(
    records: Sequence[EmbeddedChunk],
    settings: Settings,
    *,
    batch_size: int = 50,
) -> StorageReport:
    if not settings.pinecone_api_key:
        raise ValueError("PINECONE_API_KEY is required for vector storage")
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")

    pc = Pinecone(api_key=settings.pinecone_api_key)
    created = ensure_index(pc, settings)
    index = pc.Index(settings.pinecone_index_name)

    batches = 0
    for start in range(0, len(records), batch_size):
        batch = records[start : start + batch_size]
        index.upsert(
            vectors=[
                {
                    "id": record.chunk_id,
                    "values": record.values,
                    "metadata": pinecone_metadata(record),
                }
                for record in batch
            ],
            namespace=settings.pinecone_namespace,
        )
        batches += 1

    stored = 0
    for attempt in range(6):
        stats = index.describe_index_stats()
        namespace_stats = stats.namespaces.get(settings.pinecone_namespace)
        stored = int(namespace_stats.vector_count) if namespace_stats else 0
        if stored >= len(records):
            break
        if attempt < 5:
            time.sleep(2)

    return StorageReport(
        project_label=settings.pinecone_project_name,
        index_name=settings.pinecone_index_name,
        namespace=settings.pinecone_namespace,
        dimension=settings.embedding_dimension,
        attempted=len(records),
        stored=stored,
        batches=batches,
        index_created=created,
    )
