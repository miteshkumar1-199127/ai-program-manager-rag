from pathlib import Path


SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf", ".docx"}
TEMPORARY_PREFIXES = ("~$", ".~")


def discover_sources(root: Path) -> list[Path]:
    """Return supported corpus files recursively in deterministic order."""
    if not root.exists():
        raise FileNotFoundError(f"Corpus directory does not exist: {root}")

    sources: list[Path] = []
    for path in root.rglob("*"):
        relative_parts = path.relative_to(root).parts
        if not path.is_file() or any(part.startswith(".") for part in relative_parts):
            continue
        if path.name.lower().startswith("readme"):
            continue
        if path.name.startswith(TEMPORARY_PREFIXES):
            continue
        if path.name.endswith(".metadata.json"):
            continue
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            sources.append(path)
    return sorted(sources, key=lambda item: item.as_posix().lower())

