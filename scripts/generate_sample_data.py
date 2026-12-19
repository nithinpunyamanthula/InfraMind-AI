"""Generate 32 realistic synthetic incidents & baseline metric history in SQLite."""

from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import db_session, init_db  # noqa: E402
from backend.models import Incident, MetricSnapshot, Server  # noqa: E402
from monitoring.simulator import SIMULATED_FLEET  # noqa: E402

SAMPLE_TEMPLATES = [
    ("Linux-01", "High CPU Usage", "Critical", "Python batch_worker.py infinite retry loop", "Fixed loop termination & restarted batch-processor-service", ["Increased thread pool size"], "high_cpu_usage.md"),
    ("Linux-01", "High CPU Usage", "Critical", "Unscheduled pigz nightly backup compression saturating cores", "Throttled pigz with nice -n 19 and moved schedule to 02:00 UTC", [], "high_cpu_usage.md"),
    ("Linux-02", "Disk Space Shortage", "Critical", "Rotated application logs blocked by stale logrotate lock", "Removed stale lockfile and compressed /var/log/app archives", ["Cleared /tmp only (freed <100MB)"], "disk_space_shortage.md"),
    ("Linux-02", "Disk Space Shortage", "Warning", "Docker build cache consuming 84% of /var", "Pruned dangling build cache older than 7 days", [], "disk_space_shortage.md"),
    ("Windows-01", "Service Unavailable", "Critical", "InfraWorkerService crashed due to missing TLS cert path", "Restored cert path in config and started InfraWorkerService", ["Restarted service without fixing config"], "service_unavailability.md"),
    ("Windows-01", "Application Crash", "Critical", "Unhandled AccessViolation in legacy native DLL bridge", "Rolled back DLL bridge to v2.4.1", [], "application_crash.md"),
    ("Database-01", "Database Connection Failure", "Critical", "PostgreSQL max_connections exhausted by leaked idle-in-transaction sessions", "Terminated idle transactions and enabled PgBouncer transaction pooling", ["Increased statement_timeout only"], "database_connection_errors.md"),
    ("Database-01", "High CPU Usage", "Warning", "Missing composite index on audit_events(tenant_id, created_at)", "Added concurrent composite index reducing query CPU by 65%", [], "high_cpu_usage.md"),
    ("API-Server-01", "Memory Leak", "Critical", "Unbounded in-memory response cache in Node api-gateway.js", "Added 512MB LRU eviction bound and performed rolling restart", ["Increased heap flag without LRU cap"], "high_memory_consumption.md"),
    ("API-Server-01", "API Timeout", "Warning", "Upstream payment-auth-upstream DNS cache TTL expired under load", "Enabled local DNS caching and circuit breaker backoff", [], "api_timeout.md"),
    ("Web-Server-01", "HTTP 500 Errors", "Critical", "Missing tenant_config key in order_serializer.py after v1.8 deploy", "Deployed defensive dict.get() hotfix and verified 200 OK rate", ["Cleared nginx proxy cache"], "repeated_http_500_errors.md"),
    ("Web-Server-01", "Network Connectivity Problems", "Warning", "TLS session ticket key mismatch across web nodes", "Synchronized TLS session ticket rotation key across cluster", [], "network_connectivity_problems.md"),
]


