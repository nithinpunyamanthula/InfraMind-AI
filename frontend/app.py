"""InfraMind AI Streamlit Dashboard Entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend.components.api_client import api_get  # noqa: E402
from frontend.pages.dashboard_pages import (  # noqa: E402
    render_ai_analyzer_page,
    render_incident_management_page,
    render_learning_analytics_page,
    render_learning_demo_page,
    render_live_monitoring_page,
    render_memory_explorer_page,
    render_overview_page,
    render_reports_page,
    render_runbook_library_page,
    render_settings_page,
)

st.set_page_config(
    page_title="InfraMind AI — Self-Learning Incident Response Agent",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS_PATH = PROJECT_ROOT / "frontend" / "styles" / "theme.css"
if CSS_PATH.exists():
    st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="inframind-header">
        <div class="inframind-title">InfraMind AI — Self-Learning Infrastructure Incident Response Agent</div>
        <div class="inframind-subtitle">
            Persistent Incident Memory (Hindsight Cloud) · Stateful Agentic Reasoning (LangGraph) · Fast Inference (Groq)
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

PAGES = {
    "Overview": render_overview_page,
    "Live Monitoring": render_live_monitoring_page,
    "Incident Management": render_incident_management_page,
    "AI Incident Analyzer": render_ai_analyzer_page,
    "AI Learning Demonstration": render_learning_demo_page,
    "Hindsight Memory Explorer": render_memory_explorer_page,
    "Learning Analytics": render_learning_analytics_page,
    "Runbook Library": render_runbook_library_page,
    "Reports": render_reports_page,
    "Settings": render_settings_page,
}

with st.sidebar:
    st.markdown("## Navigation")
    selected_page = st.radio("Go to", list(PAGES.keys()), label_visibility="collapsed")
    st.markdown("---")
    try:
        health = api_get("/health", timeout=3.0)
        st.success(f"Backend: Online ({health.get('monitoring_mode', 'simulation')})")
        st.caption(
            f"Groq: {'Configured' if health.get('groq_configured') else 'Missing Key'} | "
            f"Hindsight: {'Configured' if health.get('hindsight_configured') else 'Missing Key'}"
        )
    except Exception:
        st.error("Backend: Offline (start uvicorn on 127.0.0.1:8000)")

PAGES[selected_page]()
