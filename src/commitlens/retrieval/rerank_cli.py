from __future__ import annotations

import argparse
import sys

from commitlens.config import Settings

from .reranker import EvidenceReranker


def main() -> int:
    parser = argparse.ArgumentParser(description="Retrieve and rerank CommitLens evidence")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=None)
    args = parser.parse_args()

    result = EvidenceReranker(Settings()).search(args.query, top_k=args.top_k)
    print(f"Query: {result.query}")
    print(f"Matches: {len(result.matches)}")
    for rank, match in enumerate(result.matches, start=1):
        source = match.metadata.get("source", "unknown")
        section = match.metadata.get("section_path", "")
        reasons = ", ".join(match.rerank_reasons) or "base retrieval relevance"
        print(
            f"{rank}. score={match.rerank_score:.4f} "
            f"source={source} section={section} reasons={reasons}"
        )
        print(f"   {match.text[:240].replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
