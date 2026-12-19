"""Optional live external integration tests (skipped unless real API keys exist)."""

from __future__ import annotations

import pytest

from backend.config import get_settings
from memory.hindsight_client import HindsightClientWrapper
from services.llm_service import LLMService


@pytest.mark.skipif(not get_settings().hindsight_configured, reason="HINDSIGHT_API_KEY not configured")
def test_real_hindsight_cloud_connectivity():
    wrapper = HindsightClientWrapper()
    health = wrapper.health_check()
    assert health["connected"] is True


@pytest.mark.skipif(not get_settings().groq_configured, reason="GROQ_API_KEY not configured")
def test_real_groq_connectivity():
    llm = LLMService()
    health = llm.check_groq_connectivity()
    assert health["connected"] is True
