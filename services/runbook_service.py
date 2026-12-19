"""Markdown runbook indexing and lightweight retrieval service (with optional ChromaDB)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from backend.config import get_settings


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def list_runbooks() -> List[Dict[str, Any]]:
    """Load all Markdown runbooks from the runbooks directory."""
    settings = get_settings()
    runbook_dir = settings.runbooks_dir
    items: List[Dict[str, Any]] = []
    for md_file in sorted(runbook_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        first_line = content.splitlines()[0].lstrip("# ").strip() if content else md_file.stem
        items.append(
            {
                "filename": md_file.name,
                "slug": md_file.stem,
                "title": first_line,
                "path": str(md_file),
                "content": content,
            }
        )
    return items


def retrieve_relevant_runbooks(query: str, incident_type: str = "", top_k: int = 2) -> List[Dict[str, Any]]:
    """Retrieve the best matching runbooks via keyword overlap (or ChromaDB if enabled)."""
    runbooks = list_runbooks()
    if not runbooks:
        return []

    query_tokens = _tokenize(f"{incident_type} {query}")
    scored: List[tuple[float, Dict[str, Any]]] = []
    for rb in runbooks:
        doc_tokens = _tokenize(f"{rb['title']} {rb['slug'].replace('_', ' ')} {rb['content']}")
        if not query_tokens or not doc_tokens:
            score = 0.0
        else:
            overlap = len(query_tokens & doc_tokens)
            # Boost exact incident type or title token hits
            title_tokens = _tokenize(f"{rb['title']} {rb['slug'].replace('_', ' ')}")
            title_hits = len(_tokenize(incident_type) & title_tokens) * 3.0
            score = overlap + title_hits
        scored.append((score, rb))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "filename": rb["filename"],
            "title": rb["title"],
            "score": round(score, 2),
            "content": rb["content"],
        }
        for score, rb in scored[:top_k]
        if score > 0 or not query_tokens
    ] or [
        {
            "filename": runbooks[0]["filename"],
            "title": runbooks[0]["title"],
            "score": 0.0,
            "content": runbooks[0]["content"],
        }
    ]
