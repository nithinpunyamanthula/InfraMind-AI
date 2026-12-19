"""Typed state definition for the InfraMind AI LangGraph workflow."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class IncidentAgentState(TypedDict, total=False):
    # Input incident fields
    incident_id: str
    server_name: str
    title: str
    incident_type: str
    severity: str
    description: str
    raw_logs: str
    metrics: Dict[str, Any]

    # Workflow configuration
    use_memory: bool
    preferred_provider: Optional[str]
    bank_id: Optional[str]
    generate_report_on_finish: bool

    # Validation & Routing
    is_valid: bool
    validation_error: str
    insufficient_evidence: bool
    memory_route: str  # no_memory | similar_incident_found | previous_solution_failed | memory_disabled
    api_failure: bool
    api_error: str
    escalation_required: bool

    # Enriched Context
    log_analysis: Dict[str, Any]
    retrieved_memories: List[Dict[str, Any]]
    supporting_incident_ids: List[str]
    successful_past_solutions: List[str]
    previous_failed_actions: List[str]
    runbooks: List[Dict[str, Any]]

    # AI Output
    analysis_result: Dict[str, Any]
    provider_used: str
    ranked_recommendations: List[str]

    # Engineer Feedback (Human-in-the-loop resumption)
    feedback_submitted: bool
    feedback_action: str
    actual_root_cause: str
    resolution_steps: str
    attempted_solutions: List[str]
    successful_solutions: List[str]
    failed_solutions: List[str]
    engineer_comments: str
    resolution_time_seconds: Optional[int]

    # Persistence & Report
    hindsight_retain_result: Dict[str, Any]
    report_summary: Dict[str, Any]
    workflow_status: str  # awaiting_feedback | resolved | escalated | failed
    trace: List[str]
