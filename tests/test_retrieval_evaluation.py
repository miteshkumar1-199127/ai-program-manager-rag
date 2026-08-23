from commitlens.evaluation.retrieval import score_sources, unique_ranked_sources
from commitlens.retrieval.models import RetrievedChunk


def test_source_metrics() -> None:
    scores = score_sources(["wrong.md", "gold-a.md", "gold-b.md"], ["gold-a.md", "gold-b.md"])

    assert scores["hit_at_5"] == 1.0
    assert scores["recall_at_5"] == 1.0
    assert scores["mrr_at_5"] == 0.5
    assert 0 < scores["ndcg_at_5"] < 1


def test_unique_ranked_sources_deduplicates_chunks() -> None:
    matches = [
        RetrievedChunk(chunk_id="a:1", score=1, text="", metadata={"source": "a.md"}),
        RetrievedChunk(chunk_id="a:2", score=.9, text="", metadata={"source": "a.md"}),
        RetrievedChunk(chunk_id="b:1", score=.8, text="", metadata={"source": "b.md"}),
    ]

    assert unique_ranked_sources(matches) == ["a.md", "b.md"]
