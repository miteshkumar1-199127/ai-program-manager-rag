from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

from commitlens.chat.grounding import SYSTEM_PROMPT


ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "artifacts/evaluation/retrieval_report.json"
OUTPUT_DIR = ROOT / "submission"
DOCX_PATH = OUTPUT_DIR / "AI_Program_Manager_Submission_Revised.docx"
MARKDOWN_PATH = OUTPUT_DIR / "AI_Program_Manager_Submission.md"
DIAGRAM_PATH = OUTPUT_DIR / "modular_architecture.png"


def build_architecture_diagram() -> None:
    width, height = 1800, 760
    image = Image.new("RGB", (width, height), "#F4EDE3")
    draw = ImageDraw.Draw(image)
    try:
        title_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 42)
        box_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 25)
        small_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    except OSError:
        title_font = box_font = small_font = ImageFont.load_default()

    draw.text((70, 35), "AI Program Manager — Modular RAG Architecture", fill="#3B145F", font=title_font)

    def box(x: int, y: int, w: int, h: int, title: str, detail: str, fill: str) -> None:
        draw.rounded_rectangle((x, y, x + w, y + h), radius=18, fill=fill, outline="#6D28A8", width=3)
        draw.text((x + 18, y + 18), title, fill="#3B145F", font=box_font)
        draw.multiline_text((x + 18, y + 58), detail, fill="#4B3D4F", font=small_font, spacing=6)

    def arrow(x1: int, y1: int, x2: int, y2: int) -> None:
        draw.line((x1, y1, x2, y2), fill="#6D28A8", width=5)
        draw.polygon([(x2, y2), (x2 - 16, y2 - 10), (x2 - 16, y2 + 10)], fill="#6D28A8")

    y1, box_h = 145, 145
    box(65, y1, 300, box_h, "Knowledge sources", "Planning · transcripts\nminutes · status", "#FFF9F1")
    box(440, y1, 370, box_h, "Offline ingestion", "Load · parse · normalize\nchunk · embed", "#EEE7F5")
    box(885, y1, 350, box_h, "Search stores", "Pinecone vectors\nlocal BM25", "#F6ECDF")
    box(1310, y1, 420, box_h, "Indexed project space", "Index: commitlens\nnamespace: project-northstar", "#F1E6ED")
    arrow(365, y1 + 72, 440, y1 + 72)
    arrow(810, y1 + 72, 885, y1 + 72)
    arrow(1235, y1 + 72, 1310, y1 + 72)

    y2 = 390
    box(65, y2, 240, box_h, "Leader question", "Natural-language\nproject inquiry", "#FFF9F1")
    box(365, y2, 340, box_h, "Hybrid retrieval", "Semantic + BM25\nadaptive fast path", "#EEE7F5")
    box(765, y2, 300, box_h, "Evidence ranking", "Fusion · authority\ntopic · recency", "#F6ECDF")
    box(1125, y2, 300, box_h, "Grounded answer", "Nebius LLM\ncitation validation", "#F1E6ED")
    box(1485, y2, 245, box_h, "Enterprise UI", "Overview · Ask AI\nProject Brief", "#EEE7F5")
    arrow(305, y2 + 72, 365, y2 + 72)
    arrow(705, y2 + 72, 765, y2 + 72)
    arrow(1065, y2 + 72, 1125, y2 + 72)
    arrow(1425, y2 + 72, 1485, y2 + 72)

    draw.rounded_rectangle((320, 635, 1480, 710), radius=16, fill="#5B218C")
    shared = "Shared controls: typed settings · provenance · authority rules · retries · caching · automated tests"
    bbox = draw.textbbox((0, 0), shared, font=small_font)
    draw.text(((width - (bbox[2] - bbox[0])) / 2, 659), shared, fill="#FFFFFF", font=small_font)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    image.save(DIAGRAM_PATH)


def percentage(value: float) -> str:
    return f"{value * 100:.1f}%"


