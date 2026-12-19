"""Unit tests for Hindsight retain/recall/reflect (mocked), Groq structured output, and failure handling."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from backend.config import Settings
from memory.hindsight_client import HindsightClientWrapper
from memory.recall import recall_incident_memories
from memory.reflect import reflect_on_incidents
from memory.retain import retain_incident_experience
from services.llm_service import LLMService


def test_hindsight_missing_api_key_never_fakes_success():
    cfg = Settings(HINDSIGHT_API_KEY="", GROQ_API_KEY="")
    wrapper = HindsightClientWrapper(cfg)

    health = wrapper.health_check()
    assert health["configured"] is False
    assert health["connected"] is False

    ret = retain_incident_experience(
        incident_id="INC-001",
        server_name="Linux-01",
        incident_type="High CPU Usage",
        severity="Critical",
        error_logs="CPU 96%",
        metrics={"cpu_percent": 96},
        confirmed_root_cause="Python batch loop",
        successful_solutions=["Fixed loop"],
        client_wrapper=wrapper,
    )
    assert ret["ok"] is False
    assert ret["sync_status"] == "NotConfigured"

    rec = recall_incident_memories(query="High CPU", client_wrapper=wrapper)
    assert rec["ok"] is False
    assert rec["memories"] == []


def test_hindsight_retain_recall_reflect_with_mocked_sdk():
    cfg = Settings(HINDSIGHT_API_KEY="hsk_test_dummy_key", HINDSIGHT_BANK_ID="test-bank")
    wrapper = HindsightClientWrapper(cfg)

    mock_client = MagicMock()
    mock_client.create_bank.return_value = SimpleNamespace(bank_id="test-bank")
    mock_client.retain.return_value = SimpleNamespace(success=True, bank_id="test-bank", items_count=1, operation_id="op-123")
    mock_client.recall.return_value = SimpleNamespace(
        results=[
            SimpleNamespace(
                id="mem-1",
                text=(
                    "INCIDENT EXPERIENCE RECORD: INC-010\n"
                    "Server: Linux-01\n"
                    "Confirmed Root Cause: Python batch_worker.py infinite loop\n"
                    "Successful Solutions: Fixed termination condition and restarted service\n"
                    "Failed Solutions (DO NOT REPEAT WITHOUT NEW EVIDENCE): Increased thread pool size"
                ),
                type="experience",
                metadata={"incident_id": "INC-010", "server_name": "Linux-01"},
                document_id="INC-010",
                context="incident",
                tags=["linux-01"],
                scores={"relevance": 0.94},
                occurred_start="2026-12-17T00:00:00Z",
            )
        ]
    )
    mock_client.reflect.return_value = SimpleNamespace(
        text="Recurring pattern: Python batch worker loops on Linux-01. Avoid thread pool increases.",
        based_on=["INC-010"],
    )

    with patch.object(wrapper, "get_client", return_value=mock_client):
        ret = retain_incident_experience(
            incident_id="INC-010",
            server_name="Linux-01",
            incident_type="High CPU Usage",
            severity="Critical",
            error_logs="batch_worker spinning",
            metrics={"cpu_percent": 96.0},
            confirmed_root_cause="Python batch_worker.py infinite loop",
            attempted_solutions=["Increased thread pool size", "Fixed loop"],
            successful_solutions=["Fixed termination condition and restarted service"],
            failed_solutions=["Increased thread pool size"],
            engineer_feedback="Confirmed by SRE",
            resolution_time_seconds=240,
            runbook_reference="high_cpu_usage.md",
            client_wrapper=wrapper,
        )
        assert ret["ok"] is True
        assert ret["sync_status"] == "Synced"
        mock_client.retain.assert_called_once()

        rec = recall_incident_memories(query="High CPU on Linux-01", server_name="Linux-01", client_wrapper=wrapper)
        assert rec["ok"] is True
        assert "INC-010" in rec["supporting_incident_ids"]
        assert any("Fixed termination condition" in s for s in rec["successful_solutions"])
        assert any("Increased thread pool size" in f for f in rec["failed_solutions"])

        ref = reflect_on_incidents(client_wrapper=wrapper)
        assert ref["ok"] is True
        assert "Linux-01" in ref["reflection_text"]


def test_hindsight_external_failure_handled_gracefully():
    cfg = Settings(HINDSIGHT_API_KEY="hsk_test_dummy_key")
    wrapper = HindsightClientWrapper(cfg)
    mock_client = MagicMock()
    mock_client.recall.side_effect = RuntimeError("503 upstream timeout")
    with patch.object(wrapper, "get_client", return_value=mock_client):
        rec = recall_incident_memories(query="High CPU", client_wrapper=wrapper)
        assert rec["ok"] is False
        assert "503 upstream timeout" in rec["error"]


def test_llm_structured_output_and_missing_key_fallback():
    cfg = Settings(GROQ_API_KEY="", LLM_PROVIDER="groq")
    llm = LLMService(cfg)
    res = llm.analyze_incident(
        incident_id="INC-099",
        server_name="Linux-01",
        incident_type="High CPU Usage",
        severity="Critical",
        metrics={"cpu_percent": 96.0, "top_processes": [{"name": "python3 batch_worker.py", "cpu_percent": 91.0, "memory_percent": 15.0}]},
        raw_logs="ERROR batch_worker: retry loop stuck",
        memories=[{"incident_id": "INC-010", "root_cause": "Python batch loop", "successful_solution": "Fix loop"}],
        runbooks=[{"title": "High CPU Usage", "filename": "high_cpu_usage.md", "content": "Check top PIDs"}],
        failed_actions=["INC-010: Increased thread pool size"],
    )
    analysis = res["analysis"]
    assert res["provider_used"] == "deterministic-fallback"
    assert analysis["incident_id"] == "INC-099"
    assert analysis["requires_human_approval"] is True
    assert "INC-010" in analysis["historical_incidents"]
    assert "INC-010: Increased thread pool size" in analysis["previous_failed_actions"]


def test_llm_groq_mocked_structured_json_validation():
    cfg = Settings(GROQ_API_KEY="gsk_dummy_test", GROQ_MODEL="openai/gpt-oss-120b")
    llm = LLMService(cfg)
    fake_json = """
    {
      "incident_id": "INC-101",
      "incident_type": "High CPU Usage",
      "severity": "Critical",
      "probable_root_cause": "Python batch_worker loop matching INC-010",
      "supporting_evidence": ["CPU 96%", "batch_worker.py at 91%"],
      "historical_incidents": ["INC-010", "INC-999-FABRICATED"],
      "recommended_actions": ["Verify batch_worker.py retry loop"],
      "previous_failed_actions": [],
      "preventive_measures": ["Add max retry cap"],
      "uncertainties": [],
      "requires_human_approval": false
    }
    """
    with patch.object(llm, "_call_groq", return_value=fake_json):
        res = llm.analyze_incident(
            incident_id="INC-101",
            server_name="Linux-01",
            incident_type="High CPU Usage",
            severity="Critical",
            metrics={"cpu_percent": 96.0},
            raw_logs="batch_worker spinning",
            memories=[{"incident_id": "INC-010"}],
            runbooks=[],
            failed_actions=["INC-010: Increased thread pool"],
        )
    analysis = res["analysis"]
    # Fabricated historical ID stripped, human approval enforced, failed actions preserved
    assert analysis["historical_incidents"] == ["INC-010"]
    assert analysis["requires_human_approval"] is True
    assert "INC-010: Increased thread pool" in analysis["previous_failed_actions"]
