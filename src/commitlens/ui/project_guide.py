from __future__ import annotations

from pathlib import Path

import streamlit as st
import yaml

from commitlens.config import Settings


TEAM = [
    ("Maya Chen", "Product lead", "Final scope decisions"),
    ("Daniel Ortiz", "Engineering lead", "API and engineering delivery"),
    ("Priya Nair", "Data science lead", "Anomaly alerts and model documentation"),
    ("Elena Petrova", "UX and accessibility", "Design and accessibility readiness"),
    ("Marcus Lee", "Security", "Security review and customer security language"),
    ("Zoe Kim", "Customer success", "Design-partner onboarding"),
    ("Liam O'Connor", "Marketing", "Launch messaging and announcement"),
    ("Ravinder “Ravi” Singh", "Quality engineering", "Regression and smoke testing"),
]

MILESTONES = [
    ("5 Jan", "Initiation", "Project charter approved with a 27 February GA target."),
    ("16 Jan", "Scope", "Launch scope frozen; scheduled CSV deferred and dark mode removed."),
    ("30 Jan → 2 Feb", "Engineering", "API feature-complete date moved because of an audit-logging defect."),
    ("6 Feb", "Accessibility", "Accessibility audit completed with no launch-blocking finding."),
    ("10–13 Feb", "Security and QA", "Security review led to a patch, retest, and shifted pilot regression."),
    ("12 Feb → 16 Feb", "Pilot", "Pilot onboarding moved while staging and security dependencies cleared."),
    ("20 Feb", "Pilot", "Third design partner, Acme, completed onboarding."),
    ("23 Feb", "Governance", "Launch readiness approved; Safari issue accepted as post-launch work."),
    ("27 Feb", "Launch", "Pulse Insights reached general availability at 09:00."),
]

DEMO_QUESTIONS = [
    "Who owned the API feature work, how did its deadline change, and was it completed?",
    "Why did pilot onboarding move from 12 February to 16 February?",
    "What happened to scheduled CSV and dark mode?",
    "Which security commitments changed after the review?",
    "Was the accessibility audit completed before launch?",
    "How many pilot customers were active before general availability?",
    "What was the final launch decision and who approved it?",
    "Which post-launch commitments remained open on 27 February?",
    "Was a launch webinar ever committed?",
    "Show the history of commitment C-019.",
]


def _source_catalog(corpus_dir: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for path in sorted(corpus_dir.rglob("*.md")):
        if path.name.casefold() == "readme.md" or path.name.endswith(".metadata.json"):
            continue
        text = path.read_text(encoding="utf-8")
        metadata: dict = {}
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) == 3:
                metadata = yaml.safe_load(parts[1]) or {}
        records.append(
            {
                "Date": str(metadata.get("date", "")),
                "Type": str(metadata.get("document_type", "")),
                "Title": str(metadata.get("title", path.stem)),
                "Path": path.relative_to(corpus_dir).as_posix(),
            }
        )
    return records


def render_project_guide() -> None:
    st.title("🧭 Project Northstar Guide")
    st.caption("Demo context for the AI Program Manager")
    st.info(
        "Project Northstar and its documents are a synthetic but realistic program-delivery "
        "scenario created for this RAG demonstration."
    )

    overview, team, timeline, library, questions = st.tabs(
        ["Overview", "Team", "Timeline", "Data library", "Demo questions"]
    )

    with overview:
        st.header("What is Project Northstar?")
        st.write(
            "Project Northstar is BrightPath’s program to launch **Pulse Insights**, an "
            "analytics dashboard for mid-market customers, by 27 February 2026. The initial "
            "release covers cohort trends, on-demand CSV export, and configurable anomaly alerts."
        )
        col1, col2, col3 = st.columns(3)
        col1.metric("Target launch", "27 Feb 2026")
        col2.metric("Core team", "8 people")
        col3.metric("Indexed sources", "25 documents")

        st.subheader("Success criteria")
        st.markdown(
            """
- General availability no later than 27 February 2026.
- At least three design-partner customers piloting before general availability.
- No open severity-one security or accessibility defects at launch.
- Support and sales materials ready before the customer announcement.
"""
        )
        st.subheader("How to interpret the records")
        st.markdown(
            """
- Approved charter and meeting minutes establish commitments and approved changes.
- Weekly and launch status reports provide later delivery evidence.
- Transcripts preserve discussion but do not change a baseline by themselves.
- Planning drafts contain proposals, not confirmed commitments.
- A passed deadline is not evidence that work was completed.
"""
        )

    with team:
        st.header("Core team")
        st.write("Eight functional leads contribute evidence across the project records.")
        for start in range(0, len(TEAM), 2):
            columns = st.columns(2)
            for column, (person, role, responsibility) in zip(columns, TEAM[start : start + 2]):
                with column:
                    with st.container(border=True):
                        st.subheader(person)
                        st.markdown(f"**{role}**")
                        st.write(responsibility)
        st.subheader("Names you may encounter")
        st.markdown(
            "Ravinder Singh may appear as **Ravi**. Project Northstar is the internal "
            "program name; **Pulse Insights** is the customer-facing product."
        )

    with timeline:
        st.header("Program timeline")
        st.write("The timeline combines approved baselines, modifications, and verified outcomes.")
        for date_label, category, event in MILESTONES:
            with st.container(border=True):
                left, right = st.columns([1, 4])
                left.markdown(f"### {date_label}")
                right.markdown(f"**{category}**")
                right.write(event)
        st.caption(
            "Arrows indicate an approved date modification rather than two independent milestones."
        )

    with library:
        st.header("Searchable source library")
        catalog = _source_catalog(Settings().corpus_dir)
        st.write(
            f"The bot searches **{len(catalog)} documents** across four evidence categories. "
            "The evaluation questions are kept outside this library."
        )
        grouped: dict[str, list[dict[str, str]]] = {}
        for record in catalog:
            category = record["Path"].split("/", 1)[0].title()
            grouped.setdefault(category, []).append(record)
        for category, records in grouped.items():
            with st.expander(f"{category} ({len(records)})", expanded=True):
                for record in records:
                    date = f" · {record['Date']}" if record["Date"] else ""
                    st.markdown(
                        f"**{record['Title']}**{date}  \n"
                        f"`{record['Type']}` · `{record['Path']}`"
                    )
        st.subheader("Evidence authority")
        st.markdown(
            "**Approved charter/minutes** → **status reports** → **transcripts** → "
            "**planning drafts**. Later evidence can update status without erasing the earlier baseline."
        )

    with questions:
        st.header("Questions to try")
        st.write("These questions exercise different retrieval and reasoning behaviors.")
        labels = (
            "Owner + deadline history", "Approved date change", "Scope decision",
            "Changed commitments", "Completion evidence", "Pilot readiness",
            "Governance decision", "Open work", "Never-committed item", "Commitment timeline",
        )
        for number, (label, question) in enumerate(zip(labels, DEMO_QUESTIONS, strict=True), start=1):
            with st.container(border=True):
                st.markdown(f"**{number}. {label}**")
                st.code(question, language=None)
