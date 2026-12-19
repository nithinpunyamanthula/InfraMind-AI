"""Incident detection engine with thresholds, persistence windows, deduplication, and recovery."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.config import Settings, get_settings
from backend.models import Incident, MetricSnapshot, Server
from monitoring.log_analyzer import analyze_logs

# In-memory persistence counters per (server_name, incident_type)
_BREACH_STREAKS: Dict[str, int] = {}


def reset_detection_state() -> None:
    """Reset persistence streak counters (useful in tests and clean demo resets)."""
    _BREACH_STREAKS.clear()


def _next_incident_code(db: Session) -> str:
    """Generate sequential incident code like INC-001."""
    count = db.query(Incident).count()
    candidate_num = count + 1
    while db.query(Incident).filter(Incident.incident_code == f"INC-{candidate_num:03d}").first():
        candidate_num += 1
    return f"INC-{candidate_num:03d}"


def evaluate_thresholds(
    metric: Dict[str, Any],
    recent_metrics: List[MetricSnapshot] | None = None,
    settings: Settings | None = None,
) -> List[Dict[str, Any]]:
    """Evaluate resource thresholds, memory leak trends, and log signatures."""
    cfg = settings or get_settings()
    findings: List[Dict[str, Any]] = []

    cpu = float(metric.get("cpu_percent", 0.0))
    ram = float(metric.get("ram_percent", 0.0))
    disk = float(metric.get("disk_percent", 0.0))
    service_ok = bool(metric.get("service_available", True))
    error_count = int(metric.get("error_count", 0))

    # CPU thresholds
    if cpu >= cfg.cpu_critical_threshold:
        findings.append(
            {
                "incident_type": "High CPU Usage",
                "severity": "Critical",
                "title": f"Critical CPU utilization ({cpu:.1f}%) on {metric['server_name']}",
                "description": f"CPU reached {cpu:.1f}%, exceeding critical threshold ({cfg.cpu_critical_threshold}%).",
            }
        )
    elif cpu >= cfg.cpu_warning_threshold:
        findings.append(
            {
                "incident_type": "High CPU Usage",
                "severity": "Warning",
                "title": f"Elevated CPU utilization ({cpu:.1f}%) on {metric['server_name']}",
                "description": f"CPU reached {cpu:.1f}%, exceeding warning threshold ({cfg.cpu_warning_threshold}%).",
            }
        )

    # RAM thresholds & leak trend evidence
    ram_trend_rising = False
    if recent_metrics and len(recent_metrics) >= 3:
        last_three = [m.ram_percent for m in recent_metrics[:3]][::-1]
        if last_three[0] < last_three[1] < last_three[2] < ram and (ram - last_three[0]) >= 10.0:
            ram_trend_rising = True

    if ram >= cfg.ram_critical_threshold:
        inc_type = "Memory Leak" if ram_trend_rising else "Memory Exhaustion"
        findings.append(
            {
                "incident_type": inc_type,
                "severity": "Critical",
                "title": f"Critical {inc_type} ({ram:.1f}%) on {metric['server_name']}",
                "description": f"RAM reached {ram:.1f}% (critical >= {cfg.ram_critical_threshold}%).",
            }
        )
    elif ram >= cfg.ram_warning_threshold:
        findings.append(
            {
                "incident_type": "Memory Exhaustion",
                "severity": "Warning",
                "title": f"High memory consumption ({ram:.1f}%) on {metric['server_name']}",
                "description": f"RAM reached {ram:.1f}% (warning >= {cfg.ram_warning_threshold}%).",
            }
        )

    # Disk thresholds
    if disk >= cfg.disk_critical_threshold:
        findings.append(
            {
                "incident_type": "Disk Space Shortage",
                "severity": "Critical",
                "title": f"Critical disk space shortage ({disk:.1f}%) on {metric['server_name']}",
                "description": f"Disk utilization at {disk:.1f}% (critical >= {cfg.disk_critical_threshold}%).",
            }
        )
    elif disk >= cfg.disk_warning_threshold:
        findings.append(
            {
                "incident_type": "Disk Space Shortage",
                "severity": "Warning",
                "title": f"Disk space warning ({disk:.1f}%) on {metric['server_name']}",
                "description": f"Disk utilization at {disk:.1f}% (warning >= {cfg.disk_warning_threshold}%).",
            }
        )

    # Service availability
    if not service_ok:
        findings.append(
            {
                "incident_type": "Service Unavailable",
                "severity": "Critical",
                "title": f"Service unavailable on {metric['server_name']}",
                "description": "Health probe reported service unavailable.",
            }
        )

    # Log-based signatures
    log_analysis = analyze_logs(metric.get("raw_logs", ""))
    existing_types = {f["incident_type"] for f in findings}
    for sig in log_analysis["detected_signatures"]:
        if sig["incident_type"] not in existing_types:
            findings.append(
                {
                    "incident_type": sig["incident_type"],
                    "severity": sig["severity"],
                    "title": f"{sig['incident_type']} on {metric['server_name']}",
                    "description": sig["signal"],
                }
            )
            existing_types.add(sig["incident_type"])

    if (
        error_count >= cfg.error_rate_warning or log_analysis["repeated_errors"]
    ) and not any(
        t in existing_types
        for t in ("HTTP 500 Errors", "Database Connection Failure", "API Timeout", "Application Crash")
    ):
        sev = "Critical" if error_count >= cfg.error_rate_critical else "Warning"
        findings.append(
            {
                "incident_type": "Repeated Application Errors",
                "severity": sev,
                "title": f"Repeated application errors ({error_count}) on {metric['server_name']}",
                "description": f"Detected {error_count} application error events in latest window.",
            }
        )

    return findings


def _compute_server_status(findings: List[Dict[str, Any]]) -> str:
    if any(f["severity"] == "Critical" for f in findings):
        return "Critical"
    if any(f["severity"] == "Warning" for f in findings):
        return "Warning"
    return "Healthy"


def process_metric_snapshot(
    db: Session,
    metric: Dict[str, Any],
    auto_detect: bool = True,
    persistence_samples: Optional[int] = None,
) -> Dict[str, Any]:
    """Persist server + metric snapshot, run detection with dedup & recovery, return summary."""
    cfg = get_settings()
    req_persistence = persistence_samples if persistence_samples is not None else cfg.detection_persistence_samples
    server_name = metric["server_name"]

    recent = (
        db.query(MetricSnapshot)
        .filter(MetricSnapshot.server_name == server_name)
        .order_by(MetricSnapshot.timestamp.desc())
        .limit(5)
        .all()
    )

    findings = evaluate_thresholds(metric, recent_metrics=recent, settings=cfg) if auto_detect else []
    server_status = _compute_server_status(findings)

    server = db.query(Server).filter(Server.name == server_name).first()
    if server is None:
        server = Server(
            name=server_name,
            hostname=metric.get("hostname", server_name),
            os_type=metric.get("os_type", "Linux"),
            environment=metric.get("environment", "production"),
            ip_address=metric.get("ip_address", "127.0.0.1"),
            status=server_status,
            mode=metric.get("mode", "simulation"),
            is_synthetic=bool(metric.get("is_synthetic", True)),
            last_seen=metric.get("timestamp", datetime.now(timezone.utc)),
        )
        db.add(server)
    else:
        server.status = server_status
        server.mode = metric.get("mode", server.mode)
        server.is_synthetic = bool(metric.get("is_synthetic", server.is_synthetic))
        server.last_seen = metric.get("timestamp", datetime.now(timezone.utc))

    snapshot = MetricSnapshot(
        server_name=server_name,
        timestamp=metric.get("timestamp", datetime.now(timezone.utc)),
        cpu_percent=float(metric["cpu_percent"]),
        ram_percent=float(metric["ram_percent"]),
        disk_percent=float(metric["disk_percent"]),
        network_in_kbps=float(metric.get("network_in_kbps", 0.0)),
        network_out_kbps=float(metric.get("network_out_kbps", 0.0)),
        uptime_seconds=int(metric.get("uptime_seconds", 0)),
        active_processes=int(metric.get("active_processes", 0)),
        service_available=bool(metric.get("service_available", True)),
        error_count=int(metric.get("error_count", 0)),
        mode=metric.get("mode", "simulation"),
        is_synthetic=bool(metric.get("is_synthetic", True)),
        top_processes_json=json.dumps(metric.get("top_processes", [])),
        raw_logs=metric.get("raw_logs", ""),
    )
    db.add(snapshot)

    created_incidents: List[str] = []
    deduplicated_incidents: List[str] = []
    recovered_incidents: List[str] = []

    if auto_detect:
        active_types = {f["incident_type"] for f in findings}
        now_utc = datetime.now(timezone.utc)
        dedup_cutoff = now_utc - timedelta(seconds=cfg.dedup_window_seconds)

        # Track streaks for detected incident types
        for finding in findings:
            streak_key = f"{server_name}::{finding['incident_type']}"
            _BREACH_STREAKS[streak_key] = _BREACH_STREAKS.get(streak_key, 0) + 1
            if _BREACH_STREAKS[streak_key] < req_persistence:
                continue

            existing = (
                db.query(Incident)
                .filter(
                    Incident.server_name == server_name,
                    Incident.incident_type == finding["incident_type"],
                    Incident.status.in_(["Open", "Analyzing", "Awaiting Feedback"]),
                    Incident.detected_at >= dedup_cutoff,
                )
                .order_by(Incident.detected_at.desc())
                .first()
            )
            if existing is not None:
                existing.occurrence_count += 1
                existing.raw_logs = metric.get("raw_logs", existing.raw_logs)
                existing.metrics_json = json.dumps(
                    {
                        "cpu_percent": metric["cpu_percent"],
                        "ram_percent": metric["ram_percent"],
                        "disk_percent": metric["disk_percent"],
                        "error_count": metric.get("error_count", 0),
                        "top_processes": metric.get("top_processes", []),
                    }
                )
                if finding["severity"] == "Critical":
                    existing.severity = "Critical"
                deduplicated_incidents.append(existing.incident_code)
            else:
                code = _next_incident_code(db)
                inc = Incident(
                    incident_code=code,
                    server_name=server_name,
                    title=finding["title"],
                    incident_type=finding["incident_type"],
                    severity=finding["severity"],
                    status="Open",
                    description=finding["description"],
                    raw_logs=metric.get("raw_logs", ""),
                    metrics_json=json.dumps(
                        {
                            "cpu_percent": metric["cpu_percent"],
                            "ram_percent": metric["ram_percent"],
                            "disk_percent": metric["disk_percent"],
                            "network_in_kbps": metric.get("network_in_kbps", 0.0),
                            "network_out_kbps": metric.get("network_out_kbps", 0.0),
                            "error_count": metric.get("error_count", 0),
                            "service_available": metric.get("service_available", True),
                            "top_processes": metric.get("top_processes", []),
                        }
                    ),
                    mode=metric.get("mode", "simulation"),
                    is_synthetic=bool(metric.get("is_synthetic", True)),
                    detected_at=now_utc,
                )
                db.add(inc)
                db.flush()
                created_incidents.append(code)

        # Recovery detection: clear streaks & note auto-recovery for open non-escalated incidents whose condition cleared
        open_incidents = (
            db.query(Incident)
            .filter(
                Incident.server_name == server_name,
                Incident.status == "Open",
            )
            .all()
        )
        for open_inc in open_incidents:
            if open_inc.incident_type not in active_types:
                _BREACH_STREAKS.pop(f"{server_name}::{open_inc.incident_type}", None)
                # Only auto-recover metric-based open incidents that haven't required manual work yet
                if open_inc.incident_type in ("High CPU Usage", "Memory Exhaustion", "Disk Space Shortage", "Service Unavailable"):
                    open_inc.status = "Resolved"
                    open_inc.resolved_at = now_utc
                    detected_at = open_inc.detected_at
                    if detected_at.tzinfo is None:
                        detected_at = detected_at.replace(tzinfo=timezone.utc)
                    open_inc.resolution_duration_seconds = max(1, int((now_utc - detected_at).total_seconds()))
                    open_inc.engineer_comments = (
                        (open_inc.engineer_comments + "\n").strip()
                        + "[Auto-Recovery] Metrics returned below warning threshold."
                    ).strip()
                    recovered_incidents.append(open_inc.incident_code)

    db.commit()

    return {
        "server_name": server_name,
        "status": server_status,
        "findings": findings,
        "created_incidents": created_incidents,
        "deduplicated_incidents": deduplicated_incidents,
        "recovered_incidents": recovered_incidents,
    }
