"""Engineer feedback, resolution, and Hindsight experience retention routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from agents.graph import resume_workflow_after_feedback
from backend.database import get_db
from backend.models import FeedbackRecord, Incident, Server
from backend.routes.incidents import find_incident_by_key, serialize_incident
from backend.routes.security import verify_api_token
from backend.schemas import FeedbackRequest, ResolveRequest

router = APIRouter(tags=["Engineer Feedback & Resolution"])


def _safe_list(text: str) -> List[str]:
    try:
        val = json.loads(text) if text else []
        return val if isinstance(val, list) else []
    except Exception:
        return []


def _apply_feedback_and_retain(
    db: Session,
    inc: Incident,
    *,
    action: str,
    actual_root_cause: str,
    resolution_steps: str,
    attempted_solution: str,
    comments: str,
    submitted_by: str,
    recommendation_accepted: bool | None,
    retain_in_hindsight: bool,
    runbook_ref: str = "",
) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    attempted = _safe_list(inc.attempted_solutions_json)
    failed = _safe_list(inc.failed_solutions_json)

    if attempted_solution and attempted_solution not in attempted:
        attempted.append(attempted_solution)
    if action == "solution_failed":
        failed_entry = attempted_solution or resolution_steps or comments or "Attempted remediation failed"
        if failed_entry not in failed:
            failed.append(failed_entry)
        inc.solution_worked = False
        if recommendation_accepted is None:
            recommendation_accepted = False
    elif action in ("resolved", "solution_worked"):
        inc.solution_worked = True
        if recommendation_accepted is None:
            recommendation_accepted = True
        if resolution_steps:
            inc.successful_solution = resolution_steps
        elif attempted_solution:
            inc.successful_solution = attempted_solution

    if actual_root_cause:
        inc.actual_root_cause = actual_root_cause
    if resolution_steps:
        inc.resolution_steps = resolution_steps
    if comments:
        inc.engineer_comments = (
            f"{inc.engineer_comments}\n{comments}".strip() if inc.engineer_comments else comments
        )
    if recommendation_accepted is not None:
        inc.recommendation_accepted = recommendation_accepted
    if runbook_ref:
        inc.runbook_ref = runbook_ref

    inc.attempted_solutions_json = json.dumps(attempted)
    inc.failed_solutions_json = json.dumps(failed)

    if action == "resolved":
        inc.status = "Resolved"
        inc.resolved_at = now_utc
        det = inc.detected_at
        if det and det.tzinfo is None:
            det = det.replace(tzinfo=timezone.utc)
        inc.resolution_duration_seconds = (
            max(1, int((now_utc - det).total_seconds())) if det else None
        )
        # Update server status if no other active Critical/Warning incidents exist
        other_active = (
            db.query(Incident)
            .filter(
                Incident.server_name == inc.server_name,
                Incident.incident_code != inc.incident_code,
                Incident.status.in_(["Open", "Analyzing", "Awaiting Feedback", "Escalated"]),
            )
            .all()
        )
        srv = db.query(Server).filter(Server.name == inc.server_name).first()
        if srv is not None:
            if any(o.severity == "Critical" for o in other_active):
                srv.status = "Critical"
            elif any(o.severity == "Warning" for o in other_active):
                srv.status = "Warning"
            else:
                srv.status = "Healthy"
    elif action == "unresolved":
        inc.status = "Open"
    elif action == "escalated":
        inc.status = "Escalated"

    retain_result: Dict[str, Any] = {"ok": False, "sync_status": inc.hindsight_sync_status}
    if retain_in_hindsight and (
        inc.actual_root_cause.strip() or inc.successful_solution.strip() or failed
    ):
        successful_list = [inc.successful_solution] if inc.successful_solution else []
        resumed = resume_workflow_after_feedback(
            {
                "incident_id": inc.incident_code,
                "server_name": inc.server_name,
                "incident_type": inc.incident_type,
                "severity": inc.severity,
                "raw_logs": inc.raw_logs,
                "metrics": json.loads(inc.metrics_json or "{}"),
                "feedback_submitted": True,
                "feedback_action": action,
                "actual_root_cause": inc.actual_root_cause,
                "resolution_steps": inc.resolution_steps,
                "attempted_solutions": attempted,
                "successful_solutions": successful_list,
                "failed_solutions": failed,
                "engineer_comments": inc.engineer_comments,
                "resolution_time_seconds": inc.resolution_duration_seconds,
                "runbooks": [{"filename": inc.runbook_ref}] if inc.runbook_ref else [],
                "workflow_status": "resolved" if action == "resolved" else "awaiting_feedback",
                "trace": [],
            }
        )
        retain_result = resumed.get("hindsight_retain_result") or {}
        inc.hindsight_sync_status = retain_result.get("sync_status", "Failed")
        if retain_result.get("operation_id"):
            inc.hindsight_memory_ref = str(retain_result["operation_id"])

    fb = FeedbackRecord(
        incident_code=inc.incident_code,
        action=action,
        actual_root_cause=actual_root_cause,
        resolution_steps=resolution_steps,
        comments=comments,
        submitted_by=submitted_by,
        hindsight_synced=bool(retain_result.get("ok", False)),
        hindsight_error=str(retain_result.get("error") or ""),
    )
    db.add(fb)
    db.commit()
    db.refresh(inc)

    return {
        "incident": serialize_incident(inc),
        "hindsight_retain": retain_result,
        "feedback_id": fb.id,
    }


@router.post("/incidents/{incident_id}/feedback", dependencies=[Depends(verify_api_token)])
def submit_feedback(
    incident_id: str,
    payload: FeedbackRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    inc = find_incident_by_key(db, incident_id)
    return _apply_feedback_and_retain(
        db,
        inc,
        action=payload.action,
        actual_root_cause=payload.actual_root_cause,
        resolution_steps=payload.resolution_steps,
        attempted_solution=payload.attempted_solution,
        comments=payload.comments,
        submitted_by=payload.submitted_by,
        recommendation_accepted=payload.recommendation_accepted,
        retain_in_hindsight=payload.retain_in_hindsight,
        runbook_ref=payload.runbook_ref,
    )


@router.post("/incidents/{incident_id}/resolve", dependencies=[Depends(verify_api_token)])
def resolve_incident(
    incident_id: str,
    payload: ResolveRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    inc = find_incident_by_key(db, incident_id)
    return _apply_feedback_and_retain(
        db,
        inc,
        action="resolved",
        actual_root_cause=payload.actual_root_cause,
        resolution_steps=payload.resolution_steps,
        attempted_solution=payload.successful_solution or payload.resolution_steps,
        comments=payload.comments,
        submitted_by=payload.submitted_by,
        recommendation_accepted=True,
        retain_in_hindsight=payload.retain_in_hindsight,
    )
