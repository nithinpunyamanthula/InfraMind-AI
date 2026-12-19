"""SQLAlchemy ORM models for servers, metrics, incidents, feedback, and reports."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Server(Base):
    """Monitored server (simulated or live local host)."""

    __tablename__ = "servers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    hostname: Mapped[str] = mapped_column(String(120), nullable=False)
    os_type: Mapped[str] = mapped_column(String(40), nullable=False)
    environment: Mapped[str] = mapped_column(String(40), default="production")
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1")
    status: Mapped[str] = mapped_column(String(20), default="Healthy", index=True)
    mode: Mapped[str] = mapped_column(String(20), default="simulation", index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MetricSnapshot(Base):
    """Time-series infrastructure metric snapshot for a server."""

    __tablename__ = "metric_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    server_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False)
    ram_percent: Mapped[float] = mapped_column(Float, nullable=False)
    disk_percent: Mapped[float] = mapped_column(Float, nullable=False)
    network_in_kbps: Mapped[float] = mapped_column(Float, default=0.0)
    network_out_kbps: Mapped[float] = mapped_column(Float, default=0.0)
    uptime_seconds: Mapped[int] = mapped_column(Integer, default=0)
    active_processes: Mapped[int] = mapped_column(Integer, default=0)
    service_available: Mapped[bool] = mapped_column(Boolean, default=True)
    error_count: Mapped[int] = mapped_column(Integer, default=0)
    mode: Mapped[str] = mapped_column(String(20), default="simulation", index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    top_processes_json: Mapped[str] = mapped_column(Text, default="[]")
    raw_logs: Mapped[str] = mapped_column(Text, default="")


class Incident(Base):
    """Infrastructure incident with AI root-cause analysis, feedback, and memory sync state."""

    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    server_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Open", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    raw_logs: Mapped[str] = mapped_column(Text, default="")
    metrics_json: Mapped[str] = mapped_column(Text, default="{}")

    # AI Analysis (kept strictly distinct from confirmed facts)
    probable_root_cause: Mapped[str] = mapped_column(Text, default="")
    ai_analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    recommended_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    retrieved_memories_json: Mapped[str] = mapped_column(Text, default="[]")
    memory_used: Mapped[bool] = mapped_column(Boolean, default=False)

    # Confirmed Engineer Ground Truth
    actual_root_cause: Mapped[str] = mapped_column(Text, default="")
    resolution_steps: Mapped[str] = mapped_column(Text, default="")
    attempted_solutions_json: Mapped[str] = mapped_column(Text, default="[]")
    successful_solution: Mapped[str] = mapped_column(Text, default="")
    failed_solutions_json: Mapped[str] = mapped_column(Text, default="[]")
    engineer_comments: Mapped[str] = mapped_column(Text, default="")
    recommendation_accepted: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    solution_worked: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Hindsight Memory Sync Tracking
    hindsight_sync_status: Mapped[str] = mapped_column(String(32), default="Pending")
    hindsight_memory_ref: Mapped[str] = mapped_column(String(128), default="")
    runbook_ref: Mapped[str] = mapped_column(String(128), default="")

    # Provenance & Deduplication
    mode: Mapped[str] = mapped_column(String(20), default="simulation", index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class FeedbackRecord(Base):
    """Audit trail of engineer feedback submissions."""

    __tablename__ = "feedback_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    actual_root_cause: Mapped[str] = mapped_column(Text, default="")
    resolution_steps: Mapped[str] = mapped_column(Text, default="")
    comments: Mapped[str] = mapped_column(Text, default="")
    submitted_by: Mapped[str] = mapped_column(String(80), default="On-Call Engineer")
    hindsight_synced: Mapped[bool] = mapped_column(Boolean, default=False)
    hindsight_error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReportRecord(Base):
    """Generated HTML/PDF incident and health reports."""

    __tablename__ = "report_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    report_type: Mapped[str] = mapped_column(String(40), nullable=False)
    incident_code: Mapped[str] = mapped_column(String(32), default="")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    html_path: Mapped[str] = mapped_column(Text, default="")
    pdf_path: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
