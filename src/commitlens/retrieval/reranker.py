from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from commitlens.config import Settings

from .hybrid import HybridRetriever
from .lexical import tokenize
from .models import QueryFilters, RetrievedChunk, RetrievalResult


INTENT_TERMS = {
    "assign", "assigned", "commitment", "complete", "completed", "deadline",
    "due", "owner", "owners", "owns", "status",
}


def _normalize(values: Sequence[float | None]) -> list[float]:
    present = [value for value in values if value is not None]
    if not present:
        return [0.0] * len(values)
    low, high = min(present), max(present)
    if high == low:
        return [1.0 if value is not None else 0.0 for value in values]
    return [0.0 if value is None else (value - low) / (high - low) for value in values]


def _recency(metadata: dict, dates: list[date]) -> float:
    raw = metadata.get("document_date") or metadata.get("date")
    try:
        parsed = date.fromisoformat(raw)
    except (TypeError, ValueError):
        return 0.0
    if not dates or max(dates) == min(dates):
        return 1.0
    return (parsed - min(dates)).days / max((max(dates) - min(dates)).days, 1)


def rerank(
    query: str,
    candidates: Sequence[RetrievedChunk],
    *,
    top_k: int,
) -> list[RetrievedChunk]:
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    if not candidates:
        return []

    fusion = _normalize([candidate.score for candidate in candidates])
    semantic = _normalize([candidate.semantic_score for candidate in candidates])
    lexical = _normalize([candidate.lexical_score for candidate in candidates])
    query_terms = set(tokenize(query))
    topic_terms = query_terms - INTENT_TERMS or query_terms
    parsed_dates: list[date] = []
    for candidate in candidates:
        raw = candidate.metadata.get("document_date") or candidate.metadata.get("date")
        try:
            parsed_dates.append(date.fromisoformat(raw))
        except (TypeError, ValueError):
            pass

    reranked: list[RetrievedChunk] = []
    for index, candidate in enumerate(candidates):
        authority = min(max(float(candidate.metadata.get("authority_rank", 0)) / 4.0, 0.0), 1.0)
        document_terms = set(tokenize(candidate.text))
        coverage = len(topic_terms & document_terms) / max(len(topic_terms), 1)
        recency = _recency(candidate.metadata, parsed_dates)
        channel_agreement = 1.0 if len(candidate.retrieval_sources) > 1 else 0.0
        score = (
            0.15 * fusion[index]
            + 0.25 * authority
            + 0.075 * semantic[index]
            + 0.075 * lexical[index]
            + 0.30 * coverage
            + 0.05 * recency
            + 0.05 * channel_agreement
        )
        # Generic ownership/deadline wording is not sufficient if the actual
        # subject of the question is absent from the evidence.
        if topic_terms and coverage == 0:
            score -= 0.20
        record = candidate.model_copy(deep=True)
        record.rerank_score = round(score, 6)
        reasons: list[str] = []
        if channel_agreement:
            reasons.append("matched semantic and BM25")
        if authority >= 0.75:
            reasons.append("high-authority source")
        if coverage >= 0.5:
            reasons.append("strong query-term coverage")
        if recency >= 0.75:
            reasons.append("recent evidence")
        record.rerank_reasons = reasons
        reranked.append(record)

    return sorted(
        reranked,
        key=lambda item: (-(item.rerank_score or 0.0), item.chunk_id),
    )[:top_k]


class EvidenceReranker:
    def __init__(self, settings: Settings, *, hybrid: HybridRetriever | None = None) -> None:
        self.settings = settings
        self.hybrid = hybrid or HybridRetriever(settings)

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        filters: QueryFilters | None = None,
    ) -> RetrievalResult:
        result_k = top_k or self.settings.retrieval_top_k
        candidate_k = max(result_k, self.settings.rerank_candidate_k)
        candidates = self.hybrid.search(query, top_k=candidate_k, filters=filters)
        return RetrievalResult(
            query=candidates.query,
            top_k=result_k,
            filters=candidates.filters,
            matches=rerank(query, candidates.matches, top_k=result_k),
        )
