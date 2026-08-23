from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from commitlens.config import Settings
from commitlens.retrieval.reranker import EvidenceReranker


def load_questions(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def unique_ranked_sources(matches) -> list[str]:
    sources: list[str] = []
    seen: set[str] = set()
    for match in matches:
        source = str(match.metadata.get("source", ""))
        if source and source not in seen:
            sources.append(source)
            seen.add(source)
    return sources


def score_sources(ranked: list[str], relevant: list[str], *, k: int = 5) -> dict[str, float]:
    top = ranked[:k]
    relevant_set = set(relevant)
    hits = [1 if source in relevant_set else 0 for source in top]
    hit_at_k = 1.0 if any(hits) else 0.0
    recall_at_k = len(relevant_set & set(top)) / len(relevant_set) if relevant_set else 0.0
    reciprocal_rank = 0.0
    for rank, source in enumerate(top, start=1):
        if source in relevant_set:
            reciprocal_rank = 1.0 / rank
            break
    dcg = sum(hit / math.log2(rank + 1) for rank, hit in enumerate(hits, start=1))
    ideal_hits = min(len(relevant_set), k)
    ideal_dcg = sum(1 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    ndcg = dcg / ideal_dcg if ideal_dcg else 0.0
    return {
        "hit_at_5": hit_at_k,
        "recall_at_5": recall_at_k,
        "mrr_at_5": reciprocal_rank,
        "ndcg_at_5": ndcg,
    }


def evaluate(settings: Settings, questions_path: Path) -> dict[str, Any]:
    retriever = EvidenceReranker(settings)
    results: list[dict[str, Any]] = []
    for item in load_questions(questions_path):
        retrieval = retriever.search(item["question"], top_k=5)
        ranked_sources = unique_ranked_sources(retrieval.matches)
        scores = score_sources(ranked_sources, item["relevant_sources"], k=5)
        results.append(
            {
                **item,
                "retrieved_sources": ranked_sources[:5],
                **scores,
            }
        )

    metrics = {
        name: sum(result[name] for result in results) / len(results)
        for name in ("hit_at_5", "recall_at_5", "mrr_at_5", "ndcg_at_5")
    }
    return {"question_count": len(results), "metrics": metrics, "results": results}


def write_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
