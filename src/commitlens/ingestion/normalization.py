from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .models import LoadedSource, NormalizationReport


PERSON_ALIASES = {
    "maya": "Maya Chen",
    "mc": "Maya Chen",
    "daniel": "Daniel Ortiz",
    "dan": "Daniel Ortiz",
    "priya": "Priya Nair",
    "pn": "Priya Nair",
    "elena": "Elena Petrova",
    "ep": "Elena Petrova",
    "marcus": "Marcus Lee",
    "ml": "Marcus Lee",
    "zoe": "Zoe Kim",
    "zk": "Zoe Kim",
    "liam": "Liam O'Connor",
    "loc": "Liam O'Connor",
    "ravi": "Ravinder Singh",
    "ravinder": "Ravinder Singh",
    "rs": "Ravinder Singh",
    "nina": "Nina Shah",
    "ns": "Nina Shah",
    "omar": "Omar Haddad",
    "oh": "Omar Haddad",
}
CANONICAL_PEOPLE = {name.casefold(): name for name in PERSON_ALIASES.values()}

AUTHORITY_BY_TYPE = {
    "approved_charter": (4, "approved_record"),
    "approved_minutes": (4, "approved_record"),
    "launch_status": (3, "status_report"),
    "weekly_status": (3, "status_report"),
    "meeting_transcript": (2, "meeting_record"),
    "directory": (2, "reference"),
    "planning_draft": (1, "planning_draft"),
    "risk_register": (1, "planning_draft"),
}


class MetadataNormalizer:
    """Add consistent retrieval metadata without altering source text."""

    def normalize(self, sources: list[LoadedSource]) -> tuple[list[LoadedSource], NormalizationReport]:
        normalized_sources: list[LoadedSource] = []
        changed = 0
        alias_replacements = 0
        authority_counts: Counter[str] = Counter()

        for source in sources:
            metadata = dict(source.metadata)
            before = dict(metadata)
            document_type = _slug(metadata.get("document_type"))
            if document_type:
                metadata["document_type"] = document_type
            if metadata.get("status"):
                metadata["status"] = _slug(metadata["status"])
            if metadata.get("author"):
                canonical, replaced = _canonical_person(str(metadata["author"]))
                metadata["author"] = canonical
                alias_replacements += replaced

            participants = metadata.get("participants")
            if isinstance(participants, list):
                canonical_participants = []
                for participant in participants:
                    canonical, replaced = _canonical_person(str(participant))
                    canonical_participants.append(canonical)
                    alias_replacements += replaced
                metadata["participants"] = canonical_participants

            rank, label = AUTHORITY_BY_TYPE.get(document_type or "", (0, "unclassified"))
            metadata["authority_rank"] = rank
            metadata["authority_label"] = label
            authority_counts[label] += 1

            if metadata.get("date"):
                metadata["document_date"] = str(metadata["date"])
            reporting_period = metadata.get("reporting_period")
            if reporting_period:
                match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})", str(reporting_period))
                if match:
                    metadata["period_start"] = match.group(1)
                    metadata["period_end"] = match.group(2)

            if metadata != before:
                changed += 1
            documents = []
            for document in source.documents:
                document_copy = document.model_copy(deep=True)
                location_metadata = {
                    key: value for key, value in document.metadata.items()
                    if key not in source.metadata
                }
                document_copy.metadata = {**metadata, **location_metadata}
                documents.append(document_copy)
            normalized_sources.append(LoadedSource(
                path=source.path,
                relative_path=source.relative_path,
                source_hash=source.source_hash,
                metadata=metadata,
                documents=documents,
                warnings=list(source.warnings),
            ))

        return normalized_sources, NormalizationReport(
            processed=len(sources),
            changed=changed,
            authority_counts=dict(authority_counts),
            alias_replacements=alias_replacements,
        )


def _slug(value: Any) -> str | None:
    if value is None:
        return None
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().casefold()).strip("_")


def _canonical_person(value: str) -> tuple[str, int]:
    key = value.strip().casefold()
    canonical = CANONICAL_PEOPLE.get(key) or PERSON_ALIASES.get(key)
    if canonical and canonical != value:
        return canonical, 1
    return canonical or value.strip(), 0
