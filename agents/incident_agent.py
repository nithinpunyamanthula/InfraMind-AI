"""Incident intake, validation, classification, severity, and log analysis nodes."""

from __future__ import annotations

from typing import Any, Dict

from agents.state import IncidentAgentState
from monitoring.log_analyzer import analyze_logs


def receive_incident(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    trace.append(f"receive_incident: {state.get('incident_id')} on {state.get('server_name')}")
    return {"trace": trace}


def validate_input(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    server_name = (state.get("server_name") or "").strip()
    incident_id = (state.get("incident_id") or "").strip()
    metrics = state.get("metrics") or {}
    logs = (state.get("raw_logs") or "").strip()

    if not server_name or not incident_id:
        trace.append("validate_input: invalid (missing incident_id or server_name)")
        return {
            "is_valid": False,
            "validation_error": "Missing required incident_id or server_name.",
            "escalation_required": True,
            "workflow_status": "escalated",
            "trace": trace,
        }

    insufficient = not metrics and not logs and not (state.get("description") or "").strip()
    trace.append(f"validate_input: valid (insufficient_evidence={insufficient})")
    return {
        "is_valid": True,
        "validation_error": "",
        "insufficient_evidence": insufficient,
        "trace": trace,
    }


def classify_incident(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    inc_type = (state.get("incident_type") or "").strip()
    logs = (state.get("raw_logs") or "").lower()
    metrics = state.get("metrics") or {}

    if not inc_type or inc_type == "Unknown":
        if float(metrics.get("cpu_percent", 0)) >= 75:
            inc_type = "High CPU Usage"
        elif float(metrics.get("ram_percent", 0)) >= 75:
            inc_type = "Memory Exhaustion"
        elif float(metrics.get("disk_percent", 0)) >= 80:
            inc_type = "Disk Space Shortage"
        elif "500" in logs:
            inc_type = "HTTP 500 Errors"
        elif "timeout" in logs:
            inc_type = "API Timeout"
        elif "database" in logs or "connection slots" in logs:
            inc_type = "Database Connection Failure"
        else:
            inc_type = "Application Error"

    trace.append(f"classify_incident: {inc_type}")
    return {"incident_type": inc_type, "trace": trace}


def determine_severity(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    sev = state.get("severity") or "Warning"
    metrics = state.get("metrics") or {}
    cpu = float(metrics.get("cpu_percent", 0))
    ram = float(metrics.get("ram_percent", 0))
    disk = float(metrics.get("disk_percent", 0))

    if cpu >= 90 or ram >= 90 or disk >= 95 or metrics.get("service_available") is False:
        sev = "Critical"
    elif sev not in ("Info", "Warning", "Critical"):
        sev = "Warning"

    trace.append(f"determine_severity: {sev}")
    return {"severity": sev, "trace": trace}


def analyze_logs_node(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    parsed = analyze_logs(state.get("raw_logs") or "")
    trace.append(
        f"analyze_logs: {parsed['error_line_count']} error/warn lines, "
        f"{len(parsed['detected_signatures'])} signatures"
    )
    return {"log_analysis": parsed, "trace": trace}
