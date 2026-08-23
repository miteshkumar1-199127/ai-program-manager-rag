from __future__ import annotations

import argparse
import sys

from commitlens.config import Settings

from .semantic import SemanticRetriever


def main() -> int:
    parser = argparse.ArgumentParser(description="Search CommitLens in Pinecone")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=None)
    args = parser.parse_args()

    result = SemanticRetriever(Settings()).search(args.query, top_k=args.top_k)
    print(f"Query: {result.query}")
    print(f"Matches: {len(result.matches)}")
    for rank, match in enumerate(result.matches, start=1):
        source = match.metadata.get("source", "unknown")
        section = match.metadata.get("section_path", "")
        print(f"{rank}. score={match.score:.4f} source={source} section={section}")
        print(f"   {match.text[:240].replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
