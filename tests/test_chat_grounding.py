import json
from types import SimpleNamespace

from commitlens.chat.grounding import (
    CommitLensChatbot,
    SYSTEM_PROMPT,
    expand_adjacent_context,
    validate_citations,
)
from commitlens.chat.models import Citation, GroundedAnswer
from commitlens.config import Settings
from commitlens.retrieval.models import QueryFilters, RetrievalResult, RetrievedChunk


EVIDENCE = RetrievedChunk(
    chunk_id="MIN-001:0001",
    score=0.8,
    text="Daniel owns the API work.",
    metadata={"source": "minutes.md", "authority_rank": 4},
)


class FakeRetriever:
    calls = 0

    def search(self, query: str, *, top_k: int):
        self.calls += 1
        return RetrievalResult(query=query, top_k=top_k, filters=QueryFilters(), matches=[EVIDENCE])


class FakeModel:
    def invoke(self, messages):
        return SimpleNamespace(
            content=json.dumps(
                {
                    "status": "answered",
                    "answer": "Daniel owns the API work.",
                    "citations": [{"chunk_id": "MIN-001:0001", "source": "wrong.md"}],
                    "caveats": [],
                }
            )
        )


class FlakyModel(FakeModel):
    def __init__(self) -> None:
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(content="not json")
        return super().invoke(messages)


def test_chatbot_returns_grounded_answer_and_canonical_source() -> None:
    result = CommitLensChatbot(
        Settings(retrieval_top_k=3), retriever=FakeRetriever(), model=FakeModel()
    ).ask("Who owns the API work?")

    assert result.answer.status == "answered"
    assert result.answer.citations[0].source == "minutes.md"
    assert result.evidence[0].chunk_id == "MIN-001:0001"


def test_invalid_citations_downgrade_answer() -> None:
    answer = GroundedAnswer(
        status="answered",
        answer="Unsupported claim",
        citations=[Citation(chunk_id="invented", source="fake.md")],
    )

    checked = validate_citations(answer, [EVIDENCE])

    assert checked.status == "insufficient_evidence"
    assert checked.citations == []


def test_prompt_distinguishes_parent_and_corrective_subtask_owners() -> None:
    assert "corrective subtask" in SYSTEM_PROMPT
    assert "parent" in SYSTEM_PROMPT


def test_adjacent_context_adds_neighbor_from_same_document(tmp_path) -> None:
    artifact_dir = tmp_path / "ingestion"
    artifact_dir.mkdir()
    (artifact_dir / "chunks.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"chunk_id": "doc:0", "text": "Decision", "token_count": 1, "metadata": {"source": "minutes.md", "chunk_index": 0}}),
                json.dumps({"chunk_id": "doc:1", "text": "Commitment", "token_count": 1, "metadata": {"source": "minutes.md", "chunk_index": 1}}),
            ]
        ),
        encoding="utf-8",
    )
    evidence = [
        RetrievedChunk(
            chunk_id="doc:0",
            score=1,
            text="Decision",
            metadata={"source": "minutes.md", "chunk_index": 0},
        )
    ]

    expanded = expand_adjacent_context(
        evidence, Settings(ingestion_artifact_dir=artifact_dir)
    )

    assert [item.chunk_id for item in expanded] == ["doc:0", "doc:1"]
    assert expanded[1].retrieval_sources == ["adjacent_context"]


def test_greeting_does_not_call_retrieval_or_model() -> None:
    retriever = FakeRetriever()
    chatbot = CommitLensChatbot(
        Settings(retrieval_top_k=3), retriever=retriever, model=FakeModel()
    )

    result = chatbot.ask("Hi!")

    assert result.answer.status == "answered"
    assert "AI Program Manager" in result.answer.answer
    assert result.answer.citations == []
    assert result.evidence == []
    assert retriever.calls == 0


def test_chat_retries_malformed_generation_and_cleans_trailing_backslash() -> None:
    model = FlakyModel()
    result = CommitLensChatbot(
        Settings(retrieval_top_k=3, online_max_attempts=2),
        retriever=FakeRetriever(),
        model=model,
    ).ask("Who owns the API? \\")

    assert result.question == "Who owns the API?"
    assert result.answer.status == "answered"
    assert model.calls == 2


def test_repeated_question_uses_answer_cache() -> None:
    retriever = FakeRetriever()
    model = FakeModel()
    chatbot = CommitLensChatbot(
        Settings(retrieval_top_k=3), retriever=retriever, model=model
    )

    first = chatbot.ask("Who owns the API?")
    second = chatbot.ask("WHO OWNS THE API?")

    assert first.answer.answer == second.answer.answer
    assert retriever.calls == 1
