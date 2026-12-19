"""Recommendation ranking, validation, feedback checkpoint, Hindsight retention, and reporting."""

from __future__ import annotations

from typing import Any, Dict, List

from agents.state import IncidentAgentState
from memory.retain import retain_incident_experience


def rank_recommendations(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    analysis = dict(state.get("analysis_result") or {})
    recs: List[str] = list(analysis.get("recommended_actions", []))
    failed_actions = [f.lower() for f in (state.get("previous_failed_actions") or [])]

    # Prioritize memory-grounded verified actions and demote/flag failed actions
    def _score(action: str) -> int:
        lower = action.lower()
        if any(f_item in lower for f_item in failed_actions if len(f_item) > 8):
            return -10
        if "[memory" in lower or "historical" in lower or "confirmed" in lower:
            return 10
        if "verify" in lower or "inspect" in lower or "check" in lower:
            return 5
        return 1

    ranked = sorted(recs, key=_score, reverse=True)
    analysis["recommended_actions"] = ranked
    trace.append(f"rank_recommendations: {len(ranked)} actions ranked")
    return {"ranked_recommendations": ranked, "analysis_result": analysis, "trace": trace}


def validate_recommendations(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    analysis = dict(state.get("analysis_result") or {})
    # Safety guard: remove any unsafe automated destructive commands and enforce human approval
    dangerous_tokens = ("rm -rf", "shutdown -h", "kill -9", "drop database", "format c:")
    safe_recs: List[str] = []
    for rec in analysis.get("recommended_actions", []):
        if any(tok in rec.lower() for tok in dangerous_tokens):
            safe_recs.append("[BLOCKED UNSAFE COMMAND - ENGINEER MANUAL REVIEW REQUIRED]")
        else:
            safe_recs.append(rec)
    analysis["recommended_actions"] = safe_recs
    analysis["requires_human_approval"] = True

    needs_escalation = bool(
        state.get("insufficient_evidence")
        or (state.get("severity") == "Critical" and not safe_recs)
    )
    trace.append(f"validate_recommendations: safe_count={len(safe_recs)}, escalate={needs_escalation}")
    return {
        "analysis_result": analysis,
        "ranked_recommendations": safe_recs,
        "escalation_required": needs_escalation,
        "trace": trace,
    }


def request_engineer_feedback(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    submitted = bool(state.get("feedback_submitted", False))
    status = "resolved" if state.get("feedback_action") == "resolved" else (
        "escalated" if state.get("escalation_required") or state.get("feedback_action") == "escalated" else "awaiting_feedback"
    )
    trace.append(f"request_engineer_feedback: submitted={submitted}, status={status}")
    return {"workflow_status": status, "trace": trace}


def store_confirmed_experience(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    if not state.get("feedback_submitted"):
        trace.append("store_confirmed_experience: skipped (awaiting engineer confirmation)")
        return {
            "hindsight_retain_result": {"ok": False, "sync_status": "Pending"},
            "trace": trace,
        }

    retain_res = retain_incident_experience(
        incident_id=state.get("incident_id", "INC-000"),
        server_name=state.get("server_name", "unknown"),
        incident_type=state.get("incident_type", "Unknown"),
        severity=state.get("severity", "Warning"),
        error_logs=state.get("raw_logs") or "",
        metrics=state.get("metrics") or {},
        confirmed_root_cause=state.get("actual_root_cause") or "",
        attempted_solutions=state.get("attempted_solutions") or [],
        successful_solutions=state.get("successful_solutions") or [],
        failed_solutions=state.get("failed_solutions") or [],
        engineer_feedback=state.get("engineer_comments") or "",
        resolution_time_seconds=state.get("resolution_time_seconds"),
        runbook_reference=(state.get("runbooks") or [{}])[0].get("filename", "") if state.get("runbooks") else "",
        bank_id=state.get("bank_id"),
    )
    trace.append(f"store_confirmed_experience: sync_status={retain_res.get('sync_status')}")
    return {"hindsight_retain_result": retain_res, "trace": trace}


def generate_incident_report_node(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    summary = {
        "incident_id": state.get("incident_id"),
        "server_name": state.get("server_name"),
        "severity": state.get("severity"),
        "workflow_status": state.get("workflow_status", "awaiting_feedback"),
        "memory_route": state.get("memory_route", "unknown"),
        "provider_used": state.get("provider_used", "unknown"),
        "hindsight_sync": (state.get("hindsight_retain_result") or {}).get("sync_status", "Pending"),
    }
    trace.append("generate_incident_report: summary prepared")
    return {"report_summary": summary, "trace": trace}
