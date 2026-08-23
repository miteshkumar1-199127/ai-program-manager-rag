from commitlens.ingestion.embedding import embed_chunks
from commitlens.ingestion.models import ChunkRecord


class FakeEmbeddings:
    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.calls: list[list[str]] = []

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [[float(len(text))] * self.dimension for text in texts]


def chunks(count: int) -> list[ChunkRecord]:
    return [
        ChunkRecord(chunk_id=f"doc:{index}", text=f"text {index}", token_count=2, metadata={})
        for index in range(count)
    ]


def test_embeddings_are_batched_and_keep_provenance() -> None:
    client = FakeEmbeddings(3)
    records, report = embed_chunks(
        chunks(5), client, model="test-model", expected_dimension=3, batch_size=2
    )

    assert [len(call) for call in client.calls] == [2, 2, 1]
    assert report.chunks == 5
    assert report.batches == 3
    assert records[0].chunk_id == "doc:0"
    assert records[0].text == "text 0"


def test_dimension_mismatch_is_rejected() -> None:
    client = FakeEmbeddings(2)
    try:
        embed_chunks(chunks(1), client, model="test-model", expected_dimension=3)
    except ValueError as exc:
        assert "dimension 2" in str(exc)
    else:
        raise AssertionError("Expected dimension mismatch")
