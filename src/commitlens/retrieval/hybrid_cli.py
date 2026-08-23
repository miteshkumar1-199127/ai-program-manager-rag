from __future__ import annotations

import argparse
import sys

from commitlens.config import Settings

from .hybrid import HybridRetriever


def main() -> int:
    parser = argparse.ArgumentParser(description="Hybrid-search CommitLens")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=None)
    args = parser.parse_args()

    result = HybridRetriever(Settings()).search(args.query, top_k=args.top_k)
    print(f"Query: {result.query}")
    print(f"Matches: {len(result.matches)}")
    for rank, match in enumerate(result.matches, start=1):
        source = match.metadata.get("source", "unknown")
        section = match.metadata.get("section_path", "")
        channels = "+".join(match.retrieval_sources)
        print(f"{rank}. rrf={match.score:.5f} via={channels} source={source} section={section}")
        print(f"   {match.text[:240].replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
