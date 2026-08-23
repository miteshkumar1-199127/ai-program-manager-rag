from __future__ import annotations

import streamlit as st

from commitlens.chat.grounding import CommitLensChatbot
from commitlens.chat.models import ChatResponse
from commitlens.config import Settings

from .project_guide import render_project_guide
from .dashboard import render_executive_overview


EXAMPLE_QUESTIONS = (
    "Who owned the API feature work, how did its deadline change, and was it completed?",
    "Which commitments were still open before launch?",
    "What changed about pilot onboarding?",
)


def _set_page(page: str) -> None:
    st.session_state.page = page


APP_CSS = """
<style>
    :root { color-scheme: light; }
    .stApp, [data-testid="stMain"], [data-testid="stAppViewContainer"] {
        background: #f4ede3;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(165deg, #eadfef 0%, #eee3dc 38%, #f4ede3 72%, #eadfd5 100%);
        border-right: 1px solid #d7c8d8;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span { color: #374151; }
    [data-testid="stSidebar"] hr { border-color: #d8cbbb; }
    [data-testid="stSidebar"] button {
        background: rgba(255,252,247,.88);
        color: #374151;
        border: 1px solid #d8cbbb;
        min-height: 2.6rem;
    }
    [data-testid="stSidebar"] button:hover {
        border-color: #6366f1;
        color: #3730a3;
        background: #eee7f5;
    }
    [data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
    [data-testid="stSidebar"] button[kind="primary"] {
        background: linear-gradient(90deg, #4c1d76, #6d28a8);
        color: #ffffff;
        border-color: #4c1d76;
        box-shadow: 0 5px 14px rgba(76,29,118,.22);
    }
    [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] p,
    [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] span,
    [data-testid="stSidebar"] button[kind="primary"] p,
    [data-testid="stSidebar"] button[kind="primary"] span { color: #ffffff; }
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: #fffaf3;
        border-color: #d8cbbb;
    }
    [data-testid="stSidebar"] [aria-disabled="true"] { opacity: .78; }
    [data-testid="stBottom"], [data-testid="stBottomBlockContainer"] {
        background: #f4ede3;
    }
    [data-testid="stBottomBlockContainer"] {
        border-top: 1px solid #dfd2c2;
        padding-top: 1rem;
    }
    [data-testid="stChatInput"] {
        border: 1px solid #cdbdd0;
        border-radius: 12px;
        background: #fffaf3;
        box-shadow: 0 8px 28px rgba(76, 29, 118, .10);
    }
    .block-container { max-width: 1180px; padding-top: 3.5rem; padding-bottom: 7rem; }
    h1, h2, h3 { color: #111827; letter-spacing: -0.02em; }
    .eyebrow { color: #6d28a8; font-size: .75rem; font-weight: 750; letter-spacing: .13em; }
    .brand { font-size: 1.15rem; font-weight: 780; color: #4c1d76; margin-bottom: .2rem; }
    .brand-subtitle { color: #667085; font-size: .72rem; font-weight: 700;
        letter-spacing: .10em; margin-bottom: 1.4rem; }
    .sidebar-brand-panel { background:linear-gradient(135deg,#3b145f,#5b218c 60%,#7c3aad);
        border-radius:14px; padding:18px 16px; margin:2px 0 18px 0;
        box-shadow:0 9px 24px rgba(76,29,118,.20); }
    .sidebar-brand-panel .brand { color:#ffffff; margin:0 0 4px 0; }
    .sidebar-brand-panel .brand-subtitle { color:#eadcf5; margin:0; }
    .status-banner { display:flex; justify-content:space-between; align-items:center;
        background:linear-gradient(90deg,#eef6e9,#f8f5ed); border:1px solid #cbd9bd;
        border-radius:12px; padding:14px 18px; margin: 1rem 0 1.25rem 0;
        box-shadow:0 4px 14px rgba(22,163,74,.06); }
    .status-dot { display:inline-block; width:9px; height:9px; border-radius:50%;
        background:#16a34a; margin-right:9px; }
    .status-detail { color:#6b7280; font-size:.9rem; }
    [data-testid="stMetric"] { background:#fffaf3; border:1px solid #dfd2c2;
        padding:16px; border-radius:12px; border-top:3px solid #6d28a8;
        box-shadow:0 5px 18px rgba(76,29,118,.06); }
    [data-testid="stChatMessage"] { background:#fffaf3; border:1px solid #dfd2c2;
        border-radius:14px; padding:8px 12px; margin-bottom:10px;
        box-shadow:0 4px 15px rgba(76,29,118,.05); }
    .prompt-card { background:linear-gradient(135deg,#fffaf3,#eee7f5);
        border:1px solid #d8c4e5; border-radius:10px; padding:14px 16px;
        margin-bottom:10px; color:#5b218c; font-weight:600; }
    .page-hero { background:linear-gradient(120deg,#3b145f 0%,#5b218c 55%,#7c3aad 100%);
        border-radius:18px; padding:28px 30px; margin-bottom:22px;
        box-shadow:0 12px 30px rgba(76,29,118,.18); }
    .page-hero .hero-kicker { color:#eadcf5; font-size:.72rem; font-weight:800;
        letter-spacing:.14em; margin-bottom:8px; }
    .page-hero h1 { color:#ffffff; margin:0 0 8px 0; font-size:2.35rem; }
    .page-hero p { color:#f0e6f7; margin:0; font-size:1rem; }
    .welcome-card { background: linear-gradient(135deg, #eee7f5 0%, #f8f1e9 58%, #f3e8f2 100%);
        border:1px solid #d8c4e5; border-radius:16px; padding:24px 26px; margin:18px 0;
        box-shadow:0 8px 24px rgba(76,29,118,.07); }
    .capability-card { border-radius:12px; padding:16px 18px; min-height:118px;
        box-shadow:0 5px 18px rgba(76,29,118,.06); }
    div[data-testid="column"]:nth-of-type(1) .capability-card {
        background:#eee7f5; border:1px solid #d8c4e5; }
    div[data-testid="column"]:nth-of-type(2) .capability-card {
        background:#f6ecdf; border:1px solid #e2cfb8; }
    div[data-testid="column"]:nth-of-type(3) .capability-card {
        background:#f1e6ed; border:1px solid #ddc5d5; }
    .capability-title { color:#111827; font-weight:700; margin-bottom:5px; }
    .capability-copy { color:#667085; font-size:.88rem; line-height:1.45; }
    div[data-testid="stExpander"] { background:#fffaf3; border-color:#dfd2c2;
        box-shadow:0 2px 10px rgba(76,29,118,.035); }
    .project-badge { display:inline-block; padding:4px 9px; border-radius:999px;
        background:#eee7f5; color:#5b218c; font-size:.76rem; font-weight:700; }
</style>
"""


