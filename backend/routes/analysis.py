"""LangGraph AI root cause analysis route."""

from __future__ import annotations

import json
from typing import Any, Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from agents.graph import run_incident_analysis_workflow
from backend.database import get_db
from backend.routes.incidents import find_incident_by_key, serialize_incident
from backend.routes.security import verify_api_token
from backend.schemas import AnalyzeRequest

router = APIRouter(tags=["AI Analysis"])


@router.post("/incidents/{incident_id}/analyze", dependencies=[Depends(verify_api_token)])
def analyze_incident_route(
    incident_id: str,
    payload: AnalyzeRequest = AnalyzeRequest(),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    inc = find_incident_by_key(db, incident_id)
    metrics = json.loads(inc.metrics_json or "{}")

    initial_state = {
        "incident_id": inc.incident_code,
        "server_name": inc.server_name,
        "title": inc.title,
        "incident_type": inc.incident_type,
        "severity": inc.severity,
        "description": inc.description,
        "raw_logs": inc.raw_logs,
        "metrics": metrics,
        "use_memory": payload.use_memory,
        "preferred_provider": payload.llm_provider,
        "feedback_submitted": False,
        "trace": [],
    }

    result = run_incident_analysis_workflow(initial_state)
    analysis = result.get("analysis_result") or {}
    memories = result.get("retrieved_memories") or []
    runbooks = result.get("runbooks") or []

    inc.probable_root_cause = analysis.get("probable_root_cause", "")
    inc.ai_analysis_json = json.dumps(analysis)
    inc.recommended_actions_json = json.dumps(analysis.get("recommended_actions", []))
    inc.retrieved_memories_json = json.dumps(memories)
    inc.memory_used = bool(payload.use_memory and len(memories) > 0)
    if runbooks and not inc.runbook_ref:
        inc.runbook_ref = runbooks[0].get("filename", "")
    if inc.status == "Open":
        inc.status = "Awaiting Feedback" if not result.get("escalation_required") else "Escalated"

    db.commit()
    db.refresh(inc)

    return {
        "incident": serialize_incident(inc),
        "analysis": analysis,
        "provider_used": result.get("provider_used", "unknown"),
        "memory_route": result.get("memory_route", "unknown"),
        "retrieved_memories": memories,
        "runbooks": runbooks,
        "api_failure": result.get("api_failure", False),
        "api_error": result.get("api_error", ""),
        "workflow_status": result.get("workflow_status", "awaiting_feedback"),
        "trace": result.get("trace", []),
    }
