"""Hindsight RETAIN module: persists confirmed incident experiences."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.config import redact_secrets, sanitize_untrusted_log
from memory.hindsight_client import HindsightClientWrapper

logger = logging.getLogger("inframind.hindsight.retain")


def build_incident_memory_content(
    *,
    incident_id: str,
    server_name: str,
    timestamp: str,
    incident_type: str,
    severity: str,
    error_logs: str,
    metrics: Dict[str, Any],
    confirmed_root_cause: str,
    attempted_solutions: List[str],
    successful_solutions: List[str],
    failed_solutions: List[str],
    engineer_feedback: str,
    resolution_time_seconds: Optional[int],
    runbook_reference: str,
) -> str:
    """Format a structured, factual incident experience document for Hindsight."""
    safe_logs = sanitize_untrusted_log(error_logs, max_chars=1500)
    lines = [
        f"INCIDENT EXPERIENCE RECORD: {incident_id}",
        f"Server: {server_name}",
        f"Timestamp: {timestamp}",
        f"Incident Type: {incident_type}",
        f"Severity: {severity}",
        f"System Metrics: {json.dumps(metrics, default=str)}",
        f"Error Logs:\n{safe_logs or 'None recorded'}",
        f"Confirmed Root Cause: {confirmed_root_cause}",
        f"Attempted Solutions: {'; '.join(attempted_solutions) if attempted_solutions else 'None'}",
        f"Successful Solutions: {'; '.join(successful_solutions) if successful_solutions else 'None confirmed'}",
        f"Failed Solutions (DO NOT REPEAT WITHOUT NEW EVIDENCE): {'; '.join(failed_solutions) if failed_solutions else 'None'}",
        f"Engineer Feedback: {engineer_feedback or 'None'}",
        f"Resolution Time Seconds: {resolution_time_seconds if resolution_time_seconds is not None else 'Unresolved'}",
        f"Runbook Reference: {runbook_reference or 'N/A'}",
    ]
    return "\n".join(lines)


def retain_incident_experience(
    *,
    incident_id: str,
    server_name: str,
    incident_type: str,
    severity: str,
    error_logs: str,
    metrics: Dict[str, Any],
    confirmed_root_cause: str,
    attempted_solutions: List[str] | None = None,
    successful_solutions: List[str] | None = None,
    failed_solutions: List[str] | None = None,
    engineer_feedback: str = "",
    resolution_time_seconds: Optional[int] = None,
    runbook_reference: str = "",
    timestamp: Optional[str] = None,
    bank_id: Optional[str] = None,
    client_wrapper: Optional[HindsightClientWrapper] = None,
) -> Dict[str, Any]:
    """Store a confirmed incident experience in Hindsight Cloud via `client.retain()`."""
    wrapper = client_wrapper or HindsightClientWrapper()
    target_bank = bank_id or wrapper.settings.hindsight_bank_id
    ts = timestamp or datetime.now(timezone.utc).isoformat()

    if not confirmed_root_cause.strip() and not (successful_solutions or failed_solutions):
        return {
            "ok": False,
            "sync_status": "Skipped",
            "bank_id": target_bank,
            "error": "Refusing to retain unverified incident without confirmed root cause or solution outcome.",
        }

    if not wrapper.is_configured:
        return {
            "ok": False,
            "sync_status": "NotConfigured",
            "bank_id": target_bank,
            "error": "HINDSIGHT_API_KEY is not configured.",
        }

    content = build_incident_memory_content(
        incident_id=incident_id,
        server_name=server_name,
        timestamp=ts,
        incident_type=incident_type,
        severity=severity,
        error_logs=error_logs,
        metrics=metrics,
        confirmed_root_cause=confirmed_root_cause,
        attempted_solutions=attempted_solutions or [],
        successful_solutions=successful_solutions or [],
        failed_solutions=failed_solutions or [],
        engineer_feedback=engineer_feedback,
        resolution_time_seconds=resolution_time_seconds,
        runbook_reference=runbook_reference,
    )

    tags = [
        server_name.lower(),
        incident_type.lower().replace(" ", "_"),
        severity.lower(),
        "confirmed_incident",
    ]
    metadata = {
        "incident_id": incident_id,
        "server_name": server_name,
        "incident_type": incident_type,
        "severity": severity,
        "has_failed_solution": str(bool(failed_solutions)).lower(),
        "has_successful_solution": str(bool(successful_solutions)).lower(),
        "runbook_reference": runbook_reference or "",
    }

    try:
        wrapper.ensure_bank(target_bank)
        client = wrapper.get_client()
        resp = client.retain(
            bank_id=target_bank,
            content=content,
            timestamp=ts,
            context=f"InfraMind AI confirmed incident experience for {server_name} ({incident_type})",
            document_id=incident_id,
            metadata=metadata,
            tags=tags,
        )
        return {
            "ok": bool(getattr(resp, "success", True)),
            "sync_status": "Synced",
            "bank_id": getattr(resp, "bank_id", target_bank),
            "items_count": getattr(resp, "items_count", 1),
            "operation_id": getattr(resp, "operation_id", None) or incident_id,
            "error": None,
        }
    except Exception as exc:
        err = redact_secrets(str(exc))
        logger.error("Hindsight retain failed for %s: %s", incident_id, err)
        return {
            "ok": False,
            "sync_status": "Failed",
            "bank_id": target_bank,
            "error": err,
        }
