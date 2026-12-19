"""Analytics (computed strictly from real DB records) and HTML/PDF report routes."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Incident, ReportRecord, Server
from backend.routes.security import verify_api_token
from backend.schemas import ReportGenerateRequest
from services.report_service import generate_daily_health_report, generate_incident_report

router = APIRouter(tags=["Analytics & Reports"])


@router.get("/analytics")
def get_analytics(db: Session = Depends(get_db)) -> Dict[str, Any]:
    incidents = db.query(Incident).all()
    servers = db.query(Server).all()

    total_incidents = len(incidents)
    resolved = [i for i in incidents if i.status == "Resolved"]
    active = [i for i in incidents if i.status != "Resolved"]
    recurring = [i for i in incidents if i.occurrence_count > 1]

    # Recommendation acceptance rate (over incidents where engineer gave acceptance feedback)
    acceptance_known = [i for i in incidents if i.recommendation_accepted is not None]
    acceptance_rate = (
        round(100.0 * sum(1 for i in acceptance_known if i.recommendation_accepted) / len(acceptance_known), 1)
        if acceptance_known
        else None
    )

    # Solution success vs failure rate (over incidents where solution outcome was recorded)
    outcome_known = [i for i in incidents if i.solution_worked is not None]
    successful_rate = (
        round(100.0 * sum(1 for i in outcome_known if i.solution_worked) / len(outcome_known), 1)
        if outcome_known
        else None
    )
    failed_rate = (
        round(100.0 * sum(1 for i in outcome_known if not i.solution_worked) / len(outcome_known), 1)
        if outcome_known
        else None
    )

    # MTTR (Mean Time To Resolution in seconds)
    durations = [i.resolution_duration_seconds for i in resolved if i.resolution_duration_seconds is not None]
    avg_mttr_seconds = round(sum(durations) / len(durations), 1) if durations else None

    # Memory usage & Before-Memory vs After-Memory actual DB comparison
    with_memory = [i for i in incidents if i.memory_used]
    without_memory = [i for i in incidents if not i.memory_used]

    with_mem_durations = [
        i.resolution_duration_seconds for i in with_memory if i.resolution_duration_seconds is not None
    ]
    without_mem_durations = [
        i.resolution_duration_seconds for i in without_memory if i.resolution_duration_seconds is not None
    ]

    with_mem_accept = [i for i in with_memory if i.recommendation_accepted is not None]
    without_mem_accept = [i for i in without_memory if i.recommendation_accepted is not None]

    synced_experiences = sum(1 for i in incidents if i.hindsight_sync_status == "Synced")
    confirmed_experiences = sum(
        1 for i in incidents if i.actual_root_cause.strip() or i.successful_solution.strip()
    )

    severity_dist = dict(Counter(i.severity for i in incidents))
    type_dist = dict(Counter(i.incident_type for i in incidents))

    return {
        "fleet": {
            "total_servers": len(servers),
            "healthy_servers": sum(1 for s in servers if s.status == "Healthy"),
            "warning_servers": sum(1 for s in servers if s.status == "Warning"),
            "critical_servers": sum(1 for s in servers if s.status == "Critical"),
        },
        "incidents": {
            "total": total_incidents,
            "active": len(active),
            "resolved": len(resolved),
            "recurring": len(recurring),
            "severity_distribution": severity_dist,
            "type_distribution": type_dist,
        },
        "learning": {
            "stored_confirmed_experiences": confirmed_experiences,
            "hindsight_synced_count": synced_experiences,
            "memory_retrieval_usage_count": len(with_memory),
            "memory_retrieval_usage_pct": round(100.0 * len(with_memory) / total_incidents, 1)
            if total_incidents
            else 0.0,
            "recommendation_acceptance_rate_pct": acceptance_rate,
            "successful_solution_rate_pct": successful_rate,
            "failed_solution_rate_pct": failed_rate,
            "average_resolution_time_seconds": avg_mttr_seconds,
            "before_vs_after_memory": {
                "without_memory_count": len(without_memory),
                "without_memory_avg_mttr_seconds": round(
                    sum(without_mem_durations) / len(without_mem_durations), 1
                )
                if without_mem_durations
                else None,
                "without_memory_acceptance_pct": round(
                    100.0 * sum(1 for i in without_mem_accept if i.recommendation_accepted) / len(without_mem_accept),
                    1,
                )
                if without_mem_accept
                else None,
                "with_memory_count": len(with_memory),
                "with_memory_avg_mttr_seconds": round(
                    sum(with_mem_durations) / len(with_mem_durations), 1
                )
                if with_mem_durations
                else None,
                "with_memory_acceptance_pct": round(
                    100.0 * sum(1 for i in with_mem_accept if i.recommendation_accepted) / len(with_mem_accept),
                    1,
                )
                if with_mem_accept
                else None,
            },
        },
    }


@router.get("/reports")
def list_reports(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(ReportRecord).order_by(ReportRecord.created_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "report_code": r.report_code,
            "report_type": r.report_type,
            "incident_code": r.incident_code,
            "title": r.title,
            "html_path": r.html_path,
            "pdf_path": r.pdf_path,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/reports/generate", dependencies=[Depends(verify_api_token)])
def generate_report_route(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if payload.report_type == "incident":
        if not payload.incident_code:
            raise HTTPException(status_code=400, detail="incident_code is required for incident reports.")
        try:
            rec = generate_incident_report(db, payload.incident_code)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    else:
        rec = generate_daily_health_report(db)

    return {
        "report_code": rec.report_code,
        "report_type": rec.report_type,
        "incident_code": rec.incident_code,
        "title": rec.title,
        "html_path": rec.html_path,
        "pdf_path": rec.pdf_path,
        "created_at": rec.created_at.isoformat(),
    }


@router.get("/reports/{report_code}/download")
def download_report(
    report_code: str,
    fmt: str = Query(default="html", pattern="^(html|pdf)$"),
    db: Session = Depends(get_db),
):
    rec = db.query(ReportRecord).filter(ReportRecord.report_code == report_code).first()
    if rec is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    path = Path(rec.html_path if fmt == "html" else rec.pdf_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Generated report file is missing on disk.")
    media_type = "text/html" if fmt == "html" else "application/pdf"
    return FileResponse(path=str(path), filename=path.name, media_type=media_type)
