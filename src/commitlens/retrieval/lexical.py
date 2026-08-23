from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence

from commitlens.ingestion.models import ChunkRecord

from .models import QueryFilters, RetrievedChunk


TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", re.IGNORECASE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does",
    "for", "from", "has", "have", "how", "i", "in", "is", "it", "of", "on",
    "or", "the", "this", "to", "was", "were", "what", "when", "where", "which",
    "who", "why", "with",
}


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in TOKEN_PATTERN.findall(text.casefold())
        if token not in STOP_WORDS
    ]


def matches_filters(chunk: ChunkRecord, filters: QueryFilters) -> bool:
    metadata = chunk.metadata
    if filters.document_types and metadata.get("document_type") not in filters.document_types:
        return False
    if filters.statuses and metadata.get("status") not in filters.statuses:
        return False
    if filters.authors and metadata.get("author") not in filters.authors:
        return False
    document_date = metadata.get("document_date")
    if filters.date_from and (not document_date or document_date < filters.date_from):
        return False
    if filters.date_to and (not document_date or document_date > filters.date_to):
        return False
    return True


class BM25Retriever:
    """Small in-memory BM25 index suited to the project corpus."""

    def __init__(self, chunks: Sequence[ChunkRecord], *, k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        self.tokens = [tokenize(chunk.text) for chunk in self.chunks]
        self.term_frequencies = [Counter(tokens) for tokens in self.tokens]
        self.lengths = [len(tokens) for tokens in self.tokens]
        self.average_length = sum(self.lengths) / len(self.lengths) if self.lengths else 0.0
        self.document_frequency: Counter[str] = Counter()
        for tokens in self.tokens:
            self.document_frequency.update(set(tokens))

    def search(
        self,
        query: str,
        *,
        top_k: int,
        filters: QueryFilters | None = None,
    ) -> list[RetrievedChunk]:
        query_terms = tokenize(query)
        applied_filters = filters or QueryFilters()
        total_documents = len(self.chunks)
        scored: list[tuple[float, ChunkRecord]] = []

        for chunk, frequencies, length in zip(
            self.chunks, self.term_frequencies, self.lengths, strict=True
        ):
            if not matches_filters(chunk, applied_filters):
                continue
            score = 0.0
            for term in query_terms:
                frequency = frequencies.get(term, 0)
                if not frequency:
                    continue
                containing = self.document_frequency[term]
                inverse_frequency = math.log(1 + (total_documents - containing + 0.5) / (containing + 0.5))
                normalization = frequency + self.k1 * (
                    1 - self.b + self.b * length / max(self.average_length, 1.0)
                )
                score += inverse_frequency * frequency * (self.k1 + 1) / normalization
            if score > 0:
                scored.append((score, chunk))

        scored.sort(key=lambda item: (-item[0], item[1].chunk_id))
        return [
            RetrievedChunk(
                chunk_id=chunk.chunk_id,
                score=score,
                lexical_score=score,
                text=chunk.text,
                metadata=chunk.metadata,
                retrieval_sources=["bm25"],
            )
            for score, chunk in scored[:top_k]
        ]