def _chatbot() -> CommitLensChatbot:
    # Session-scoped because provider clients should not be shared across users.
    if "chatbot" not in st.session_state:
        st.session_state.chatbot = CommitLensChatbot(Settings())
    return st.session_state.chatbot


def _render_response(response: ChatResponse) -> None:
    answer = response.answer
    if answer.status == "insufficient_evidence":
        st.warning(answer.answer)
    else:
        st.markdown('<div class="eyebrow">PROGRAM INTELLIGENCE</div>', unsafe_allow_html=True)
        st.markdown(answer.answer)

    if answer.caveats:
        with st.expander("Caveats", expanded=True):
            for caveat in answer.caveats:
                st.markdown(f"- {caveat}")

    if answer.citations:
        with st.expander(f"Sources ({len(answer.citations)})", expanded=True):
            evidence_by_id = {item.chunk_id: item for item in response.evidence}
            for citation in answer.citations:
                item = evidence_by_id.get(citation.chunk_id)
                st.markdown(f"**{citation.source}**")
                st.caption(citation.chunk_id)
                if item:
                    section = item.metadata.get("section_path")
                    document_date = item.metadata.get("document_date") or item.metadata.get("date")
                    details = " · ".join(str(value) for value in (document_date, section) if value)
                    if details:
                        st.caption(details)
                    st.code(item.text, language=None, wrap_lines=True)

    with st.expander(f"Retrieval diagnostics ({len(response.evidence)} evidence chunks)"):
        for rank, item in enumerate(response.evidence, start=1):
            channel = ", ".join(item.retrieval_sources) or "retrieved"
            score = item.rerank_score if item.rerank_score is not None else item.score
            st.markdown(
                f"**{rank}. {item.metadata.get('source', 'unknown')}**  \n"
                f"`{item.chunk_id}` · {channel} · score {score:.4f}"
            )