def generate_sample_data(count: int = 32, clear_existing_synthetic: bool = True) -> int:
    """Populate SQLite with 6 simulated servers, metric history, and >=30 synthetic incidents."""
    init_db()
    now = datetime.now(timezone.utc)

    with db_session() as db:
        if clear_existing_synthetic:
            db.query(Incident).filter(Incident.is_synthetic.is_(True)).delete()
            db.query(MetricSnapshot).filter(MetricSnapshot.is_synthetic.is_(True)).delete()
            db.query(Server).filter(Server.is_synthetic.is_(True)).delete()
            db.flush()

        for srv in SIMULATED_FLEET:
            db.add(
                Server(
                    name=srv["name"],
                    hostname=srv["hostname"],
                    os_type=srv["os_type"],
                    environment=srv["environment"],
                    ip_address=srv["ip_address"],
                    status="Healthy",
                    mode="simulation",
                    is_synthetic=True,
                    last_seen=now,
                )
            )
            # 6 hours of metric history (every 30 mins -> 12 points per server)
            for step in range(12):
                ts = now - timedelta(minutes=30 * (11 - step))
                db.add(
                    MetricSnapshot(
                        server_name=srv["name"],
                        timestamp=ts,
                        cpu_percent=round(random.uniform(22.0, 58.0), 1),
                        ram_percent=round(random.uniform(35.0, 68.0), 1),
                        disk_percent=round(random.uniform(38.0, 74.0), 1),
                        network_in_kbps=round(random.uniform(300.0, 1200.0), 1),
                        network_out_kbps=round(random.uniform(200.0, 950.0), 1),
                        uptime_seconds=86400 * (step + 5),
                        active_processes=random.randint(90, 180),
                        service_available=True,
                        error_count=0,
                        mode="simulation",
                        is_synthetic=True,
                        top_processes_json="[]",
                        raw_logs=f"[SYNTHETIC] Baseline telemetry for {srv['name']}",
                    )
                )

        for idx in range(1, count + 1):
            tpl = SAMPLE_TEMPLATES[(idx - 1) % len(SAMPLE_TEMPLATES)]
            srv_name, inc_type, severity, root_cause, success_sol, failed_sols, runbook = tpl
            detected = now - timedelta(hours=(count - idx) * 3 + 1)

            # Mix resolved, recurring, memory-assisted, and open incidents realistically
            is_open = idx > count - 3
            used_memory = idx > 10 and idx % 2 == 0
            dur = (
                random.randint(180, 420)
                if used_memory
                else random.randint(600, 1450)
            )
            resolved_at = None if is_open else detected + timedelta(seconds=dur)
            status = "Open" if is_open else "Resolved"

            cpu_val = 93.0 if "CPU" in inc_type else round(random.uniform(35.0, 72.0), 1)
            ram_val = 92.5 if "Memory" in inc_type else round(random.uniform(42.0, 74.0), 1)
            disk_val = 96.0 if "Disk" in inc_type else round(random.uniform(40.0, 72.0), 1)

            code = f"INC-{idx:03d}"
            db.add(
                Incident(
                    incident_code=code,
                    server_name=srv_name,
                    title=f"[SYNTHETIC] {inc_type} on {srv_name} (#{idx})",
                    incident_type=inc_type,
                    severity=severity,
                    status=status,
                    description=f"Synthetic sample incident #{idx} for demonstration and analytics.",
                    raw_logs=f"[SYNTHETIC] {srv_name} {inc_type}: {root_cause}",
                    metrics_json=json.dumps(
                        {
                            "cpu_percent": cpu_val,
                            "ram_percent": ram_val,
                            "disk_percent": disk_val,
                            "error_count": 0 if is_open else random.randint(2, 15),
                        }
                    ),
                    probable_root_cause=root_cause if not is_open else "",
                    ai_analysis_json=json.dumps(
                        {
                            "incident_id": code,
                            "incident_type": inc_type,
                            "severity": severity,
                            "probable_root_cause": root_cause,
                            "supporting_evidence": [f"[SYNTHETIC] CPU={cpu_val}%, RAM={ram_val}%, Disk={disk_val}%"],
                            "historical_incidents": [],
                            "recommended_actions": [success_sol],
                            "previous_failed_actions": failed_sols,
                            "preventive_measures": ["Monitor thresholds and keep runbook updated."],
                            "uncertainties": [],
                            "requires_human_approval": True,
                        }
                    ),
                    recommended_actions_json=json.dumps([success_sol]),
                    retrieved_memories_json="[]",
                    memory_used=used_memory,
                    actual_root_cause="" if is_open else root_cause,
                    resolution_steps="" if is_open else success_sol,
                    attempted_solutions_json=json.dumps([] if is_open else [*failed_sols, success_sol]),
                    successful_solution="" if is_open else success_sol,
                    failed_solutions_json=json.dumps([] if is_open else failed_sols),
                    engineer_comments="" if is_open else f"[SYNTHETIC] Verified resolution for {code}.",
                    recommendation_accepted=None if is_open else (True if used_memory or idx % 3 != 0 else False),
                    solution_worked=None if is_open else (False if (idx % 7 == 0 and failed_sols) else True),
                    hindsight_sync_status="Pending",
                    runbook_ref=runbook,
                    mode="simulation",
                    is_synthetic=True,
                    occurrence_count=2 if idx % 5 == 0 else 1,
                    detected_at=detected,
                    resolved_at=resolved_at,
                    resolution_duration_seconds=None if is_open else dur,
                )
            )
    return count


if __name__ == "__main__":
    created = generate_sample_data()
    print(f"Generated {created} synthetic sample incidents and 6 simulated servers in SQLite.")
