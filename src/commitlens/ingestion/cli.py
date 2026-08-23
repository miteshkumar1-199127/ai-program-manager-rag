from __future__ import annotations

import argparse
import sys
from pathlib import Path

from commitlens.config import Settings

from .chunking import StructureAwareChunker, write_chunks
from .loader import CorpusLoader, write_report
from .metadata import NebiusMetadataExtractor
from .normalization import MetadataNormalizer
from .validation import MetadataValidator


def main() -> int:
    parser = argparse.ArgumentParser(description="Load CommitLens source documents")
    parser.add_argument("--corpus", type=Path, default=None)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()

    settings = Settings()
    corpus = args.corpus or settings.corpus_dir
    extractor = None
    if settings.nebius_api_key and settings.metadata_model:
        extractor = NebiusMetadataExtractor(settings)

    loader = CorpusLoader(corpus, metadata_extractor=extractor)
    sources, report = loader.load(strict=args.strict)
    report_path = args.report or settings.ingestion_artifact_dir / "load_report.json"
    write_report(report, report_path)
    validation = MetadataValidator().validate(sources)
    validation_path = settings.ingestion_artifact_dir / "validation_report.json"
    write_report(validation, validation_path)
    normalized_sources, normalization = MetadataNormalizer().normalize(sources)
    normalization_path = settings.ingestion_artifact_dir / "normalization_report.json"
    write_report(normalization, normalization_path)
    chunks, chunking = StructureAwareChunker().chunk(normalized_sources)
    chunking_path = settings.ingestion_artifact_dir / "chunking_report.json"
    chunks_path = settings.ingestion_artifact_dir / "chunks.jsonl"
    write_report(chunking, chunking_path)
    write_chunks(chunks, chunks_path)

    print(f"Discovered: {report.discovered}")
    print(f"Loaded: {report.loaded}")
    print(f"Failed: {report.failed}")
    print(f"Metadata valid: {validation.valid}")
    print(f"Metadata invalid: {validation.invalid}")
    print(f"Validation warnings: {validation.warnings}")
    print(f"Metadata normalized: {normalization.processed}")
    print(f"Chunks created: {chunking.chunks}")
    print(f"Report: {report_path}")
    print(f"Validation report: {validation_path}")
    print(f"Normalization report: {normalization_path}")
    print(f"Chunking report: {chunking_path}")
    print(f"Chunk artifact: {chunks_path}")
    return 1 if report.failed or validation.invalid else 0


if __name__ == "__main__":
    sys.exit(main())
