"""Explicitly seed Hindsight Cloud with verified demo memories (never runs automatically)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import db_session, init_db  # noqa: E402
from backend.models import Incident  # noqa: E402
from memory.hindsight_client import HindsightClientWrapper  # noqa: E402
from memory.retain import retain_incident_experience  # noqa: E402


def seed_hindsight(limit: int = 10) -> None:
    wrapper = HindsightClientWrapper()
    health = wrapper.health_check()
    if not health.get("connected"):
        print(f"Cannot seed Hindsight Cloud: {health.get('error')}")
        sys.exit(1)

    init_db()
    synced = 0
    with db_session() as db:
        resolved = (
            db.query(Incident)
            .filter(Incident.status == "Resolved", Incident.actual_root_cause != "")
            .order_by(Incident.id.asc())
            .limit(limit)
            .all()
        )
        for inc in resolved:
            res = retain_incident_experience(
                incident_id=inc.incident_code,
                server_name=inc.server_name,
                incident_type=inc.incident_type,
                severity=inc.severity,
                error_logs=inc.raw_logs,
                metrics=json.loads(inc.metrics_json or "{}"),
                confirmed_root_cause=inc.actual_root_cause,
                attempted_solutions=json.loads(inc.attempted_solutions_json or "[]"),
                successful_solutions=[inc.successful_solution] if inc.successful_solution else [],
                failed_solutions=json.loads(inc.failed_solutions_json or "[]"),
                engineer_feedback=inc.engineer_comments,
                resolution_time_seconds=inc.resolution_duration_seconds,
                runbook_reference=inc.runbook_ref,
                client_wrapper=wrapper,
            )
            inc.hindsight_sync_status = res.get("sync_status", "Failed")
            if res.get("ok"):
                inc.hindsight_memory_ref = str(res.get("operation_id") or inc.incident_code)
                synced += 1
            print(f"{inc.incident_code}: {res.get('sync_status')} ({res.get('error') or 'ok'})")
    print(f"Seeded {synced} confirmed incident experiences into Hindsight bank '{wrapper.settings.hindsight_bank_id}'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Hindsight Cloud with demo incident memories.")
    parser.add_argument("--limit", type=int, default=10, help="Maximum resolved incidents to upload (default: 10)")
    args = parser.parse_args()
    seed_hindsight(limit=args.limit)
