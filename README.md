# AI Program Manager

AI Program Manager is an evidence-grounded RAG application for delivery leaders. It answers questions about project commitments, owners, deadlines, decisions, scope changes, risks, and verified completion.

The included demonstration uses a synthetic multi-document program called **Project Northstar**, created to launch the fictional Pulse Insights analytics product.

![Modular architecture](submission/modular_architecture.png)

## What it includes

- Recursive ingestion for Markdown, text, PDF, and DOCX
- Metadata validation, normalization, authority ranking, and provenance
- Structure-aware chunking for headings, tables, bullets, and speaker turns
- Nebius Token Factory embeddings and grounded generation
- Pinecone serverless vector storage
- Local BM25 exact-term retrieval
- Adaptive hybrid search and reciprocal-rank fusion
- Authority- and topic-aware evidence reranking
- Adjacent context expansion and strict citation validation
- Enterprise-style Streamlit interface
- Synthetic corpus and automated tests

## Architecture

```text
Offline
Sources → Load/parse → Validate/normalize → Chunk → Embed → Pinecone + BM25

Online
Question → Adaptive hybrid retrieval → Rerank → Expand evidence
         → Nebius grounded answer → Citation validation → Streamlit UI
```

Pinecone structure:

```text
Index: commitlens
└── Namespace: project-northstar
    └── 58 evidence chunks
```

## Project structure

```text
corpus/                  Synthetic Project Northstar documents
docs/                    Architecture documentation
evaluation/              Development regression questions (not indexed)
src/commitlens/ingestion Offline ingestion and vector storage
src/commitlens/retrieval Semantic, BM25, hybrid, and reranking layers
src/commitlens/chat      Grounded answer and citation validation
src/commitlens/ui        Streamlit portfolio interface
tests/                   Automated regression tests
submission/              Submission document and architecture asset
```

## Prerequisites

- Python 3.11 or newer (developed with Python 3.14)
- Nebius Token Factory API key
- Pinecone API key

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your keys to `.env`:

```env
NEBIUS_API_KEY=your-key
PINECONE_API_KEY=your-key
```

Never commit `.env`; it is ignored by Git.

## Build the offline index

```powershell
$env:PYTHONPATH='src'
python -m commitlens.ingestion.cli
python -m commitlens.ingestion.embed_cli
python -m commitlens.ingestion.store_cli
```

The pipeline is:

`Load → Parse/validate → Normalize → Chunk → Embed → Store`

## Run the application

```powershell
$env:PYTHONPATH='src'
streamlit run streamlit_app.py
```

Open `http://localhost:8501`.

The interface provides:

- Executive Overview
- Ask AI
- Project Brief
- Evidence sources and citations
- Retrieval diagnostics

## Run tests

```powershell
$env:PYTHONPATH='src'
pytest -q
```

## Important grounding rules

- Approved minutes establish authoritative commitment changes.
- Later status reports can supply completion evidence.
- Transcript discussion alone does not change an approved baseline.
- Passing a deadline is not proof of completion.
- Corrective-subtask ownership must not replace parent-commitment ownership.
- Answers without valid citations are downgraded to insufficient evidence.

## Security

- Secrets belong only in `.env`.
- `.env.example` contains variable names and safe defaults only.
- Runtime artifacts and generated vectors are excluded from Git.
- The included corpus is entirely synthetic.

## Submission document

The Google Docs-compatible project explanation is available at:

- `submission/AI_Program_Manager_Submission_Revised.docx`
- `submission/AI_Program_Manager_Submission.md`
