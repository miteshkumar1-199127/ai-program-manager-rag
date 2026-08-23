from pathlib import Path

from langchain_core.documents import Document

from commitlens.ingestion.models import LoadedSource
from commitlens.ingestion.validation import MetadataValidator


def source(path: str, metadata: dict) -> LoadedSource:
    return LoadedSource(
        path=Path(path),
        relative_path=path,
        source_hash="abc",
        metadata=metadata,
        documents=[Document(page_content="text")],
    )


def test_type_specific_rules_accept_transcript_without_author_or_status() -> None:
    report = MetadataValidator().validate([source("meeting.md", {
        "document_id": "TRN-001",
        "document_type": "meeting_transcript",
        "title": "Kickoff",
        "date": "2026-01-09",
        "meeting": "kickoff",
        "participants": ["Maya Chen"],
    })])

    assert report.valid == 1
    assert report.errors == 0
    assert report.warnings == 2


def test_duplicate_ids_and_invalid_dates_are_errors() -> None:
    metadata = {
        "document_id": "MIN-001",
        "document_type": "approved_minutes",
        "title": "Minutes",
        "date": "01/09/2026",
        "approved_date": "2026-01-10",
        "status": "approved",
    }
    report = MetadataValidator().validate([
        source("one.md", metadata),
        source("two.md", metadata),
    ])

    assert report.invalid == 2
    assert {issue.code for issue in report.issues if issue.severity == "error"} == {
        "duplicate_document_id",
        "invalid_date",
    }
