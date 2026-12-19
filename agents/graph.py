"""LangGraph compiled stateful workflow with conditional routing and feedback resumption."""

from __future__ import annotations

from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from agents.incident_agent import (
    analyze_logs_node,
    classify_incident,
    determine_severity,
    receive_incident,
    validate_input,
)
from agents.recommendation_agent import (
    generate_incident_report_node,
    rank_recommendations,
    request_engineer_feedback,
    store_confirmed_experience,
    validate_recommendations,
)
from agents.root_cause_agent import (
    generate_probable_root_causes,
    retrieve_hindsight_memories,
    retrieve_relevant_runbooks,
)
from agents.state import IncidentAgentState


def _route_after_validation(state: IncidentAgentState) -> str:
    if not state.get("is_valid", True):
        return "escalate"
    if state.get("insufficient_evidence", False):
        return "insufficient_evidence"
    return "continue"


def _route_after_memory(state: IncidentAgentState) -> str:
    # All memory routes still proceed through runbooks & log analysis,
    # while preserving explicit route branch telemetry for observability.
    return "continue"


def _route_after_feedback_request(state: IncidentAgentState) -> str:
    if state.get("feedback_submitted"):
        return "store_experience"
    if state.get("escalation_required"):
        return "report_only"
    return "pause_for_feedback"


def build_incident_graph():
    """Construct and compile the 13-node stateful LangGraph workflow."""
    builder = StateGraph(IncidentAgentState)

    builder.add_node("receive_incident", receive_incident)
    builder.add_node("validate_input", validate_input)
    builder.add_node("classify_incident", classify_incident)
    builder.add_node("determine_severity", determine_severity)
    builder.add_node("retrieve_hindsight_memories", retrieve_hindsight_memories)
    builder.add_node("retrieve_relevant_runbooks", retrieve_relevant_runbooks)
    builder.add_node("analyze_logs", analyze_logs_node)
    builder.add_node("generate_probable_root_causes", generate_probable_root_causes)
    builder.add_node("rank_recommendations", rank_recommendations)
    builder.add_node("validate_recommendations", validate_recommendations)
    builder.add_node("request_engineer_feedback", request_engineer_feedback)
    builder.add_node("store_confirmed_experience", store_confirmed_experience)
    builder.add_node("generate_incident_report", generate_incident_report_node)

    builder.add_edge(START, "receive_incident")
    builder.add_edge("receive_incident", "validate_input")

    builder.add_conditional_edges(
        "validate_input",
        _route_after_validation,
        {
            "escalate": "generate_incident_report",
            "insufficient_evidence": "retrieve_relevant_runbooks",
            "continue": "classify_incident",
        },
    )

    builder.add_edge("classify_incident", "determine_severity")
    builder.add_edge("determine_severity", "retrieve_hindsight_memories")
    builder.add_conditional_edges(
        "retrieve_hindsight_memories",
        _route_after_memory,
        {"continue": "retrieve_relevant_runbooks"},
    )
    builder.add_edge("retrieve_relevant_runbooks", "analyze_logs")
    builder.add_edge("analyze_logs", "generate_probable_root_causes")
    builder.add_edge("generate_probable_root_causes", "rank_recommendations")
    builder.add_edge("rank_recommendations", "validate_recommendations")
    builder.add_edge("validate_recommendations", "request_engineer_feedback")

    builder.add_conditional_edges(
        "request_engineer_feedback",
        _route_after_feedback_request,
        {
            "store_experience": "store_confirmed_experience",
            "report_only": "generate_incident_report",
            "pause_for_feedback": END,
        },
    )

    builder.add_edge("store_confirmed_experience", "generate_incident_report")
    builder.add_edge("generate_incident_report", END)

    return builder.compile()


INCIDENT_GRAPH = build_incident_graph()


def run_incident_analysis_workflow(initial_state: IncidentAgentState) -> Dict[str, Any]:
    """Run the LangGraph incident workflow from intake through AI recommendation & feedback pause."""
    return dict(INCIDENT_GRAPH.invoke(initial_state))


def resume_workflow_after_feedback(state_with_feedback: IncidentAgentState) -> Dict[str, Any]:
    """Resume workflow from engineer feedback -> Hindsight retention -> report summary."""
    state_copy = dict(state_with_feedback)
    state_copy["feedback_submitted"] = True
    step1 = store_confirmed_experience(state_copy)
    state_copy.update(step1)
    step2 = generate_incident_report_node(state_copy)
    state_copy.update(step2)
    return state_copy
