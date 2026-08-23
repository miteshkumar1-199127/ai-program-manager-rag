from pathlib import Path

from commitlens.ingestion.discovery import discover_sources
from commitlens.ingestion.loader import CorpusLoader


def test_discovery_is_recursive_and_excludes_non_sources(tmp_path: Path) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "source.md").write_text("# Source", encoding="utf-8")
    (tmp_path / "README.md").write_text("ignore", encoding="utf-8")
    (tmp_path / "source.pdf.metadata.json").write_text("{}", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"png")

    assert discover_sources(tmp_path) == [nested / "source.md"]


def test_markdown_front_matter_loads_without_llm(tmp_path: Path) -> None:
    source = tmp_path / "meeting.md"
    source.write_text(
        """---
document_id: MIN-001
document_type: approved_minutes
title: Meeting
date: 2026-01-01
status: approved
author: Maya Chen
---
# Decision
Ship it.
""",
        encoding="utf-8",
    )

    loaded, report = CorpusLoader(tmp_path).load()

    assert report.loaded == 1
    assert report.failed == 0
    assert loaded[0].metadata["document_id"] == "MIN-001"
    assert loaded[0].documents[0].metadata["source"] == "meeting.md"
    assert "# Decision" in loaded[0].documents[0].page_content


def test_markdown_front_matter_preserves_lists(tmp_path: Path) -> None:
    source = tmp_path / "meeting.md"
    source.write_text(
        """---
document_id: TRN-001
document_type: meeting_transcript
title: Meeting
date: 2026-01-01
meeting: kickoff
participants: [Maya Chen, Daniel Ortiz]
---
# Transcript
""",
        encoding="utf-8",
    )

    loaded, _ = CorpusLoader(tmp_path).load()

    assert loaded[0].metadata["participants"] == ["Maya Chen", "Daniel Ortiz"]


def test_incomplete_metadata_is_loaded_with_deferred_enrichment(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("Launch notes", encoding="utf-8")

    loaded, report = CorpusLoader(tmp_path).load()

    assert len(loaded) == 1
    assert report.failed == 0
    assert loaded[0].metadata["document_id"].startswith("AUTO-")
    assert "LLM metadata enrichment deferred" in loaded[0].warnings[0]
