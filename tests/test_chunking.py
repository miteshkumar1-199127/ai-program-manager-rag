from pathlib import Path

from langchain_core.documents import Document

from commitlens.ingestion.chunking import StructureAwareChunker
from commitlens.ingestion.models import LoadedSource


def make_source(text: str, document_type: str = "meeting_transcript") -> LoadedSource:
    metadata = {
        "document_id": "TRN-001",
        "document_type": document_type,
        "title": "Kickoff",
        "date": "2026-01-09",
        "source": "meeting.md",
    }
    return LoadedSource(
        path=Path("meeting.md"),
        relative_path="meeting.md",
        source_hash="abc",
        metadata=metadata,
        documents=[Document(page_content=text, metadata=metadata)],
    )


def test_preserves_sections_and_speaker_turns() -> None:
    text = """# Transcript

**09:00 Maya:** We will ship Friday.

**09:01 Daniel:** I own the API work.

## Decisions

- Daniel owns the API work.
"""
    chunks, report = StructureAwareChunker(target_tokens=30, max_tokens=50, overlap_tokens=5).chunk([
        make_source(text)
    ])

    assert report.chunks >= 2
    assert chunks[0].metadata["section_path"] == "Transcript"
    assert chunks[-1].metadata["section_path"] == "Transcript > Decisions"
    assert all(chunk.chunk_id.startswith("TRN-001:") for chunk in chunks)


def test_oversized_block_uses_overlap_and_respects_ceiling_for_body() -> None:
    text = "# Notes\n\n" + "commitment " * 100
    chunker = StructureAwareChunker(target_tokens=20, max_tokens=30, overlap_tokens=5)
    chunks, _ = chunker.chunk([make_source(text, "planning_draft")])

    assert len(chunks) > 1
    # Prefix provenance adds a small fixed amount beyond the body ceiling.
    assert all(chunk.token_count <= 45 for chunk in chunks)


def test_chunk_ids_are_deterministic() -> None:
    source = make_source("# Notes\n\nA stable commitment.")
    chunker = StructureAwareChunker()

    first, _ = chunker.chunk([source])
    second, _ = chunker.chunk([source])

    assert [chunk.chunk_id for chunk in first] == [chunk.chunk_id for chunk in second]
