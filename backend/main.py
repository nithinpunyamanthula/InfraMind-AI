"""InfraMind AI FastAPI backend entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.config import get_settings
from backend.database import init_db
from backend.routes import analysis, feedback, incidents, memory, monitoring, reports
from memory.hindsight_client import HindsightClientWrapper
from services.llm_service import LLMService
from services.runbook_service import list_runbooks


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="InfraMind AI — Self-Learning Infrastructure Incident Response Agent",
    description=(
        "FastAPI backend integrating infrastructure monitoring, incident detection, "
        "LangGraph agentic reasoning, Groq LLM analysis, and Hindsight Cloud persistent memory."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(monitoring.router)
app.include_router(incidents.router)
app.include_router(analysis.router)
app.include_router(feedback.router)
app.include_router(memory.router)
app.include_router(reports.router)


class RuntimeModeUpdate(BaseModel):
    monitoring_mode: str | None = None
    llm_provider: str | None = None


@app.get("/health", tags=["System"])
def health() -> Dict[str, Any]:
    cfg = get_settings()
    return {
        "status": "ok",
        "app": cfg.app_name,
        "environment": cfg.environment,
        "monitoring_mode": cfg.monitoring_mode,
        "llm_provider": cfg.llm_provider,
        "groq_configured": cfg.groq_configured,
        "hindsight_configured": cfg.hindsight_configured,
        "hindsight_bank_id": cfg.hindsight_bank_id,
    }


@app.get("/runbooks", tags=["Runbooks"])
def get_runbooks() -> List[Dict[str, Any]]:
    return list_runbooks()


@app.get("/settings/status", tags=["System"])
def settings_status(check_external: bool = False) -> Dict[str, Any]:
    cfg = get_settings()
    result: Dict[str, Any] = {
        "monitoring_mode": cfg.monitoring_mode,
        "llm_provider": cfg.llm_provider,
        "groq_model": cfg.groq_model,
        "groq_configured": cfg.groq_configured,
        "hindsight_base_url": cfg.hindsight_base_url,
        "hindsight_bank_id": cfg.hindsight_bank_id,
        "hindsight_configured": cfg.hindsight_configured,
        "ollama_base_url": cfg.ollama_base_url,
        "ollama_model": cfg.ollama_model,
        "database_url": cfg.database_url.split("@")[-1] if "@" in cfg.database_url else cfg.database_url,
        "thresholds": {
            "cpu_warning": cfg.cpu_warning_threshold,
            "cpu_critical": cfg.cpu_critical_threshold,
            "ram_warning": cfg.ram_warning_threshold,
            "ram_critical": cfg.ram_critical_threshold,
            "disk_warning": cfg.disk_warning_threshold,
            "disk_critical": cfg.disk_critical_threshold,
        },
    }
    if check_external:
        result["groq_health"] = LLMService(cfg).check_groq_connectivity()
        result["hindsight_health"] = HindsightClientWrapper(cfg).health_check()
    return result


@app.post("/settings/mode", tags=["System"])
def update_runtime_mode(payload: RuntimeModeUpdate) -> Dict[str, Any]:
    cfg = get_settings()
    if payload.monitoring_mode in ("simulation", "live"):
        cfg.monitoring_mode = payload.monitoring_mode
    if payload.llm_provider in ("groq", "ollama", "fallback"):
        cfg.llm_provider = payload.llm_provider
    return {
        "monitoring_mode": cfg.monitoring_mode,
        "llm_provider": cfg.llm_provider,
    }
