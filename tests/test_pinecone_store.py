from commitlens.ingestion.models import EmbeddedChunk
from commitlens.ingestion.pinecone_store import pinecone_metadata


def test_pinecone_metadata_keeps_text_and_supported_values() -> None:
    record = EmbeddedChunk(
        chunk_id="DOC:1",
        values=[0.1, 0.2],
        text="A cited commitment.",
        metadata={
            "status": "approved",
            "rank": 4,
            "participants": ["Maya", "Daniel"],
            "missing": None,
            "position": {"page": 2},
        },
    )

    metadata = pinecone_metadata(record)

    assert metadata["text"] == "A cited commitment."
    assert metadata["participants"] == ["Maya", "Daniel"]
    assert metadata["position"] == '{"page": 2}'
    assert "missing" not in metadata
