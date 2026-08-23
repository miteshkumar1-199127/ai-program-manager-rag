# AI Program Manager — Project Submission

## Executive summary

AI Program Manager is an evidence-grounded RAG application that lets a delivery leader ask natural-language questions about project commitments, owners, deadlines, decisions, scope changes, risks, and completion evidence. The working demonstration uses the synthetic Project Northstar portfolio and is designed so additional projects can be isolated in separate Pinecone namespaces.

## Project overview

The application implements an offline indexing pipeline and an online question-answering pipeline.

`Documents → validation → normalization → structure-aware chunks → Nebius embeddings → Pinecone`

`Question → adaptive hybrid retrieval → authority-aware reranking → adjacent context → Nebius grounded answer → citation validation → Streamlit UI`

The user experience is delivered through an enterprise-style Streamlit workspace with an executive overview, project brief, project selector, conversational interface, source evidence, caveats, and retrieval diagnostics.

## Modular project architecture

![Modular RAG architecture](modular_architecture.png)

## Dataset

- 25 synthetic documents for Project Northstar / Pulse Insights.
- Four source families: planning records, meeting transcripts, approved minutes, and weekly/launch status reports.
- 58 structure-aware chunks.
- Synthetic scenario spans 5 January through 27 February 2026.
- Gold evaluation questions are stored outside the searchable corpus.

The corpus intentionally includes changing dates, parent commitments and corrective subtasks, tentative planning language, informal transcript statements, approved decisions, later status updates, deferred scope, and missing ownership.

## Technology

- LangChain core and OpenAI-compatible adapters
- Nebius Token Factory: `Qwen/Qwen3-Embedding-8B` at 1024 dimensions
- Pinecone serverless index: `commitlens`; namespace: `project-northstar`
- Local BM25, reciprocal-rank fusion, deterministic authority-aware reranking
- Nebius chat model: `Qwen/Qwen3-30B-A3B-Instruct-2507`
- Streamlit UI, Pydantic models, Pytest

## Agent instruction used

```text
You are the AI Program Manager, a project commitment analyst.
Answer only from the supplied evidence. Never use outside knowledge.
Distinguish a planned commitment, an approved commitment, a later modification,
and completion. A passed due date is not proof of completion.
Do not conflate the owner of a corrective subtask with the owner of the parent
commitment. State both roles when the evidence distinguishes them.
Prefer approved records for baselines and later status evidence for subsequent state.
If evidence conflicts, explain the conflict. If it is insufficient, say so.
Return one JSON object with exactly these keys:
status (answered or insufficient_evidence), answer (string), citations (array of
objects with chunk_id and source), and caveats (array of strings).
Every factual answer must cite one or more supplied chunk IDs. Do not invent IDs.
Keep the answer under 120 words, use at most four citations, and keep caveats brief.
```

## Major iterations

1. Implemented lightweight recursive loaders for Markdown, text, PDF, and DOCX.
2. Added JSON metadata sidecars, validation, normalization, authority labels, and provenance.
3. Replaced a retired Nebius embedding model with the live Qwen embedding model and aligned Pinecone to 1024 dimensions.
4. Started with semantic retrieval, then added BM25 for exact names, dates, IDs, and phrases.
5. Added stop-word removal and reciprocal-rank fusion after generic terms distorted results.
6. Added authority-aware reranking and topic-term coverage.
7. Added adjacent context after the first chatbot version confused Daniel's parent API ownership with Omar's defect-fix ownership.
8. Added citation validation, greeting routing, retries, session caching, and adaptive lexical fast paths.
9. Reworked the Streamlit demonstration into a portfolio-oriented enterprise interface.

## Retrieval approaches tried and observed performance

This comparison is based on targeted smoke questions used during development, not a formal RAG evaluation framework.

| Iteration | What worked | What did not work | Adjustment |
|---|---|---|---|
| Semantic search only | Found conceptually related status updates even when wording differed. | Exact ownership tables, dates, and commitment IDs were not consistently near the top. | Added a lexical BM25 channel. |
| BM25 only | Strong for names, IDs, dates, and phrases such as “API feature complete.” | Common words such as “who,” “owns,” and “due” could over-rank unrelated chunks; drafts could match exact words. | Removed stop words and retained source authority. |
| Initial hybrid fusion | Combined thematic and exact-term evidence; records found by both channels moved upward. | Raw semantic and BM25 scores were incompatible, and generic overlap still produced noise. | Used reciprocal-rank fusion instead of mixing raw scores. |
| Authority-aware reranking | Promoted approved minutes and status reports over tentative drafts. | An early weighting over-promoted a recent Safari item for an API ownership question. | Increased topic-term coverage and separated intent words from subject words. |
| Query-aware context expansion | Connected a retrieved deadline-change section to its adjacent commitment table. This corrected the model's initial mistake of assigning the whole API commitment to Omar instead of Daniel. | Expanding every neighbor increased prompt size and latency. | Added only the most query-relevant neighbor and capped total context. |
| Adaptive hybrid retrieval | Exact/high-confidence questions skip the embedding call, while ambiguous questions retain full hybrid search. | Hosted answer generation remains the main cold-start latency. | Added session caching and concise answer instructions. |

Observed latency for the API ownership smoke question improved from roughly 21 seconds in the early full pipeline to about 6.5 seconds after candidate reduction, context caps, adaptive retrieval, concise generation, and caching. Repeated questions in the same session return from cache almost immediately.

## Learnings and observations

- Retrieval quality depends as much on authority and time as semantic similarity.
- Exact-term search remains essential for IDs, owners, dates, and scope language.
- Chunk boundaries can separate a decision from its ownership table; adjacent expansion fixed a real answer failure.
- A passed deadline must never be treated as completion evidence.
- Provider model catalogs change; adapters and dimension validation prevent silent incompatibility.
- Strict citation validation is necessary because structured JSON alone does not prevent invented citations.
- Adaptive retrieval reduced cold latency while preserving full hybrid search for ambiguous questions.
- A synthetic corpus is most useful when it contains contradictions, changed commitments, informal claims, and incomplete ownership—not only clean happy-path facts.

## Limitations

- Only one synthetic project is currently indexed.
- Retrieval behavior was checked with targeted development questions rather than a formal RAG evaluation methodology.
- The app does not yet ingest documents continuously or delete stale vectors automatically.
- BM25 is in memory and intended for demonstration scale.
- Answer faithfulness is guarded by citations but is not yet scored through a formal evaluation framework.