def short_source(path: str) -> str:
    return Path(path).stem.replace("_", " ")


def shade_cell(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def set_repeat_table_header(row) -> None:
    properties = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    properties.append(repeat)


def add_bullets(document: Document, items: list[str]) -> None:
    for item in items:
        document.add_paragraph(item, style="List Bullet")


def build_markdown(report: dict) -> str:
    metrics = report["metrics"]
    rows = []
    for result in report["results"]:
        rows.append(
            f"| {result['id']} | {result['category']} | {percentage(result['hit_at_5'])} | "
            f"{percentage(result['recall_at_5'])} | {result['mrr_at_5']:.3f} | "
            f"{result['ndcg_at_5']:.3f} |"
        )
    return f"""# AI Program Manager — Project Submission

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
{SYSTEM_PROMPT}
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
"""


def build_docx(report: dict) -> None:
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    styles = document.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(10.5)
    for style_name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        styles[style_name].font.name = "Aptos Display"
        styles[style_name].font.color.rgb = RGBColor(76, 29, 118)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("AI Program Manager")
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = RGBColor(76, 29, 118)
    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Evidence-grounded portfolio intelligence\nProject Submission").italic = True
    document.add_paragraph()

    document.add_heading("1. Executive summary", level=1)
    document.add_paragraph(
        "AI Program Manager is an evidence-grounded retrieval-augmented generation (RAG) "
        "application for delivery leaders. It answers natural-language questions about project "
        "commitments, owners, deadlines, decisions, scope changes, risks, and verified completion. "
        "The working demonstration uses Project Northstar and is structured so additional projects "
        "can be isolated in separate Pinecone namespaces."
    )

    document.add_heading("2. Modular project architecture", level=1)
    document.add_picture(str(DIAGRAM_PATH), width=Inches(7.0))
    document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph(
        "The architecture separates offline knowledge preparation from online retrieval and answer "
        "generation. Provider-specific clients remain behind adapters, while shared settings, provenance, "
        "authority rules, caching, and tests support every module."
    )

    document.add_heading("3. What I built", level=1)
    document.add_paragraph(
        "Offline pipeline: Load → Parse/validate → Normalize → Structure-aware chunking → "
        "Nebius embeddings → Pinecone storage."
    )
    document.add_paragraph(
        "Online pipeline: Question → Adaptive hybrid retrieval (Pinecone + BM25) → Reciprocal-rank "
        "fusion → Authority-aware reranking → Adjacent context expansion → Nebius grounded answer → "
        "Citation validation → Streamlit interface."
    )
    add_bullets(
        document,
        [
            "Enterprise Streamlit workspace with Executive Overview, Ask AI, and Project Brief views.",
            "Evidence citations, caveats, source text, and retrieval diagnostics shown in the UI.",
            "Project-aware configuration using the Pinecone index 'commitlens' and namespace 'project-northstar'.",
            "Session caching and adaptive fast paths for lower latency without removing grounding safeguards.",
        ],
    )

    document.add_heading("4. Dataset used", level=1)
    document.add_paragraph(
        "I created a synthetic but realistic Project Northstar corpus for the launch of BrightPath's "
        "Pulse Insights product. It contains 25 documents and produces 58 structure-aware chunks."
    )
    dataset_table = document.add_table(rows=1, cols=3)
    dataset_table.style = "Light Shading Accent 1"
    headers = ("Source family", "Purpose", "Examples")
    for index, header in enumerate(headers):
        dataset_table.rows[0].cells[index].text = header
        shade_cell(dataset_table.rows[0].cells[index], "EADCF5")
    dataset_rows = [
        ("Planning", "Baselines, team aliases, risks, draft proposals", "Approved charter, launch-plan draft"),
        ("Transcripts", "Informal discussion and explicit speaker statements", "Kickoff, security review"),
        ("Approved minutes", "Authoritative decisions and commitments", "Owners, due dates, modifications"),
        ("Status reports", "Later progress and completion evidence", "Weekly and launch status"),
    ]
    for row in dataset_rows:
        cells = dataset_table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = value
    document.add_paragraph(
        "The corpus includes deliberate real-world ambiguity: proposed versus approved work, changed "
        "deadlines, corrective subtasks, informal transcript claims, deferred scope, unresolved ownership, "
        "and later status updates. The gold evaluation set is stored outside the searchable corpus."
    )

    document.add_heading("5. Technology and configuration", level=1)
    add_bullets(
        document,
        [
            "LangChain core with OpenAI-compatible Nebius adapters.",
            "Nebius embedding model: Qwen/Qwen3-Embedding-8B, explicitly reduced to 1024 dimensions.",
            "Pinecone serverless vector index using cosine similarity.",
            "Local BM25, reciprocal-rank fusion, deterministic authority/topic/recency reranking.",
            "Nebius chat model: Qwen/Qwen3-30B-A3B-Instruct-2507.",
            "Pydantic settings and schemas, Streamlit UI, and Pytest regression tests.",
        ],
    )

    document.add_heading("6. Prompt and agent instructions", level=1)
    document.add_paragraph(
        "The chat component is a constrained RAG chain rather than an unconstrained autonomous agent. "
        "Its core system instruction is reproduced below."
    )
    prompt_paragraph = document.add_paragraph()
    prompt_run = prompt_paragraph.add_run(SYSTEM_PROMPT)
    prompt_run.font.name = "Consolas"
    prompt_run.font.size = Pt(8.5)
    shade_cell(prompt_paragraph._p.getparent(), "F4EDE3") if False else None
    document.add_paragraph(
        "Metadata enrichment also uses a structured JSON contract: extract only document-level fields "
        "supported by the source; use null when uncertain; return confidence and warnings; never infer "
        "business facts that are not present. During initial account setup, deterministic metadata "
        "fallbacks allowed the ingestion pipeline to continue without live generation."
    )

    document.add_heading("7. Iterations tried", level=1)
    iterations = [
        ("Loader and schema", "Added recursive lightweight loaders for Markdown, text, PDF, and DOCX, then metadata sidecars, validation, normalization, authority, and provenance."),
        ("Embedding compatibility", "The Nebius documentation example model had been retired. I queried the live catalog, selected Qwen/Qwen3-Embedding-8B, verified a 1024-dimensional probe, and aligned Pinecone."),
        ("Semantic to hybrid", "Semantic search returned related status updates but missed exact ownership evidence. BM25, stop-word removal, and reciprocal-rank fusion improved names, IDs, dates, and phrases."),
        ("Reranking", "Added source authority, topic coverage, recency, and channel agreement. Generic words such as owner and due were separated from actual topic terms."),
        ("Context expansion", "The first chatbot answer incorrectly made Omar owner of the whole API commitment. The ownership table was adjacent to the retrieved decision chunk. Query-aware neighboring context corrected the answer."),
        ("Reliability", "Added strict citation validation, local greeting routing, trailing-character cleanup, retries, and safe failure states."),
        ("Latency", "Reduced candidates and context, cached answers/query embeddings, and introduced adaptive lexical fast paths for exact or high-confidence questions."),
        ("User experience", "Moved from CLI to a portfolio-oriented Streamlit UI with project guidance and executive context."),
    ]
    iteration_table = document.add_table(rows=1, cols=2)
    iteration_table.style = "Light Shading Accent 1"
    iteration_table.rows[0].cells[0].text = "Iteration"
    iteration_table.rows[0].cells[1].text = "What changed and why"
    for cell in iteration_table.rows[0].cells:
        shade_cell(cell, "EADCF5")
    for name, description in iterations:
        cells = iteration_table.add_row().cells
        cells[0].text = name
        cells[1].text = description

    document.add_heading("8. Retrieval approaches and observed performance", level=1)
    document.add_paragraph(
        "The comparison below comes from targeted smoke questions used while building the application. "
        "It is a qualitative engineering comparison rather than a formal RAG evaluation."
    )
    comparison_rows = [
        ("Semantic only", "Found thematically related updates when wording differed.", "Exact ownership tables, dates, and commitment IDs were not consistently near the top.", "Added BM25."),
        ("BM25 only", "Strong on names, IDs, dates, and exact phrases.", "Common intent words and draft language sometimes created noisy matches.", "Removed stop words and retained authority metadata."),
        ("Initial hybrid", "Combined conceptual and exact-term evidence.", "Raw semantic and lexical scores were not comparable.", "Used reciprocal-rank fusion."),
        ("Authority reranking", "Promoted approved minutes and status reports over drafts.", "Early weights over-promoted a recent Safari item for an API query.", "Increased topic coverage; separated intent words from subject words."),
        ("Context expansion", "Joined a deadline decision to its adjacent commitment table and fixed the Daniel-versus-Omar ownership error.", "Expanding all neighbors increased prompt size.", "Selected only the most query-relevant neighbor and capped context."),
        ("Adaptive hybrid", "Skipped query embeddings for exact or high-confidence lexical questions.", "Ambiguous questions still require the slower semantic path.", "Added caching and concise generation."),
    ]
    comparison_table = document.add_table(rows=1, cols=4)
    comparison_table.style = "Table Grid"
    for index, text in enumerate(("Approach", "Worked well", "Observed weakness", "Adjustment")):
        comparison_table.rows[0].cells[index].text = text
        shade_cell(comparison_table.rows[0].cells[index], "5B218C")
        for run in comparison_table.rows[0].cells[index].paragraphs[0].runs:
            run.font.color.rgb = RGBColor(255, 255, 255)
            run.bold = True
    for row in comparison_rows:
        cells = comparison_table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = value
            for paragraph in cells[index].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(8)
    document.add_paragraph(
        "Observed latency for the API ownership smoke question improved from roughly 21 seconds in "
        "the early full pipeline to about 6.5 seconds after candidate reduction, context caps, adaptive "
        "retrieval, concise generation, and caching. Repeated questions in the same session return "
        "almost immediately from cache."
    )

    document.add_heading("9. Learnings and observations", level=1)
    add_bullets(
        document,
        [
            "Project retrieval is temporal and authority-sensitive; similarity alone is insufficient.",
            "BM25 remains important for names, IDs, dates, and exact scope language.",
            "Chunk boundaries can hide relationships between decisions and commitment tables.",
            "A passed due date is not evidence of completion.",
            "Provider model availability changes, so model adapters and dimension checks are essential.",
            "Structured output does not guarantee grounded citations; citations must be validated against supplied evidence.",
            "Adaptive retrieval provides a practical latency-quality tradeoff for a demo application.",
        ],
    )

    document.add_heading("10. Limitations and future work", level=1)
    add_bullets(
        document,
        [
            "One synthetic project is currently indexed; multi-project selection is represented in the UI but requires additional namespaces and corpora.",
            "Retrieval behavior was checked with targeted development questions rather than a formal RAG evaluation methodology.",
            "Continuous document synchronization, deletion of stale vectors, and ingestion manifests remain future work.",
            "The local BM25 index is suitable for demo scale; production should persist and refresh it incrementally.",
            "Formal retrieval and answer-faithfulness evaluation can be added after those methods are covered in the course.",
        ],
    )

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("AI Program Manager · Project Northstar · Submission Document")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    document.save(DOCX_PATH)


def main() -> None:
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    build_architecture_diagram()
    MARKDOWN_PATH.write_text(build_markdown(report), encoding="utf-8")
    build_docx(report)
    print(f"Markdown: {MARKDOWN_PATH}")
    print(f"DOCX: {DOCX_PATH}")


if __name__ == "__main__":
    main()
