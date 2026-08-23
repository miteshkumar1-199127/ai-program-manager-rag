from __future__ import annotations

import re
from collections import Counter
from datetime import date
from typing import Any, Literal

from .models import LoadedSource, ValidationIssue, ValidationReport


BASE_REQUIRED = {"document_id", "document_type", "title", "date"}
TYPE_REQUIRED: dict[str, set[str]] = {
    "approved_charter": {"author", "status"},
    "approved_minutes": {"approved_date", "status"},
    "directory": {"author", "status"},
    "launch_status": {"author"},
    "meeting_transcript": {"meeting", "participants"},
    "planning_draft": {"author", "status"},
    "risk_register": {"author", "status"},
    "weekly_status": {"author", "reporting_period"},
}
ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*-[A-Z0-9]+$")


class MetadataValidator:
    """Validate source metadata without changing it."""

    def validate(self, sources: list[LoadedSource]) -> ValidationReport:
        issues: list[ValidationIssue] = []
        id_counts = Counter(
            str(source.metadata.get("document_id"))
            for source in sources
            if source.metadata.get("document_id")
        )

        for source in sources:
            metadata = source.metadata
            document_type = metadata.get("document_type")
            required = BASE_REQUIRED | TYPE_REQUIRED.get(str(document_type), set())
            for field in sorted(required):
                if _missing(metadata.get(field)):
                    issues.append(self._issue(
                        source, field, "required_field_missing",
                        f"{field} is required for {document_type or 'all documents'}", "error"
                    ))

            if document_type and document_type not in TYPE_REQUIRED:
                issues.append(self._issue(
                    source, "document_type", "unknown_document_type",
                    f"No type-specific validation rules exist for {document_type}", "warning"
                ))

            document_id = metadata.get("document_id")
            if document_id and not ID_PATTERN.fullmatch(str(document_id)):
                issues.append(self._issue(
                    source, "document_id", "invalid_document_id",
                    "document_id must use uppercase PREFIX-VALUE format", "error"
                ))
            if document_id and id_counts[str(document_id)] > 1:
                issues.append(self._issue(
                    source, "document_id", "duplicate_document_id",
                    f"document_id {document_id} occurs {id_counts[str(document_id)]} times", "error"
                ))

            for field in ("date", "approved_date"):
                value = metadata.get(field)
                if value and not _is_iso_date(value):
                    issues.append(self._issue(
                        source, field, "invalid_date",
                        f"{field} must be an ISO date in YYYY-MM-DD format", "error"
                    ))

            if document_type == "approved_minutes" and metadata.get("status") != "approved":
                issues.append(self._issue(
                    source, "status", "minutes_not_approved",
                    "approved_minutes must have status=approved", "error"
                ))
            participants = metadata.get("participants")
            if document_type == "meeting_transcript" and participants is not None:
                if not isinstance(participants, list) or not participants:
                    issues.append(self._issue(
                        source, "participants", "invalid_participants",
                        "participants must be a non-empty list", "error"
                    ))

            for field in ("author", "status"):
                if field not in required and _missing(metadata.get(field)):
                    issues.append(self._issue(
                        source, field, "optional_field_missing",
                        f"{field} is absent but not required for {document_type}", "warning"
                    ))

        invalid_paths = {issue.path for issue in issues if issue.severity == "error"}
        errors = sum(issue.severity == "error" for issue in issues)
        warnings = len(issues) - errors
        return ValidationReport(
            checked=len(sources),
            valid=len(sources) - len(invalid_paths),
            invalid=len(invalid_paths),
            errors=errors,
            warnings=warnings,
            issues=issues,
        )

    @staticmethod
    def _issue(
        source: LoadedSource,
        field: str,
        code: str,
        message: str,
        severity: Literal["error", "warning"],
    ) -> ValidationIssue:
        return ValidationIssue(
            path=source.relative_path,
            field=field,
            code=code,
            message=message,
            severity=severity,
        )


def _missing(value: Any) -> bool:
    return value is None or value == "" or value == []


def _is_iso_date(value: Any) -> bool:
    try:
        parsed = date.fromisoformat(str(value))
    except ValueError:
        return False
    return parsed.isoformat() == str(value)
