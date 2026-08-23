from __future__ import annotations

import argparse
import sys
from pathlib import Path

from commitlens.config import Settings

from .embedding import embed_chunks, nebius_embeddings, read_chunks, write_embeddings
from .loader import write_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Embed CommitLens chunks with Nebius")
    parser.add_argument("--chunks", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    settings = Settings()
    chunks_path = args.chunks or settings.ingestion_artifact_dir / "chunks.jsonl"
    output_path = args.output or settings.ingestion_artifact_dir / "embedded_chunks.jsonl"
    report_path = settings.ingestion_artifact_dir / "embedding_report.json"

    chunks = read_chunks(chunks_path)
    records, report = embed_chunks(
        chunks,
        nebius_embeddings(settings),
        model=settings.nebius_embedding_model,
        expected_dimension=settings.embedding_dimension,
        batch_size=settings.embedding_batch_size,
    )
    write_embeddings(records, output_path)
    write_report(report, report_path)

    print(f"Chunks embedded: {report.chunks}")
    print(f"Embedding model: {report.model}")
    print(f"Vector dimension: {report.dimension}")
    print(f"Batches: {report.batches}")
    print(f"Embedding artifact: {output_path}")
    print(f"Embedding report: {report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
