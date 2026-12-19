"""Hindsight RECALL module: retrieves relevant past incidents, successes, and failures."""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from backend.config import redact_secrets
from memory.hindsight_client import HindsightClientWrapper

logger = logging.getLogger("inframind.hindsight.recall")

_INCIDENT_ID_RE = re.compile(r"\b(INC-\d+|DEMO-\d+)\b", re.IGNORECASE)


def _extract_field(text: str, prefix: str) -> str:
    pattern = re.compile(rf"^{re.escape(prefix)}\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
    m = pattern.search(text or "")
    return m.group(1).strip() if m else ""


def recall_incident_memories(
    *,
    query: str,
    server_name: Optional[str] = None,
    incident_type: Optional[str] = None,
    tags: Optional[List[str]] = None,
    max_tokens: int = 2048,
    bank_id: Optional[str] = None,
    client_wrapper: Optional[HindsightClientWrapper] = None,
) -> Dict[str, Any]:
    """Retrieve historical incident experiences from Hindsight Cloud via `client.recall()`."""
    wrapper = client_wrapper or HindsightClientWrapper()
    target_bank = bank_id or wrapper.settings.hindsight_bank_id

    if not wrapper.is_configured:
        return {
            "ok": False,
            "configured": False,
            "bank_id": target_bank,
            "memories": [],
            "supporting_incident_ids": [],
            "successful_solutions": [],
            "failed_solutions": [],
            "error": "HINDSIGHT_API_KEY is not configured.",
        }

    contextual_query = query
    if server_name or incident_type:
        contextual_query = (
            f"Server: {server_name or 'any'} | Incident Type: {incident_type or 'any'} | "
            f"Query: {query}"
        )

    try:
        client = wrapper.get_client()
        kwargs: Dict[str, Any] = {
            "bank_id": target_bank,
            "query": contextual_query,
            "max_tokens": max_tokens,
            "budget": "mid",
            "include_source_facts": True,
        }
        if tags:
            kwargs["tags"] = tags
            kwargs["tags_match"] = "any"

        resp = client.recall(**kwargs)
        raw_results = getattr(resp, "results", []) or []

        memories: List[Dict[str, Any]] = []
        supporting_ids: List[str] = []
        successful_solutions: List[str] = []
        failed_solutions: List[str] = []

        for item in raw_results:
            text = getattr(item, "text", "") or ""
            meta = getattr(item, "metadata", None) or {}
            doc_id = getattr(item, "document_id", None) or meta.get("incident_id") or ""
            if not doc_id:
                m = _INCIDENT_ID_RE.search(text)
                if m:
                    doc_id = m.group(1).upper()

            if doc_id and doc_id not in supporting_ids:
                supporting_ids.append(doc_id)

            root_cause = _extract_field(text, "Confirmed Root Cause")
            succ = _extract_field(text, "Successful Solutions")
            fail = _extract_field(text, "Failed Solutions (DO NOT REPEAT WITHOUT NEW EVIDENCE)") or _extract_field(text, "Failed Solutions")
            srv = meta.get("server_name") or _extract_field(text, "Server")

            if succ and succ.lower() not in ("none", "none confirmed"):
                successful_solutions.append(f"{doc_id or 'Past Incident'}: {succ}")
            if fail and fail.lower() != "none":
                failed_solutions.append(f"{doc_id or 'Past Incident'}: {fail}")

            memories.append(
                {
                    "memory_id": getattr(item, "id", ""),
                    "incident_id": doc_id or "Unknown",
                    "server_name": srv,
                    "memory_type": getattr(item, "type", "experience"),
                    "context": getattr(item, "context", "") or "",
                    "root_cause": root_cause,
                    "successful_solution": succ,
                    "failed_solution": fail,
                    "text": text,
                    "tags": getattr(item, "tags", None) or [],
                    "metadata": meta,
                    "scores": getattr(item, "scores", None),
                    "timestamp": str(getattr(item, "occurred_start", None) or getattr(item, "mentioned_at", "") or ""),
                }
            )

        return {
            "ok": True,
            "configured": True,
            "bank_id": target_bank,
            "memories": memories,
            "supporting_incident_ids": supporting_ids,
            "successful_solutions": successful_solutions,
            "failed_solutions": failed_solutions,
            "error": None,
        }
    except Exception as exc:
        err = redact_secrets(str(exc))
        logger.error("Hindsight recall failed: %s", err)
        return {
            "ok": False,
            "configured": True,
            "bank_id": target_bank,
            "memories": [],
            "supporting_incident_ids": [],
            "successful_solutions": [],
            "failed_solutions": [],
            "error": err,
        }
