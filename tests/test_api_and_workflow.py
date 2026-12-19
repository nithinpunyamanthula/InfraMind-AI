"""Integration tests for FastAPI endpoints, LangGraph workflow, feedback loop, reports, and cross-session memory."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.database import get_db
from backend.main import app


@pytest.fixture()
def api_client(test_db):
    def _override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_full_api_incident_analysis_feedback_and_report_flow(api_client):
    # Health
    h = api_client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    # Simulate spike -> creates incident
    sim = api_client.post(
        "/simulation/generate",
        json={"scenario": "high_cpu_python_loop", "server_name": "Linux-01", "auto_detect": True},
    )
    assert sim.status_code == 200
    created_codes = sim.json()["detection"]["created_incidents"]
    assert len(created_codes) == 1
    code = created_codes[0]

    # Analyze without memory
    a1 = api_client.post(f"/incidents/{code}/analyze", json={"use_memory": False, "llm_provider": "fallback"})
    assert a1.status_code == 200
    assert a1.json()["analysis"]["incident_id"] == code
    assert a1.json()["workflow_status"] == "awaiting_feedback"

    # Record failed solution feedback first
    fb_fail = api_client.post(
        f"/incidents/{code}/feedback",
        json={
            "action": "solution_failed",
            "attempted_solution": "Restarted nginx reverse proxy",
            "comments": "CPU stayed at 96%",
            "retain_in_hindsight": False,
        },
    )
    assert fb_fail.status_code == 200
    assert "Restarted nginx reverse proxy" in fb_fail.json()["incident"]["failed_solutions"]

    # Resolve incident with confirmed root cause
    res_resp = api_client.post(
        f"/incidents/{code}/resolve",
        json={
            "actual_root_cause": "Infinite loop in batch_worker.py",
            "resolution_steps": "Patched retry loop and restarted batch-processor-service",
            "comments": "Verified stable at 20% CPU",
            "retain_in_hindsight": True,
        },
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["incident"]["status"] == "Resolved"
    assert res_resp.json()["incident"]["actual_root_cause"] == "Infinite loop in batch_worker.py"

    # Analytics reflects recorded DB values
    analytics = api_client.get("/analytics").json()
    assert analytics["incidents"]["resolved"] >= 1
    assert analytics["learning"]["stored_confirmed_experiences"] >= 1

    # Generate HTML + PDF Incident & Daily Reports
    rep_inc = api_client.post("/reports/generate", json={"report_type": "incident", "incident_code": code})
    assert rep_inc.status_code == 200
    rep_data = rep_inc.json()
    assert Path(rep_data["html_path"]).exists()
    assert Path(rep_data["pdf_path"]).exists()

    dl_pdf = api_client.get(f"/reports/{rep_data['report_code']}/download", params={"fmt": "pdf"})
    assert dl_pdf.status_code == 200
    assert dl_pdf.content.startswith(b"%PDF")

    rep_daily = api_client.post("/reports/generate", json={"report_type": "daily_health"})
    assert rep_daily.status_code == 200


def test_cross_session_memory_persistence_with_mocked_hindsight_store(api_client):
    """Verify Session 1 feedback -> Hindsight retain -> Session 2 fresh incident recalls Session 1."""
    in_memory_bank = []

    def fake_retain(**kwargs):
        in_memory_bank.append(kwargs)
        return {"ok": True, "sync_status": "Synced", "bank_id": "demo", "operation_id": kwargs["incident_id"], "error": None}

    def fake_recall(**kwargs):
        memories = [
            {
                "memory_id": f"m-{idx}",
                "incident_id": item["incident_id"],
                "server_name": item["server_name"],
                "memory_type": "experience",
                "root_cause": item["confirmed_root_cause"],
                "successful_solution": "; ".join(item.get("successful_solutions", [])),
                "failed_solution": "; ".join(item.get("failed_solutions", [])),
                "text": f"{item['incident_id']}: {item['confirmed_root_cause']}",
            }
            for idx, item in enumerate(in_memory_bank)
        ]
        return {
            "ok": True,
            "configured": True,
            "bank_id": "demo",
            "memories": memories,
            "supporting_incident_ids": [m["incident_id"] for m in memories],
            "successful_solutions": [m["successful_solution"] for m in memories if m["successful_solution"]],
            "failed_solutions": [m["failed_solution"] for m in memories if m["failed_solution"]],
            "error": None,
        }

    with (
        patch("agents.recommendation_agent.retain_incident_experience", side_effect=fake_retain),
        patch("agents.root_cause_agent.recall_incident_memories", side_effect=fake_recall),
    ):
        # Session 1: Create + Resolve + Retain
        c1 = api_client.post(
            "/incidents",
            json={
                "server_name": "Linux-01",
                "title": "Session 1 High CPU",
                "incident_type": "High CPU Usage",
                "severity": "Critical",
                "raw_logs": "batch_worker spinning at 95%",
                "metrics": {"cpu_percent": 96.0, "top_processes": [{"name": "python3 batch_worker.py", "cpu_percent": 91.0, "memory_percent": 15.0}]},
                "skip_dedup": True,
            },
        ).json()["incident_code"]

        fb = api_client.post(
            f"/incidents/{c1}/feedback",
            json={
                "action": "resolved",
                "actual_root_cause": "Python batch_worker.py infinite loop",
                "resolution_steps": "Patched loop and restarted batch-processor-service",
                "retain_in_hindsight": True,
            },
        ).json()
        assert fb["hindsight_retain"]["sync_status"] == "Synced"

        # Session 2: New incident on Linux-01 recalls Session 1
        c2 = api_client.post(
            "/incidents",
            json={
                "server_name": "Linux-01",
                "title": "Session 2 High CPU",
                "incident_type": "High CPU Usage",
                "severity": "Critical",
                "raw_logs": "batch_worker active at 90%",
                "metrics": {"cpu_percent": 95.0, "top_processes": [{"name": "python3 batch_worker.py", "cpu_percent": 90.0, "memory_percent": 16.0}]},
                "skip_dedup": True,
            },
        ).json()["incident_code"]

        a2 = api_client.post(f"/incidents/{c2}/analyze", json={"use_memory": True, "llm_provider": "fallback"}).json()
        assert a2["memory_route"] == "similar_incident_found"
        assert c1 in a2["analysis"]["historical_incidents"]
