from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any
from pathlib import Path

import tiktoken

from .models import ChunkingReport, ChunkRecord, LoadedSource


HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
SPEAKER_TURN = re.compile(r"^\*\*\d{1,2}:\d{2}\s+[^*]+:\*\*")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
BULLET = re.compile(r"^\s*(?:[-*+] |\d+\. )")


@dataclass
class _Block:
    text: str
    section_path: list[str] = field(default_factory=list)
    location: dict[str, Any] = field(default_factory=dict)


class StructureAwareChunker:
    def __init__(self, target_tokens: int = 600, max_tokens: int = 900, overlap_tokens: int = 100) -> None:
        if not 0 <= overlap_tokens < target_tokens <= max_tokens:
            raise ValueError("Require 0 <= overlap < target <= max tokens")
        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens
        self._encoding = tiktoken.get_encoding("cl100k_base")

    def chunk(self, sources: list[LoadedSource]) -> tuple[list[ChunkRecord], ChunkingReport]:
        chunks: list[ChunkRecord] = []
        by_type: Counter[str] = Counter()
        for source in sources:
            source_chunks = self._chunk_source(source)
            chunks.extend(source_chunks)
            by_type[str(source.metadata.get("document_type", "unknown"))] += len(source_chunks)

        counts = [chunk.token_count for chunk in chunks]
        report = ChunkingReport(
            documents=len(sources),
            chunks=len(chunks),
            min_tokens=min(counts, default=0),
            max_tokens=max(counts, default=0),
            average_tokens=round(sum(counts) / len(counts), 2) if counts else 0,
            chunks_by_type=dict(by_type),
        )
        return chunks, report

    def _chunk_source(self, source: LoadedSource) -> list[ChunkRecord]:
        blocks = self._blocks(source)
        packed: list[tuple[str, list[str], dict[str, Any]]] = []
        pending: list[str] = []
        pending_tokens = 0
        pending_section: list[str] = []
        pending_locations: list[dict[str, Any]] = []

        def flush() -> None:
            nonlocal pending, pending_tokens, pending_section, pending_locations
            if pending:
                packed.append(("\n\n".join(pending), pending_section, _location_span(pending_locations)))
            pending, pending_tokens, pending_section, pending_locations = [], 0, [], []

        for block in blocks:
            block_tokens = self._tokens(block.text)
            if block_tokens > self.max_tokens:
                flush()
                for piece in self._split_oversized(block.text):
                    packed.append((piece, block.section_path, block.location))
                continue
            section_changed = bool(pending and block.section_path != pending_section)
            would_exceed = pending_tokens + block_tokens > self.target_tokens
            if section_changed or would_exceed:
                flush()
            pending.append(block.text)
            pending_tokens += block_tokens
            pending_section = block.section_path
            pending_locations.append(block.location)
        flush()

        result: list[ChunkRecord] = []
        document_id = str(source.metadata["document_id"])
        title = str(source.metadata.get("title", document_id))
        for index, (body, section_path, location) in enumerate(packed):
            section = " > ".join(section_path)
            prefix = f"Document: {title}"
            if section:
                prefix += f"\nSection: {section}"
            text = f"{prefix}\n\n{body}".strip()
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
            metadata = {
                **source.metadata,
                **location,
                "chunk_index": index,
                "section_path": section,
            }
            result.append(ChunkRecord(
                chunk_id=f"{document_id}:{index:04d}:{digest}",
                text=text,
                token_count=self._tokens(text),
                metadata=metadata,
            ))
        return result

    def _blocks(self, source: LoadedSource) -> list[_Block]:
        if source.path.suffix.lower() in {".md", ".txt"}:
            return self._text_blocks(source.documents[0].page_content)
        return [
            _Block(document.page_content.strip(), [], dict(document.metadata))
            for document in source.documents
            if document.page_content.strip()
        ]

    def _text_blocks(self, text: str) -> list[_Block]:
        blocks: list[_Block] = []
        section_stack: list[str] = []
        paragraph: list[str] = []
        paragraph_start = 1

        def flush(end_line: int) -> None:
            nonlocal paragraph
            content = "\n".join(paragraph).strip()
            if content:
                blocks.append(_Block(
                    text=content,
                    section_path=list(section_stack),
                    location={"line_start": paragraph_start, "line_end": end_line},
                ))
            paragraph = []

        for line_number, line in enumerate(text.splitlines(), start=1):
            heading = HEADING.match(line)
            if heading:
                flush(line_number - 1)
                level = len(heading.group(1))
                section_stack[:] = section_stack[: level - 1]
                section_stack.append(heading.group(2).strip())
                continue
            atomic = TABLE_ROW.match(line) or BULLET.match(line) or SPEAKER_TURN.match(line)
            if atomic:
                flush(line_number - 1)
                blocks.append(_Block(
                    text=line.strip(),
                    section_path=list(section_stack),
                    location={"line_start": line_number, "line_end": line_number},
                ))
            elif not line.strip():
                flush(line_number - 1)
            else:
                if not paragraph:
                    paragraph_start = line_number
                paragraph.append(line)
        flush(len(text.splitlines()))
        return blocks

    def _split_oversized(self, text: str) -> list[str]:
        tokens = self._encoding.encode(text)
        step = self.max_tokens - self.overlap_tokens
        return [
            self._encoding.decode(tokens[start:start + self.max_tokens])
            for start in range(0, len(tokens), step)
        ]

    def _tokens(self, text: str) -> int:
        return len(self._encoding.encode(text))


def _location_span(locations: list[dict[str, Any]]) -> dict[str, Any]:
    if not locations:
        return {}
    result: dict[str, Any] = {}
    for key in ("line_start", "page_number", "paragraph_index", "table_index", "row_index"):
        values = [location[key] for location in locations if key in location]
        if values:
            result[f"{key}_start"] = min(values)
            result[f"{key}_end"] = max(values)
    return result


def write_chunks(chunks: list[ChunkRecord], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk.model_dump(mode="json"), ensure_ascii=False) + "\n")
