from pathlib import Path

from langchain_core.documents import Document

from commitlens.ingestion.models import LoadedSource
from commitlens.ingestion.normalization import MetadataNormalizer


def test_normalizes_aliases_authority_and_reporting_period() -> None:
    source = LoadedSource(
        path=Path("status.md"),
        relative_path="status.md",
        source_hash="abc",
        metadata={
            "document_id": "STA-001",
            "document_type": "Weekly Status",
            "title": "Status",
            "date": "2026-01-16",
            "status": "In Progress",
            "author": "Maya",
            "reporting_period": "2026-01-12/2026-01-16",
        },
        documents=[Document(page_content="text", metadata={"page_number": 1})],
    )

    normalized, report = MetadataNormalizer().normalize([source])
    metadata = normalized[0].metadata

    assert metadata["document_type"] == "weekly_status"
    assert metadata["status"] == "in_progress"
    assert metadata["author"] == "Maya Chen"
    assert metadata["authority_rank"] == 3
    assert metadata["authority_label"] == "status_report"
    assert metadata["period_start"] == "2026-01-12"
    assert metadata["period_end"] == "2026-01-16"
    assert normalized[0].documents[0].metadata["page_number"] == 1
    assert report.alias_replacements == 1
