"""Monitoring, server inventory, live collection, and simulation routes."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import MetricSnapshot, Server
from backend.routes.security import verify_api_token
from backend.schemas import SimulationGenerateRequest
from monitoring.collector import collect_live_metrics
from monitoring.detector import process_metric_snapshot
from monitoring.simulator import simulate_fleet_snapshot, simulate_scenario

router = APIRouter(tags=["Monitoring & Simulation"])


@router.get("/servers")
def list_servers(
    mode: Optional[str] = Query(default=None, description="Filter by 'simulation' or 'live'"),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    query = db.query(Server)
    if mode:
        query = query.filter(Server.mode == mode)
    servers = query.order_by(Server.name.asc()).all()

    results: List[Dict[str, Any]] = []
    for srv in servers:
        latest = (
            db.query(MetricSnapshot)
            .filter(MetricSnapshot.server_name == srv.name)
            .order_by(MetricSnapshot.timestamp.desc())
            .first()
        )
        latest_dict = None
        if latest:
            latest_dict = {
                "timestamp": latest.timestamp.isoformat(),
                "cpu_percent": latest.cpu_percent,
                "ram_percent": latest.ram_percent,
                "disk_percent": latest.disk_percent,
                "network_in_kbps": latest.network_in_kbps,
                "network_out_kbps": latest.network_out_kbps,
                "uptime_seconds": latest.uptime_seconds,
                "active_processes": latest.active_processes,
                "service_available": latest.service_available,
                "error_count": latest.error_count,
                "top_processes": json.loads(latest.top_processes_json or "[]"),
                "raw_logs": latest.raw_logs,
            }
        results.append(
            {
                "id": srv.id,
                "name": srv.name,
                "hostname": srv.hostname,
                "os_type": srv.os_type,
                "environment": srv.environment,
                "ip_address": srv.ip_address,
                "status": srv.status,
                "mode": srv.mode,
                "is_synthetic": srv.is_synthetic,
                "last_seen": srv.last_seen.isoformat(),
                "latest_metrics": latest_dict,
            }
        )
    return results


@router.get("/metrics")
def get_metrics(
    server_name: Optional[str] = Query(default=None),
    mode: Optional[str] = Query(default=None),
    collect_now: bool = Query(default=False, description="Trigger an immediate sample collection"),
    limit: int = Query(default=60, ge=1, le=500),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    cfg = get_settings()
    active_mode = mode or cfg.monitoring_mode
    collection_events: List[Dict[str, Any]] = []

    if collect_now:
        if active_mode == "live":
            live_sample = collect_live_metrics(server_name=server_name)
            collection_events.append(process_metric_snapshot(db, live_sample, auto_detect=True))
        else:
            for snap in simulate_fleet_snapshot():
                collection_events.append(process_metric_snapshot(db, snap, auto_detect=True))

    query = db.query(MetricSnapshot)
    if server_name:
        query = query.filter(MetricSnapshot.server_name == server_name)
    if mode:
        query = query.filter(MetricSnapshot.mode == mode)

    rows = query.order_by(MetricSnapshot.timestamp.desc()).limit(limit).all()
    items = [
        {
            "id": r.id,
            "server_name": r.server_name,
            "timestamp": r.timestamp.isoformat(),
            "cpu_percent": r.cpu_percent,
            "ram_percent": r.ram_percent,
            "disk_percent": r.disk_percent,
            "network_in_kbps": r.network_in_kbps,
            "network_out_kbps": r.network_out_kbps,
            "uptime_seconds": r.uptime_seconds,
            "active_processes": r.active_processes,
            "service_available": r.service_available,
            "error_count": r.error_count,
            "mode": r.mode,
            "is_synthetic": r.is_synthetic,
            "top_processes": json.loads(r.top_processes_json or "[]"),
            "raw_logs": r.raw_logs,
        }
        for r in rows
    ]
    return {
        "mode": active_mode,
        "count": len(items),
        "collection_events": collection_events,
        "metrics": items,
    }


@router.post("/simulation/generate", dependencies=[Depends(verify_api_token)])
def generate_simulation_event(
    payload: SimulationGenerateRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    metric = simulate_scenario(scenario=payload.scenario, server_name=payload.server_name)
    detection = process_metric_snapshot(
        db,
        metric,
        auto_detect=payload.auto_detect,
        persistence_samples=1,
    )
    return {
        "scenario": payload.scenario,
        "is_synthetic": True,
        "metric": {
            **metric,
            "timestamp": metric["timestamp"].isoformat(),
        },
        "detection": detection,
    }
