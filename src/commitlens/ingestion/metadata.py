from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from langchain_openai import ChatOpenAI

from commitlens.config import Settings

from .models import BUSINESS_FIELDS, ExtractedMetadata, SidecarMetadata


SCHEMA_VERSION = "1"
PROMPT_VERSION = "1"
SYSTEM_PROMPT = """You extract document metadata for an auditable RAG ingestion pipeline.
Return null when evidence is insufficient; never invent a value. Provide a confidence from
0 to 1 for every populated or null business field and explain uncertainty in warnings.
Dates must use ISO 8601 YYYY-MM-DD when a full date is supported by the document."""


class MetadataExtractor(ABC):
    model_name: str

    @abstractmethod
    def extract(self, *, filename: str, content: str, missing_fields: list[str]) -> ExtractedMetadata:
        raise NotImplementedError


class NebiusMetadataExtractor(MetadataExtractor):
    def __init__(self, settings: Settings) -> None:
        if not settings.nebius_api_key:
            raise ValueError("NEBIUS_API_KEY is required for LLM metadata extraction")
        if not settings.metadata_model:
            raise ValueError("NEBIUS_METADATA_MODEL or NEBIUS_CHAT_MODEL is required")
        self.model_name = settings.metadata_model
        model = ChatOpenAI(
            api_key=settings.nebius_api_key,
            base_url=settings.nebius_base_url,
            model=self.model_name,
            temperature=0,
            max_tokens=300,
        )
        self._structured_model = model.with_structured_output(ExtractedMetadata)

    def extract(self, *, filename: str, content: str, missing_fields: list[str]) -> ExtractedMetadata:
        prompt = (
            f"Filename: {filename}\n"
            f"Extract only these missing fields: {', '.join(missing_fields)}\n\n"
            f"Document content:\n{content}"
        )
        return self._structured_model.invoke([
            ("system", SYSTEM_PROMPT),
            ("human", prompt),
        ])


def sidecar_path(source_path: Path) -> Path:
    return source_path.with_name(f"{source_path.name}.metadata.json")


def load_current_sidecar(
    path: Path, *, source_hash: str, model: str
) -> SidecarMetadata | None:
    if not path.exists():
        return None
    try:
        cached = SidecarMetadata.model_validate_json(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None
    if (
        cached.source_hash != source_hash
        or cached.schema_version != SCHEMA_VERSION
        or cached.prompt_version != PROMPT_VERSION
        or cached.model != model
    ):
        return None
    return cached


def save_sidecar(path: Path, metadata: SidecarMetadata) -> None:
    path.write_text(
        json.dumps(metadata.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def missing_business_fields(metadata: dict[str, Any]) -> list[str]:
    return [field for field in BUSINESS_FIELDS if metadata.get(field) in (None, "")]
