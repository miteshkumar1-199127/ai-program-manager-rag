from commitlens.ingestion.models import ChunkRecord
from commitlens.retrieval.hybrid import reciprocal_rank_fusion
from commitlens.retrieval.hybrid import HybridRetriever
from commitlens.retrieval.lexical import BM25Retriever
from commitlens.retrieval.models import QueryFilters, RetrievalResult, RetrievedChunk
from commitlens.config import Settings


def retrieved(chunk_id: str, score: float) -> RetrievedChunk:
    return RetrievedChunk(chunk_id=chunk_id, score=score, text=chunk_id, metadata={})


def test_bm25_prefers_exact_owner_and_term() -> None:
    chunks = [
        ChunkRecord(
            chunk_id="a",
            text="Daniel owns the scheduled export API integration.",
            token_count=7,
            metadata={"document_type": "approved_minutes"},
        ),
        ChunkRecord(
            chunk_id="b",
            text="The project has several technical deliverables.",
            token_count=7,
            metadata={"document_type": "weekly_status"},
        ),
    ]
    matches = BM25Retriever(chunks).search("Daniel API", top_k=2)

    assert matches[0].chunk_id == "a"
    assert matches[0].retrieval_sources == ["bm25"]


def test_rrf_rewards_results_found_by_both_channels() -> None:
    semantic = [retrieved("a", 0.9), retrieved("b", 0.8)]
    lexical = [retrieved("b", 4.0), retrieved("c", 3.0)]

    fused = reciprocal_rank_fusion(semantic, lexical, rrf_k=60, top_k=3)

    assert fused[0].chunk_id == "b"
    assert fused[0].retrieval_sources == ["semantic", "bm25"]
    assert fused[0].semantic_score == 0.8
    assert fused[0].lexical_score == 4.0


class CountingSemantic:
    def __init__(self) -> None:
        self.calls = 0

    def search(self, query, *, top_k, filters):
        self.calls += 1
        return RetrievalResult(query=query, top_k=top_k, filters=filters, matches=[])


def test_exact_date_query_uses_strong_lexical_fast_path() -> None:
    chunks = [
        ChunkRecord(
            chunk_id="pilot",
            text="Pilot onboarding moved from 12 February to 16 February after security review.",
            token_count=11,
            metadata={},
        )
    ]
    semantic = CountingSemantic()
    retriever = HybridRetriever(
        Settings(
            retrieval_candidate_k=5,
            lexical_fast_path_threshold=0.1,
            adaptive_hybrid_search=True,
        ),
        semantic=semantic,
        lexical=BM25Retriever(chunks),
    )

    result = retriever.search(
        "Why did pilot onboarding move from 12 February to 16 February?", top_k=3
    )

    assert result.matches[0].chunk_id == "pilot"
    assert semantic.calls == 0


def test_ambiguous_query_still_uses_semantic_search() -> None:
    chunks = [ChunkRecord(chunk_id="a", text="project risk", token_count=2, metadata={})]
    semantic = CountingSemantic()
    retriever = HybridRetriever(
        Settings(adaptive_hybrid_search=True),
        semantic=semantic,
        lexical=BM25Retriever(chunks),
    )

    retriever.search("What should I worry about?", top_k=3)

    assert semantic.calls == 1


def test_high_confidence_multiterm_query_uses_lexical_fast_path() -> None:
    chunks = [
        ChunkRecord(
            chunk_id="api",
            text="API feature work API feature work owner deadline completed",
            token_count=9,
            metadata={},
        )
    ]
    semantic = CountingSemantic()
    retriever = HybridRetriever(
        Settings(
            adaptive_hybrid_search=True,
            lexical_only_threshold=0.1,
        ),
        semantic=semantic,
        lexical=BM25Retriever(chunks),
    )

    retriever.search("Who owned API feature work and was it completed?", top_k=3)

    assert semantic.calls == 0
