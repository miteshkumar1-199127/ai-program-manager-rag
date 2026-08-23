from __future__ import annotations

import argparse
import sys
from pathlib import Path

from commitlens.config import Settings

from .loader import write_report
from .pinecone_store import read_embeddings, store_embeddings


def main() -> int:
    parser = argparse.ArgumentParser(description="Store CommitLens vectors in Pinecone")
    parser.add_argument("--embeddings", type=Path, default=None)
    args = parser.parse_args()

    settings = Settings()
    embeddings_path = args.embeddings or settings.ingestion_artifact_dir / "embedded_chunks.jsonl"
    report_path = settings.ingestion_artifact_dir / "storage_report.json"
    records = read_embeddings(embeddings_path)
    report = store_embeddings(records, settings)
    write_report(report, report_path)

    print(f"Pinecone project label: {report.project_label}")
    print(f"Index: {report.index_name}")
    print(f"Namespace: {report.namespace}")
    print(f"Index created: {report.index_created}")
    print(f"Vectors attempted: {report.attempted}")
    print(f"Vectors verified: {report.stored}")
    print(f"Storage report: {report_path}")
    return 0 if report.stored >= report.attempted else 1


if __name__ == "__main__":
    sys.exit(main())
