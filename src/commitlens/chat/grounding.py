from __future__ import annotations

import json
import re
from typing import Any, Protocol

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from commitlens.config import Settings
from commitlens.ingestion.embedding import read_chunks
from commitlens.retrieval.models import RetrievedChunk
from commitlens.retrieval.reranker import EvidenceReranker

from .models import ChatResponse, Citation, GroundedAnswer


SYSTEM_PROMPT = """You are the AI Program Manager, a project commitment analyst.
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
Keep the answer under 120 words, use at most four citations, and keep caveats brief."""

GREETING_PATTERN = re.compile(
    r"^(?:hi|hello|hey|good\s+(?:morning|afternoon|evening))[!.?\s]*$",
    flags=re.IGNORECASE,
)


class ChatModel(Protocol):
    def invoke(self, messages: list[Any]) -> Any: ...


def expand_adjacent_context(
    evidence: list[RetrievedChunk], settings: Settings, question: str = ""
) -> list[RetrievedChunk]:
    """Add immediate neighbors from the same source document for continuity."""
    chunks = read_chunks(settings.ingestion_artifact_dir / "chunks.jsonl")
    by_position = {
        (chunk.metadata.get("source"), chunk.metadata.get("chunk_index")): chunk
        for chunk in chunks
    }
    expanded = list(evidence)
    seen = {item.chunk_id for item in evidence}
    neighbor_candidates: list[tuple[int, int, RetrievedChunk, str]] = []
    question_terms = set(re.findall(r"[a-z0-9]+", question.casefold()))
    for item in evidence:
        source = item.metadata.get("source")
        position = item.metadata.get("chunk_index")
        if not isinstance(position, int):
            continue
        for neighbor_position in (position - 1, position + 1):
            neighbor = by_position.get((source, neighbor_position))
            if neighbor is None or neighbor.chunk_id in seen:
                continue
            overlap = len(question_terms & set(re.findall(r"[a-z0-9]+", neighbor.text.casefold())))
            authority = int(neighbor.metadata.get("authority_rank", 0))
            neighbor_candidates.append(
                (
                    overlap,
                    authority,
                    RetrievedChunk(
                    chunk_id=neighbor.chunk_id,
                    score=0.0,
                    text=neighbor.text,
                    metadata=neighbor.metadata,
                    retrieval_sources=["adjacent_context"],
                    rerank_reasons=[f"adjacent to {item.chunk_id}"],
                    ),
                    item.chunk_id,
                )
            )
    neighbor_candidates.sort(key=lambda item: (-item[0], -item[1], item[2].chunk_id))
    for _, _, neighbor, _ in neighbor_candidates:
        if neighbor.chunk_id in seen:
            continue
        expanded.append(neighbor)
        seen.add(neighbor.chunk_id)
        if len(expanded) >= settings.max_context_chunks:
            break
    return expanded


def nebius_chat(settings: Settings) -> ChatOpenAI:
    if not settings.nebius_api_key:
        raise ValueError("NEBIUS_API_KEY is required for chat")
    if not settings.nebius_chat_model:
        raise ValueError("NEBIUS_CHAT_MODEL is required for chat")
    return ChatOpenAI(
        model=settings.nebius_chat_model,
        api_key=settings.nebius_api_key,
        base_url=settings.nebius_base_url,
        temperature=0,
        max_tokens=settings.answer_max_tokens,
        model_kwargs={"response_format": {"type": "json_object"}},
    )


def evidence_prompt(question: str, evidence: list[RetrievedChunk]) -> str:
    blocks: list[str] = []
    for item in evidence:
        metadata = item.metadata
        blocks.append(
            "\n".join(
                [
                    f"CHUNK_ID: {item.chunk_id}",
                    f"SOURCE: {metadata.get('source', 'unknown')}",
                    f"DOCUMENT_TYPE: {metadata.get('document_type', 'unknown')}",
                    f"DOCUMENT_DATE: {metadata.get('document_date', metadata.get('date', 'unknown'))}",
                    f"AUTHORITY: {metadata.get('authority_label', 'unknown')}",
                    f"SECTION: {metadata.get('section_path', '')}",
                    f"TEXT:\n{item.text}",
                ]
            )
        )
    return f"QUESTION:\n{question}\n\nEVIDENCE:\n\n" + "\n\n---\n\n".join(blocks)


