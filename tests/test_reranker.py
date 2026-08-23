from commitlens.retrieval.models import RetrievedChunk
from commitlens.retrieval.reranker import rerank


def candidate(
    chunk_id: str,
    *,
    text: str,
    authority: int,
    fusion: float,
    semantic: float,
    lexical: float,
    document_date: str,
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        score=fusion,
        semantic_score=semantic,
        lexical_score=lexical,
        retrieval_sources=["semantic", "bm25"],
        text=text,
        metadata={"authority_rank": authority, "document_date": document_date},
    )


def test_reranker_promotes_authoritative_exact_evidence() -> None:
    candidates = [
        candidate(
            "draft",
            text="A broad API planning discussion.",
            authority=1,
            fusion=0.034,
            semantic=0.70,
            lexical=2.0,
            document_date="2026-02-01",
        ),
        candidate(
            "minutes",
            text="Daniel owns API integration due 2 February.",
            authority=4,
            fusion=0.032,
            semantic=0.68,
            lexical=4.0,
            document_date="2026-01-30",
        ),
    ]

    result = rerank("Who owns API integration and when is it due?", candidates, top_k=2)

    assert result[0].chunk_id == "minutes"
    assert "high-authority source" in result[0].rerank_reasons
    assert result[0].rerank_score is not None


def test_reranker_is_deterministic_for_ties() -> None:
    first = candidate(
        "b", text="same", authority=2, fusion=1, semantic=1, lexical=1, document_date="2026-01-01"
    )
    second = first.model_copy(update={"chunk_id": "a"})

    assert [item.chunk_id for item in rerank("same", [first, second], top_k=2)] == ["a", "b"]


def test_generic_owner_and_due_words_do_not_replace_topic_match() -> None:
    unrelated = candidate(
        "safari",
        text="Elena owns the Safari design fix due 3 March.",
        authority=4,
        fusion=0.04,
        semantic=0.8,
        lexical=5.0,
        document_date="2026-03-01",
    )
    relevant = candidate(
        "api",
        text="Daniel owns API integration due 2 February.",
        authority=4,
        fusion=0.03,
        semantic=0.7,
        lexical=4.0,
        document_date="2026-02-01",
    )

    result = rerank("Who owns API integration and when is it due?", [unrelated, relevant], top_k=2)

    assert result[0].chunk_id == "api"
