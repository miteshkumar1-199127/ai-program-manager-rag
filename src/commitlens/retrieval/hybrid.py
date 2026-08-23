from __future__ import annotations

import re

from commitlens.config import Settings
from commitlens.ingestion.embedding import read_chunks

from .lexical import BM25Retriever
from .lexical import tokenize
from .models import QueryFilters, RetrievedChunk, RetrievalResult
from .semantic import SemanticRetriever


def reciprocal_rank_fusion(
    semantic: list[RetrievedChunk],
    lexical: list[RetrievedChunk],
    *,
    rrf_k: int = 60,
    top_k: int = 8,
) -> list[RetrievedChunk]:
    if rrf_k < 1:
        raise ValueError("rrf_k must be at least 1")
    fused_scores: dict[str, float] = {}
    records: dict[str, RetrievedChunk] = {}

    for source, matches in (("semantic", semantic), ("bm25", lexical)):
        for rank, match in enumerate(matches, start=1):
            fused_scores[match.chunk_id] = fused_scores.get(match.chunk_id, 0.0) + 1 / (rrf_k + rank)
            if match.chunk_id not in records:
                records[match.chunk_id] = match.model_copy(deep=True)
                records[match.chunk_id].retrieval_sources = []
            record = records[match.chunk_id]
            if source not in record.retrieval_sources:
                record.retrieval_sources.append(source)
            if source == "semantic":
                record.semantic_score = match.score
            else:
                record.lexical_score = match.score

    ordered = sorted(fused_scores, key=lambda chunk_id: (-fused_scores[chunk_id], chunk_id))
    results: list[RetrievedChunk] = []
    for chunk_id in ordered[:top_k]:
        record = records[chunk_id]
        record.score = fused_scores[chunk_id]
        results.append(record)
    return results


class HybridRetriever:
    def __init__(
        self,
        settings: Settings,
        *,
        semantic: SemanticRetriever | None = None,
        lexical: BM25Retriever | None = None,
    ) -> None:
        self.settings = settings
        self.semantic = semantic or SemanticRetriever(settings)
        self.lexical = lexical or BM25Retriever(
            read_chunks(settings.ingestion_artifact_dir / "chunks.jsonl")
        )

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        filters: QueryFilters | None = None,
    ) -> RetrievalResult:
        result_k = top_k or self.settings.retrieval_top_k
        candidate_k = max(result_k, self.settings.retrieval_candidate_k)
        applied_filters = filters or QueryFilters()
        lexical_matches = self.lexical.search(
            query, top_k=candidate_k, filters=applied_filters
        )
        has_exact_constraint = bool(
            re.search(r"\b(?:\d{1,4}|[A-Za-z]+-\d+)\b", query)
        )
        lexical_is_strong = bool(
            lexical_matches
            and (lexical_matches[0].lexical_score or 0.0)
            >= self.settings.lexical_fast_path_threshold
        )
        lexical_is_very_strong = bool(
            lexical_matches
            and (lexical_matches[0].lexical_score or 0.0)
            >= self.settings.lexical_only_threshold
            and len(set(tokenize(query))) >= 3
        )
        use_fast_path = (
            self.settings.adaptive_hybrid_search
            and (
                (has_exact_constraint and lexical_is_strong)
                or lexical_is_very_strong
            )
        )
        semantic_matches = []
        if not use_fast_path:
            semantic_matches = self.semantic.search(
                query, top_k=candidate_k, filters=applied_filters
            ).matches
        return RetrievalResult(
            query=query.strip(),
            top_k=result_k,
            filters=applied_filters,
            matches=reciprocal_rank_fusion(
                semantic_matches,
                lexical_matches,
                rrf_k=self.settings.rrf_k,
                top_k=result_k,
            ),
        )