def parse_answer(content: Any) -> GroundedAnswer:
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    text = str(content).strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1)
    try:
        return GroundedAnswer.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"Chat model returned invalid answer JSON: {exc}") from exc


def validate_citations(answer: GroundedAnswer, evidence: list[RetrievedChunk]) -> GroundedAnswer:
    allowed = {
        item.chunk_id: str(item.metadata.get("source", "unknown"))
        for item in evidence
    }
    valid: list[Citation] = []
    seen: set[str] = set()
    for citation in answer.citations:
        if citation.chunk_id in allowed and citation.chunk_id not in seen:
            valid.append(Citation(chunk_id=citation.chunk_id, source=allowed[citation.chunk_id]))
            seen.add(citation.chunk_id)

    result = answer.model_copy(deep=True)
    result.citations = valid
    if result.status == "answered" and not valid:
        result.status = "insufficient_evidence"
        result.answer = "The retrieved evidence was insufficient to produce a verifiably cited answer."
        result.caveats.append("The model response contained no valid citations.")
    return result


class CommitLensChatbot:
    def __init__(
        self,
        settings: Settings,
        *,
        retriever: EvidenceReranker | None = None,
        model: ChatModel | None = None,
    ) -> None:
        self.settings = settings
        self.retriever = retriever
        self.model = model
        self._answer_cache: dict[str, ChatResponse] = {}

    def ask(self, question: str) -> ChatResponse:
        clean_question = re.sub(r"\s*\\\s*$", "", question.strip()).strip()
        if not clean_question:
            raise ValueError("Question cannot be empty")
        if GREETING_PATTERN.fullmatch(clean_question):
            return ChatResponse(
                question=clean_question,
                answer=GroundedAnswer(
                    status="answered",
                    answer=(
                        "Hello! I’m your AI Program Manager. Ask me about Project Northstar "
                        "commitments, owners, deadlines, changes, or completion status."
                    ),
                ),
                evidence=[],
            )
        cached = self._answer_cache.get(clean_question.casefold())
        if cached is not None:
            return cached.model_copy(deep=True)
        if self.retriever is None:
            self.retriever = EvidenceReranker(self.settings)
        retrieval = None
        retrieval_error: Exception | None = None
        for _ in range(self.settings.online_max_attempts):
            try:
                retrieval = self.retriever.search(
                    clean_question, top_k=self.settings.retrieval_top_k
                )
                break
            except ValueError:
                raise
            except Exception as exc:
                retrieval_error = exc
        if retrieval is None:
            raise RuntimeError(
                f"Retrieval failed after {self.settings.online_max_attempts} attempts: "
                f"{retrieval_error}"
            ) from retrieval_error
        if not retrieval.matches:
            return ChatResponse(
                question=clean_question,
                answer=GroundedAnswer(
                    status="insufficient_evidence",
                    answer="No relevant evidence was found in the indexed corpus.",
                ),
                evidence=[],
            )
        expanded_evidence = expand_adjacent_context(
            retrieval.matches, self.settings, clean_question
        )
        if self.model is None:
            self.model = nebius_chat(self.settings)
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=evidence_prompt(clean_question, expanded_evidence)),
        ]
        answer = None
        generation_error: Exception | None = None
        for _ in range(self.settings.online_max_attempts):
            try:
                response = self.model.invoke(messages)
                answer = validate_citations(parse_answer(response.content), expanded_evidence)
                break
            except Exception as exc:
                generation_error = exc
        if answer is None:
            raise RuntimeError(
                f"Answer generation failed after {self.settings.online_max_attempts} attempts: "
                f"{generation_error}"
            ) from generation_error
        result = ChatResponse(question=clean_question, answer=answer, evidence=expanded_evidence)
        self._answer_cache[clean_question.casefold()] = result
        return result.model_copy(deep=True)
