from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from commitlens.retrieval.models import RetrievedChunk


class Citation(BaseModel):
    chunk_id: str
    source: str


class GroundedAnswer(BaseModel):
    status: Literal["answered", "insufficient_evidence"]
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    question: str
    answer: GroundedAnswer
    evidence: list[RetrievedChunk]
