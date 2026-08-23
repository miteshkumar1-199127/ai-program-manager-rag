from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .discovery import discover_sources
from .extractors import extract
from .metadata import (
    PROMPT_VERSION,
    SCHEMA_VERSION,
    MetadataExtractor,
    load_current_sidecar,
    missing_business_fields,
    save_sidecar,
    sidecar_path,
)
from .models import LoadFailure, LoadedSource, LoadReport, SidecarMetadata


class CorpusLoader:
    def __init__(self, corpus_root: Path, metadata_extractor: MetadataExtractor | None = None) -> None:
        self.corpus_root = corpus_root.resolve()
        self.metadata_extractor = metadata_extractor

    def load(self, *, strict: bool = False) -> tuple[list[LoadedSource], LoadReport]:
        paths = discover_sources(self.corpus_root)
        loaded: list[LoadedSource] = []
        failures: list[LoadFailure] = []

        for path in paths:
            try:
                loaded.append(self._load_one(path))
            except Exception as exc:  # per-file isolation is intentional
                failure = LoadFailure(
                    path=path.relative_to(self.corpus_root).as_posix(),
                    error_type=type(exc).__name__,
                    message=str(exc),
                )
                failures.append(failure)
                if strict:
                    raise RuntimeError(f"Failed to load {failure.path}: {failure.message}") from exc

        report = LoadReport(
            corpus_root=str(self.corpus_root),
            discovered=len(paths),
            loaded=len(loaded),
            failed=len(failures),
            documents=[
                {
                    "path": item.relative_path,
                    "document_id": item.metadata.get("document_id"),
                    "units": len(item.documents),
                    "warnings": item.warnings,
                }
                for item in loaded
            ],
            failures=failures,
        )
        return loaded, report

    def _load_one(self, path: Path) -> LoadedSource:
        source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        documents, explicit_metadata, warnings = extract(path)
        relative_path = path.relative_to(self.corpus_root).as_posix()
        metadata = dict(explicit_metadata)
        missing = missing_business_fields(metadata)

        if missing:
            if self.metadata_extractor is None:
                warnings.append(
                    "LLM metadata enrichment deferred; missing optional or type-dependent fields: "
                    + ", ".join(missing)
                )
            else:
                sidecar = load_current_sidecar(
                    sidecar_path(path), source_hash=source_hash, model=self.metadata_extractor.model_name
                )
                if sidecar is None:
                    combined_text = "\n\n".join(document.page_content for document in documents)
                    inferred = self.metadata_extractor.extract(
                        filename=path.name,
                        content=combined_text,
                        missing_fields=missing,
                    )
                    sidecar = SidecarMetadata(
                        **inferred.model_dump(),
                        source_hash=source_hash,
                        schema_version=SCHEMA_VERSION,
                        prompt_version=PROMPT_VERSION,
                        model=self.metadata_extractor.model_name,
                    )
                    save_sidecar(sidecar_path(path), sidecar)
                inferred_values = sidecar.model_dump()
                for field in missing:
                    if inferred_values.get(field) not in (None, ""):
                        metadata[field] = inferred_values[field]
                metadata.update({
                    "metadata_source": sidecar.metadata_source,
                    "review_status": sidecar.review_status,
                    "field_confidence": sidecar.field_confidence,
                })
                warnings.extend(sidecar.warnings)

        if not metadata.get("document_id"):
            digest = hashlib.sha256(f"{relative_path}:{source_hash}".encode("utf-8")).hexdigest()[:12]
            metadata["document_id"] = f"AUTO-{digest.upper()}"
            metadata["document_id_source"] = "system_generated"

        common = {
            **metadata,
            "source": relative_path,
            "source_hash": source_hash,
            "file_type": path.suffix.lower().lstrip("."),
        }
        for document in documents:
            document.metadata = {**common, **document.metadata}

        return LoadedSource(
            path=path,
            relative_path=relative_path,
            source_hash=source_hash,
            metadata=common,
            documents=documents,
            warnings=warnings,
        )


def write_report(report: Any, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
