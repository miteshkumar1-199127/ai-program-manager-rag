from __future__ import annotations

import argparse
import sys
from pathlib import Path

from commitlens.config import Settings

from .retrieval import evaluate, write_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate CommitLens retrieval")
    parser.add_argument("--questions", type=Path, default=Path("evaluation/questions.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/evaluation/retrieval_report.json"))
    args = parser.parse_args()

    report = evaluate(Settings(), args.questions)
    write_report(report, args.output)
    print(f"Questions: {report['question_count']}")
    for name, value in report["metrics"].items():
        print(f"{name}: {value:.3f}")
    print(f"Report: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
