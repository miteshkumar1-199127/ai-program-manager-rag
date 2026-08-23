from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml
from charset_normalizer import from_bytes
from docx import Document as DocxDocument
from langchain_core.documents import Document
from pypdf import PdfReader


FRONT_MATTER = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*\r?\n?", re.DOTALL)


def read_text_safely(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        match = from_bytes(raw).best()
        if match is None:
            raise UnicodeError(f"Unable to detect text encoding for {path}")
        return str(match), match.encoding or "detected"


def load_markdown(path: Path) -> tuple[list[Document], dict[str, Any], list[str]]:
    text, encoding = read_text_safely(path)
    metadata: dict[str, Any] = {}
    body = text
    match = FRONT_MATTER.match(text)
    if match:
        parsed = yaml.safe_load(match.group(1)) or {}
        if not isinstance(parsed, dict):
            raise ValueError("YAML front matter must be an object")
        metadata = {str(key): _json_value(value) for key, value in parsed.items()}
        body = text[match.end():]
    warnings = [] if match else ["Markdown file has no YAML front matter"]
    return [Document(page_content=body, metadata={"encoding": encoding})], metadata, warnings


def load_text(path: Path) -> tuple[list[Document], dict[str, Any], list[str]]:
    text, encoding = read_text_safely(path)
    return [Document(page_content=text, metadata={"encoding": encoding})], {}, []


def load_pdf(path: Path) -> tuple[list[Document], dict[str, Any], list[str]]:
    reader = PdfReader(str(path))
    documents = [
        Document(
            page_content=page.extract_text() or "",
            metadata={"page_number": index + 1, "page_index": index},
        )
        for index, page in enumerate(reader.pages)
    ]
    intrinsic = {str(key).lstrip("/").lower(): _json_value(value) for key, value in (reader.metadata or {}).items()}
    return documents, intrinsic, []


def load_docx(path: Path) -> tuple[list[Document], dict[str, Any], list[str]]:
    source = DocxDocument(str(path))
    documents: list[Document] = []
    for index, paragraph in enumerate(source.paragraphs):
        if paragraph.text.strip():
            documents.append(Document(
                page_content=paragraph.text,
                metadata={"element_type": "paragraph", "paragraph_index": index},
            ))
    for table_index, table in enumerate(source.tables):
        for row_index, row in enumerate(table.rows):
            text = " | ".join(cell.text.strip() for cell in row.cells)
            if text.strip(" |"): 
                documents.append(Document(
                    page_content=text,
                    metadata={
                        "element_type": "table_row",
                        "table_index": table_index,
                        "row_index": row_index,
                    },
                ))
    props = source.core_properties
    intrinsic = {
        "title": props.title or None,
        "author": props.author or None,
        "created": props.created.isoformat() if props.created else None,
        "modified": props.modified.isoformat() if props.modified else None,
    }
    return documents, {key: value for key, value in intrinsic.items() if value is not None}, []


def extract(path: Path) -> tuple[list[Document], dict[str, Any], list[str]]:
    handlers = {
        ".md": load_markdown,
        ".txt": load_text,
        ".pdf": load_pdf,
        ".docx": load_docx,
    }
    try:
        return handlers[path.suffix.lower()](path)
    except KeyError as exc:
        raise ValueError(f"Unsupported file type: {path.suffix}") from exc


def _json_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [_json_value(item) for item in value]
    if isinstance(value, tuple):
        return [_json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)
