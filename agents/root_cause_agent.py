"""Memory recall, runbook retrieval, and AI root cause analysis nodes."""

from __future__ import annotations

from typing import Any, Dict, List

from agents.state import IncidentAgentState
from memory.recall import recall_incident_memories
from services.llm_service import LLMService
from services.runbook_service import retrieve_relevant_runbooks as fetch_runbooks


def retrieve_hindsight_memories(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    if not state.get("use_memory", True):
        trace.append("retrieve_hindsight_memories: bypassed (without-memory mode)")
        return {
            "retrieved_memories": [],
            "supporting_incident_ids": [],
            "successful_past_solutions": [],
            "previous_failed_actions": [],
            "memory_route": "memory_disabled",
            "api_failure": False,
            "trace": trace,
        }

    metrics = state.get("metrics") or {}
    top_procs = ", ".join(p.get("name", "") for p in metrics.get("top_processes", [])[:3])
    query = (
        f"{state.get('incident_type', '')} on {state.get('server_name', '')}. "
        f"Title: {state.get('title', '')}. Top processes: {top_procs}. "
        f"Logs: {(state.get('raw_logs') or '')[:400]}"
    )

    recall_res = recall_incident_memories(
        query=query,
        server_name=state.get("server_name"),
        incident_type=state.get("incident_type"),
        bank_id=state.get("bank_id"),
    )

    if not recall_res["ok"]:
        err = recall_res.get("error") or "Hindsight unavailable"
        trace.append(f"retrieve_hindsight_memories: api_failure ({err})")
        return {
            "retrieved_memories": [],
            "supporting_incident_ids": [],
            "successful_past_solutions": [],
            "previous_failed_actions": [],
            "memory_route": "no_memory",
            "api_failure": recall_res.get("configured", False),
            "api_error": err,
            "trace": trace,
        }

    memories = recall_res["memories"]
    failed = recall_res["failed_solutions"]
    if not memories:
        route = "no_memory"
    elif failed:
        route = "previous_solution_failed"
    else:
        route = "similar_incident_found"

    trace.append(
        f"retrieve_hindsight_memories: route={route}, count={len(memories)}, "
        f"failed_refs={len(failed)}"
    )
    return {
        "retrieved_memories": memories,
        "supporting_incident_ids": recall_res["supporting_incident_ids"],
        "successful_past_solutions": recall_res["successful_solutions"],
        "previous_failed_actions": failed,
        "memory_route": route,
        "api_failure": False,
        "api_error": "",
        "trace": trace,
    }


def retrieve_relevant_runbooks(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    query = f"{state.get('incident_type', '')} {state.get('title', '')} {state.get('raw_logs', '')[:300]}"
    runbooks = fetch_runbooks(
        query=query,
        incident_type=state.get("incident_type", ""),
        top_k=2,
    )
    trace.append(f"retrieve_relevant_runbooks: matched {[r['filename'] for r in runbooks]}")
    return {"runbooks": runbooks, "trace": trace}


def generate_probable_root_causes(state: IncidentAgentState) -> Dict[str, Any]:
    trace = list(state.get("trace", []))
    llm = LLMService()
    res = llm.analyze_incident(
        incident_id=state.get("incident_id", "INC-000"),
        server_name=state.get("server_name", "unknown"),
        incident_type=state.get("incident_type", "Unknown"),
        severity=state.get("severity", "Warning"),
        metrics=state.get("metrics") or {},
        raw_logs=state.get("raw_logs") or "",
        memories=state.get("retrieved_memories") or [],
        runbooks=state.get("runbooks") or [],
        failed_actions=state.get("previous_failed_actions") or [],
        preferred_provider=state.get("preferred_provider"),
    )
    analysis = res["analysis"]
    provider = res["provider_used"]
    trace.append(f"generate_probable_root_causes: provider={provider}")
    return {
        "analysis_result": analysis,
        "provider_used": provider,
        "api_failure": bool(res.get("error") and provider == "deterministic-fallback"),
        "api_error": res.get("error") or state.get("api_error", ""),
        "trace": trace,
    }
