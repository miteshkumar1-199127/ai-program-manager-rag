from __future__ import annotations

from pathlib import Path

import streamlit as st

from commitlens.config import Settings


def _artifact_count(path: Path, field: str, fallback: int) -> int:
    try:
        import json

        return int(json.loads(path.read_text(encoding="utf-8"))[field])
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        return fallback


def render_executive_overview() -> None:
    settings = Settings()
    document_count = _artifact_count(
        settings.ingestion_artifact_dir / "load_report.json", "loaded", 25
    )
    chunk_count = _artifact_count(
        settings.ingestion_artifact_dir / "chunking_report.json", "chunks", 58
    )

    st.markdown('<div class="eyebrow">EXECUTIVE OVERVIEW</div>', unsafe_allow_html=True)
    st.title("Project Northstar")
    st.caption("Pulse Insights launch program · BrightPath mid-market portfolio")

    st.markdown(
        """
        <div class="status-banner">
          <div><span class="status-dot"></span><strong>Launched</strong></div>
          <div class="status-detail">General availability completed 27 February 2026</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Delivery status", "Launched", "On target")
    col2.metric("Pilot partners", "3", "Target met")
    col3.metric("Knowledge sources", str(document_count), "Indexed")
    col4.metric("Evidence chunks", str(chunk_count), "Searchable")

    left, right = st.columns([1.45, 1])
    with left:
        with st.container(border=True):
            st.subheader("Leadership summary")
            st.write(
                "Project Northstar delivered Pulse Insights on its approved 27 February date. "
                "The launch included cohort trends, on-demand CSV export, and configurable "
                "anomaly alerts. Three design partners were active before general availability, "
                "and no severity-one security or accessibility defects remained open."
            )
            st.markdown("**Key delivery changes**")
            st.markdown(
                """
- API feature completion moved from 30 January to 2 February.
- Pilot onboarding moved from 12 February to 16 February.
- Scheduled CSV was deferred; dark mode was removed from launch scope.
- A Safari design issue was accepted as post-launch severity-three work.
"""
            )

    with right:
        with st.container(border=True):
            st.subheader("Leadership signals")
            st.markdown("🟢 **Launch readiness**  \nApproved and completed")
            st.markdown("🟢 **Security**  \nRetest passed before launch")
            st.markdown("🟢 **Accessibility**  \nNo launch-blocking defects")
            st.markdown("🟡 **Post-launch follow-up**  \nSafari design fix due 3 March")

    st.subheader("Ask the AI Program Manager")
    st.write(
        "Use natural language to investigate decisions, ownership, deadlines, risks, "
        "scope changes, and completion evidence."
    )
    prompts = [
        "Which commitments changed and why?",
        "What remained open at launch?",
        "Summarize the security timeline.",
        "Who owned critical launch deliverables?",
    ]
    columns = st.columns(2)
    for index, prompt in enumerate(prompts):
        with columns[index % 2]:
            st.markdown(f'<div class="prompt-card">{prompt}</div>', unsafe_allow_html=True)
