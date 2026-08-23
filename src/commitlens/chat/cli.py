from __future__ import annotations

import argparse
import sys

from commitlens.config import Settings

from .grounding import CommitLensChatbot


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask the AI Program Manager")
    parser.add_argument("question")
    args = parser.parse_args()

    response = CommitLensChatbot(Settings()).ask(args.question)
    print(f"Status: {response.answer.status}")
    print(response.answer.answer)
    if response.answer.caveats:
        print("Caveats:")
        for caveat in response.answer.caveats:
            print(f"- {caveat}")
    print("Sources:")
    for citation in response.answer.citations:
        print(f"- {citation.chunk_id} | {citation.source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
