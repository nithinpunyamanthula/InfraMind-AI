"""Incident CRUD and lookup routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.config import sanitize_untrusted_log
from backend.database import get_db
from backend.models import Incident, Server
from backend.routes.security import verify_api_token
from backend.schemas import IncidentCreate
from monitoring.detector import _next_incident_code

router = APIRouter(tags=["Incidents"])


def _safe_json(text: str, default: Any) -> Any:
    try:
        return json.loads(text) if text else default
    except Exception:
        return default


def serialize_incident(inc: Incident) -> Dict[str, Any]:
    return {
        "id": inc.id,
        "incident_code": inc.incident_code,
        "server_name": inc.server_name,
        "title": inc.title,
        "incident_type": inc.incident_type,
        "severity": inc.severity,
        "status": inc.status,
        "description": inc.description,
        "raw_logs": inc.raw_logs,
        "metrics": _safe_json(inc.metrics_json, {}),
        "probable_root_cause": inc.probable_root_cause,
        "ai_analysis": _safe_json(inc.ai_analysis_json, None),
        "recommended_actions": _safe_json(inc.recommended_actions_json, []),
        "retrieved_memories": _safe_json(inc.retrieved_memories_json, []),
        "memory_used": inc.memory_used,
        "actual_root_cause": inc.actual_root_cause,
        "resolution_steps": inc.resolution_steps,
        "attempted_solutions": _safe_json(inc.attempted_solutions_json, []),
        "successful_solution": inc.successful_solution,
        "failed_solutions": _safe_json(inc.failed_solutions_json, []),
        "engineer_comments": inc.engineer_comments,
        "recommendation_accepted": inc.recommendation_accepted,
        "solution_worked": inc.solution_worked,
        "hindsight_sync_status": inc.hindsight_sync_status,
        "hindsight_memory_ref": inc.hindsight_memory_ref,
        "runbook_ref": inc.runbook_ref,
        "mode": inc.mode,
        "is_synthetic": inc.is_synthetic,
        "occurrence_count": inc.occurrence_count,
        "detected_at": inc.detected_at.isoformat() if inc.detected_at else None,
        "resolved_at": inc.resolved_at.isoformat() if inc.resolved_at else None,
        "resolution_duration_seconds": inc.resolution_duration_seconds,
    }


def find_incident_by_key(db: Session, incident_key: str) -> Incident:
    query = db.query(Incident)
    if incident_key.isdigit():
        inc = query.filter(Incident.id == int(incident_key)).first()
    else:
        inc = query.filter(Incident.incident_code == incident_key).first()
    if inc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_key}' not found.",
        )
    return inc


@router.get("/incidents")
def list_incidents(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    severity: Optional[str] = Query(default=None),
    server_name: Optional[str] = Query(default=None),
    mode: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    query = db.query(Incident)
    if status_filter:
        query = query.filter(Incident.status == status_filter)
    if severity:
        query = query.filter(Incident.severity == severity)
    if server_name:
        query = query.filter(Incident.server_name == server_name)
    if mode:
        query = query.filter(Incident.mode == mode)

    rows = query.order_by(Incident.detected_at.desc()).limit(limit).all()
    return [serialize_incident(r) for r in rows]


@router.get("/incidents/{incident_id}")
def get_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    inc = find_incident_by_key(db, incident_id)
    return serialize_incident(inc)


@router.post("/incidents", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_api_token)])
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    srv = db.query(Server).filter(Server.name == payload.server_name).first()
    if srv is None:
        srv = Server(
            name=payload.server_name,
            hostname=f"{payload.server_name.lower()}.internal",
            os_type="Linux" if "win" not in payload.server_name.lower() else "Windows",
            environment="production",
            status="Critical" if payload.severity == "Critical" else "Warning",
            mode=payload.mode,
            is_synthetic=payload.is_synthetic,
        )
        db.add(srv)

    if not payload.skip_dedup:
        existing = (
            db.query(Incident)
            .filter(
                Incident.server_name == payload.server_name,
                Incident.incident_type == payload.incident_type,
                Incident.status.in_(["Open", "Analyzing", "Awaiting Feedback"]),
            )
            .order_by(Incident.detected_at.desc())
            .first()
        )
        if existing is not None:
            existing.occurrence_count += 1
            db.commit()
            db.refresh(existing)
            return serialize_incident(existing)

    code = _next_incident_code(db)
    inc = Incident(
        incident_code=code,
        server_name=payload.server_name,
        title=payload.title,
        incident_type=payload.incident_type,
        severity=payload.severity,
        status="Open",
        description=payload.description,
        raw_logs=sanitize_untrusted_log(payload.raw_logs),
        metrics_json=json.dumps(payload.metrics),
        mode=payload.mode,
        is_synthetic=payload.is_synthetic,
        detected_at=datetime.now(timezone.utc),
    )
    db.add(inc)
    db.commit()
    db.refresh(inc)
    return serialize_incident(inc)
