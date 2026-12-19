"""Hindsight REFLECT module: cross-incident pattern analysis & preventive insights."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from backend.config import redact_secrets
from memory.hindsight_client import HindsightClientWrapper

logger = logging.getLogger("inframind.hindsight.reflect")

DEFAULT_REFLECT_PROMPT = (
    "Analyze all confirmed historical infrastructure incidents in this memory bank. "
    "Identify: (1) recurring infrastructure problems, (2) most common confirmed root causes, "
    "(3) effective troubleshooting strategies, (4) repeated failed solutions to avoid, "
    "and (5) preventive maintenance opportunities. Cite only recorded incident IDs and facts."
)


def reflect_on_incidents(
    *,
    query: Optional[str] = None,
    bank_id: Optional[str] = None,
    client_wrapper: Optional[HindsightClientWrapper] = None,
) -> Dict[str, Any]:
    """Synthesize patterns across stored incidents using Hindsight `client.reflect()`."""
    wrapper = client_wrapper or HindsightClientWrapper()
    target_bank = bank_id or wrapper.settings.hindsight_bank_id
    prompt = query or DEFAULT_REFLECT_PROMPT

    if not wrapper.is_configured:
        return {
            "ok": False,
            "configured": False,
            "bank_id": target_bank,
            "reflection_text": "",
            "based_on": [],
            "error": "HINDSIGHT_API_KEY is not configured.",
        }

    try:
        client = wrapper.get_client()
        resp = client.reflect(
            bank_id=target_bank,
            query=prompt,
            budget="low",
            context="InfraMind AI cross-incident engineering reflection",
            include_facts=True,
        )
        based_on_raw = getattr(resp, "based_on", None) or []
        based_on = []
        for item in based_on_raw:
            if hasattr(item, "model_dump"):
                based_on.append(item.model_dump())
            else:
                based_on.append(str(item))

        return {
            "ok": True,
            "configured": True,
            "bank_id": target_bank,
            "reflection_text": getattr(resp, "text", "") or "",
            "based_on": based_on,
            "error": None,
        }
    except Exception as exc:
        err = redact_secrets(str(exc))
        logger.error("Hindsight reflect failed: %s", err)
        return {
            "ok": False,
            "configured": True,
            "bank_id": target_bank,
            "reflection_text": "",
            "based_on": [],
            "error": err,
        }
