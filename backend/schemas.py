"""Pydantic v2 schemas for API I/O, structured AI Root Cause Analysis, and Memory."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class RootCauseAnalysisOutput(BaseModel):
    """Structured AI Root Cause Analysis contract (Module 5)."""

    incident_id: str
    incident_type: str
    severity: Literal["Info", "Warning", "Critical"]
    probable_root_cause: str = ""
    supporting_evidence: List[str] = Field(default_factory=list)
    historical_incidents: List[str] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    previous_failed_actions: List[str] = Field(default_factory=list)
    preventive_measures: List[str] = Field(default_factory=list)
    uncertainties: List[str] = Field(default_factory=list)
    requires_human_approval: bool = True


class ProcessInfo(BaseModel):
    pid: int
    name: str
    cpu_percent: float
    memory_percent: float


class MetricPayload(BaseModel):
    server_name: str
    timestamp: datetime
    cpu_percent: float
    ram_percent: float
    disk_percent: float
    network_in_kbps: float = 0.0
    network_out_kbps: float = 0.0
    uptime_seconds: int = 0
    active_processes: int = 0
    service_available: bool = True
    error_count: int = 0
    mode: Literal["simulation", "live"] = "simulation"
    is_synthetic: bool = True
    top_processes: List[ProcessInfo] = Field(default_factory=list)
    raw_logs: str = ""


class ServerOut(BaseModel):
    id: int
    name: str
    hostname: str
    os_type: str
    environment: str
    ip_address: str
    status: str
    mode: str
    is_synthetic: bool
    last_seen: datetime
    latest_metrics: Optional[Dict[str, Any]] = None


class IncidentCreate(BaseModel):
    server_name: str = Field(..., min_length=1, max_length=80)
    title: str = Field(..., min_length=3, max_length=200)
    incident_type: str = Field(default="High CPU Usage", max_length=80)
    severity: Literal["Info", "Warning", "Critical"] = "Warning"
    description: str = ""
    raw_logs: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)
    mode: Literal["simulation", "live"] = "simulation"
    is_synthetic: bool = True
    skip_dedup: bool = False


class IncidentOut(BaseModel):
    id: int
    incident_code: str
    server_name: str
    title: str
    incident_type: str
    severity: str
    status: str
    description: str
    raw_logs: str
    metrics: Dict[str, Any] = Field(default_factory=dict)
    probable_root_cause: str = ""
    ai_analysis: Optional[Dict[str, Any]] = None
    recommended_actions: List[str] = Field(default_factory=list)
    retrieved_memories: List[Dict[str, Any]] = Field(default_factory=list)
    memory_used: bool = False
    actual_root_cause: str = ""
    resolution_steps: str = ""
    attempted_solutions: List[str] = Field(default_factory=list)
    successful_solution: str = ""
    failed_solutions: List[str] = Field(default_factory=list)
    engineer_comments: str = ""
    recommendation_accepted: Optional[bool] = None
    solution_worked: Optional[bool] = None
    hindsight_sync_status: str = "Pending"
    hindsight_memory_ref: str = ""
    runbook_ref: str = ""
    mode: str = "simulation"
    is_synthetic: bool = True
    occurrence_count: int = 1
    detected_at: datetime
    resolved_at: Optional[datetime] = None
    resolution_duration_seconds: Optional[int] = None


class AnalyzeRequest(BaseModel):
    use_memory: bool = True
    llm_provider: Optional[Literal["groq", "ollama", "fallback"]] = None


class FeedbackRequest(BaseModel):
    action: Literal[
        "resolved",
        "unresolved",
        "solution_worked",
        "solution_failed",
        "escalated",
    ]
    actual_root_cause: str = ""
    resolution_steps: str = ""
    attempted_solution: str = ""
    comments: str = ""
    submitted_by: str = "On-Call Engineer"
    recommendation_accepted: Optional[bool] = None
    retain_in_hindsight: bool = True
    runbook_ref: str = ""


class ResolveRequest(BaseModel):
    actual_root_cause: str = Field(..., min_length=3)
    resolution_steps: str = Field(..., min_length=3)
    successful_solution: str = ""
    comments: str = ""
    submitted_by: str = "On-Call Engineer"
    retain_in_hindsight: bool = True


class MemoryRetainRequest(BaseModel):
    incident_id: str
    server_name: str
    incident_type: str
    severity: str
    error_logs: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)
    confirmed_root_cause: str
    attempted_solutions: List[str] = Field(default_factory=list)
    successful_solutions: List[str] = Field(default_factory=list)
    failed_solutions: List[str] = Field(default_factory=list)
    engineer_feedback: str = ""
    resolution_time_seconds: Optional[int] = None
    runbook_reference: str = ""
    bank_id: Optional[str] = None


class MemoryRecallRequest(BaseModel):
    query: str = Field(..., min_length=2)
    server_name: Optional[str] = None
    incident_type: Optional[str] = None
    tags: Optional[List[str]] = None
    max_tokens: int = 2048
    bank_id: Optional[str] = None


class MemoryReflectRequest(BaseModel):
    query: str = Field(..., min_length=2)
    bank_id: Optional[str] = None


class ReportGenerateRequest(BaseModel):
    report_type: Literal["incident", "daily_health"] = "incident"
    incident_code: Optional[str] = None


class SimulationGenerateRequest(BaseModel):
    scenario: Literal[
        "healthy",
        "high_cpu_python_loop",
        "high_cpu_backup_compression",
        "memory_leak",
        "disk_full",
        "db_connection_error",
        "api_timeout",
        "http_500_spike",
        "service_unavailable",
        "random_spike",
    ] = "random_spike"
    server_name: Optional[str] = None
    auto_detect: bool = True