def run() -> None:
    st.set_page_config(page_title="AI Program Manager", page_icon="📋", layout="wide")
    st.markdown(APP_CSS, unsafe_allow_html=True)

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "page" not in st.session_state:
        st.session_state.page = "chat"

    with st.sidebar:
        st.markdown(
            '<div class="sidebar-brand-panel"><div class="brand">AI Program Manager</div>'
            '<div class="brand-subtitle">PORTFOLIO INTELLIGENCE</div></div>',
            unsafe_allow_html=True,
        )
        st.selectbox("Workspace", ["BrightPath Delivery Portfolio"], disabled=True)
        selected_project = st.selectbox("Active project", ["Project Northstar"])
        st.caption("Additional project namespaces can be onboarded using the same pipeline.")
        st.divider()
        st.markdown("**NAVIGATION**")
        navigation = (
            ("overview", "▦  Executive Overview"),
            ("chat", "✦  Ask AI"),
            ("project_guide", "▤  Project Brief"),
        )
        for page, label in navigation:
            st.button(
                label,
                key=f"nav_{page}",
                type="primary" if st.session_state.page == page else "secondary",
                width="stretch",
                on_click=_set_page,
                args=(page,),
            )
        selected_question = None
        if st.session_state.page == "chat":
            st.divider()
            st.markdown("**Leadership prompts**")
            for index, example in enumerate(EXAMPLE_QUESTIONS):
                if st.button(example, key=f"example_{index}", width="stretch"):
                    selected_question = example
            if st.button("Clear conversation", width="stretch"):
                st.session_state.messages = []
                st.rerun()
        st.divider()
        st.caption("Evidence status: 25 sources indexed")
        st.caption("Grounding: hybrid retrieval + citations")

    if st.session_state.page == "overview":
        render_executive_overview()
        return

    if st.session_state.page == "project_guide":
        render_project_guide()
        return

    st.markdown(
        f"""
        <div class="page-hero">
          <div class="hero-kicker">ASK AI · {selected_project.upper()}</div>
          <h1>Leadership intelligence, on demand</h1>
          <p>Ask across commitments, decisions, risks, owners, and delivery evidence.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not st.session_state.messages:
        st.markdown(
            """
            <div class="welcome-card">
              <h3>What would you like to know?</h3>
              <p>Ask about delivery status, ownership, decisions, dependencies, risks,
              scope changes, or the evidence behind a reported completion.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        capability_columns = st.columns(3)
        capabilities = (
            ("Ownership & accountability", "Find who owns a commitment and distinguish parent work from corrective subtasks."),
            ("Decisions & change history", "Trace approved changes to scope, deadlines, and delivery baselines."),
            ("Status & evidence", "Verify whether work was completed and inspect the supporting project records."),
        )
        for column, (title, copy) in zip(capability_columns, capabilities, strict=True):
            with column:
                st.markdown(
                    f'<div class="capability-card"><div class="capability-title">{title}</div>'
                    f'<div class="capability-copy">{copy}</div></div>',
                    unsafe_allow_html=True,
                )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "user":
                st.markdown(message["content"])
            else:
                _render_response(ChatResponse.model_validate(message["content"]))

    prompt = st.chat_input("Ask about a commitment, owner, deadline, or status…")
    question = selected_question or prompt
    if not question:
        return

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Retrieving and validating evidence…"):
            try:
                response = _chatbot().ask(question)
            except Exception as exc:
                st.error(f"The request could not be completed: {exc}")
                return
        _render_response(response)

    st.session_state.messages.append(
        {"role": "assistant", "content": response.model_dump(mode="json")}
    )
