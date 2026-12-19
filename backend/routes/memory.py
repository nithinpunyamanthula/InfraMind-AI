"""Hindsight memory retain, recall, reflect, and inspection routes."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query

from backend.routes.security import verify_api_token
from backend.schemas import MemoryRecallRequest, MemoryReflectRequest, MemoryRetainRequest
from memory.hindsight_client import HindsightClientWrapper
from memory.recall import recall_incident_memories
from memory.reflect import reflect_on_incidents
from memory.retain import retain_incident_experience

router = APIRouter(tags=["Hindsight Memory"])


@router.get("/memory/status")
def memory_status(bank_id: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    wrapper = HindsightClientWrapper()
    return wrapper.health_check(bank_id=bank_id)


@router.get("/memory/list")
def memory_list(
    bank_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> Dict[str, Any]:
    wrapper = HindsightClientWrapper()
    return wrapper.list_memories(bank_id=bank_id, limit=limit)


@router.post("/memory/retain", dependencies=[Depends(verify_api_token)])
def memory_retain(payload: MemoryRetainRequest) -> Dict[str, Any]:
    return retain_incident_experience(
        incident_id=payload.incident_id,
        server_name=payload.server_name,
        incident_type=payload.incident_type,
        severity=payload.severity,
        error_logs=payload.error_logs,
        metrics=payload.metrics,
        confirmed_root_cause=payload.confirmed_root_cause,
        attempted_solutions=payload.attempted_solutions,
        successful_solutions=payload.successful_solutions,
        failed_solutions=payload.failed_solutions,
        engineer_feedback=payload.engineer_feedback,
        resolution_time_seconds=payload.resolution_time_seconds,
        runbook_reference=payload.runbook_reference,
        bank_id=payload.bank_id,
    )


@router.post("/memory/recall")
def memory_recall(payload: MemoryRecallRequest) -> Dict[str, Any]:
    return recall_incident_memories(
        query=payload.query,
        server_name=payload.server_name,
        incident_type=payload.incident_type,
        tags=payload.tags,
        max_tokens=payload.max_tokens,
        bank_id=payload.bank_id,
    )


@router.post("/memory/reflect")
def memory_reflect(payload: MemoryReflectRequest) -> Dict[str, Any]:
    return reflect_on_incidents(
        query=payload.query,
        bank_id=payload.bank_id,
    )
