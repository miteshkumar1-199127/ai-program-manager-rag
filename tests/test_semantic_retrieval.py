from types import SimpleNamespace

from commitlens.config import Settings
from commitlens.retrieval.models import QueryFilters
from commitlens.retrieval.semantic import SemanticRetriever, build_pinecone_filter


class FakeEmbedder:
    def embed_query(self, text: str) -> list[float]:
        return [0.1, 0.2, 0.3]


class FakeIndex:
    def __init__(self) -> None:
        self.kwargs = {}

    def query(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            matches=[
                SimpleNamespace(
                    id="MIN-001:0001",
                    score=0.91,
                    metadata={"text": "Daniel owns the API.", "source": "minutes.md"},
                )
            ]
        )


def test_builds_combined_metadata_filter() -> None:
    result = build_pinecone_filter(
        QueryFilters(
            document_types=["approved_minutes"],
            statuses=["approved"],
            date_from="2026-01-01",
        )
    )

    assert result == {
        "$and": [
            {"document_type": {"$in": ["approved_minutes"]}},
            {"status": {"$in": ["approved"]}},
            {"document_date": {"$gte": "2026-01-01"}},
        ]
    }


def test_semantic_search_maps_pinecone_matches() -> None:
    index = FakeIndex()
    settings = Settings(
        embedding_dimension=3,
        retrieval_top_k=4,
        pinecone_api_key=None,
    )
    result = SemanticRetriever(settings, embedder=FakeEmbedder(), index=index).search(
        "Who owns the API?"
    )

    assert result.matches[0].chunk_id == "MIN-001:0001"
    assert result.matches[0].text == "Daniel owns the API."
    assert index.kwargs["namespace"] == "project-northstar"
    assert index.kwargs["top_k"] == 4
    assert index.kwargs["include_metadata"] is True
