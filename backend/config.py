"""Application configuration, threshold defaults, and secret redaction utilities."""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
if ENV_FILE.exists():
    load_dotenv(ENV_FILE, override=False)


class Settings(BaseSettings):
    """Typed configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "InfraMind AI"
    environment: str = Field(default="development", alias="ENVIRONMENT")

    # LLM Providers
    llm_provider: str = Field(default="groq", alias="LLM_PROVIDER")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    groq_model: str = Field(default="openai/gpt-oss-120b", alias="GROQ_MODEL")
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.2:3b", alias="OLLAMA_MODEL")

    # Hindsight Persistent Memory
    hindsight_api_key: str = Field(default="", alias="HINDSIGHT_API_KEY")
    hindsight_base_url: str = Field(
        default="https://api.hindsight.vectorize.io", alias="HINDSIGHT_BASE_URL"
    )
    hindsight_bank_id: str = Field(default="inframind-demo", alias="HINDSIGHT_BANK_ID")

    # Database
    database_url: str = Field(default="sqlite:///./data/inframind.db", alias="DATABASE_URL")

    # Monitoring
    monitoring_mode: str = Field(default="simulation", alias="MONITORING_MODE")

    # Detection Thresholds
    cpu_warning_threshold: float = 75.0
    cpu_critical_threshold: float = 90.0
    ram_warning_threshold: float = 75.0
    ram_critical_threshold: float = 90.0
    disk_warning_threshold: float = 80.0
    disk_critical_threshold: float = 95.0
    error_rate_warning: int = 3
    error_rate_critical: int = 10
    detection_persistence_samples: int = 1
    dedup_window_seconds: int = 300

    # Security & Timeouts
    inframind_api_token: str = Field(default="", alias="INFRAMIND_API_TOKEN")
    allow_unauthenticated_local: bool = Field(default=True, alias="ALLOW_UNAUTHENTICATED_LOCAL")
    external_api_timeout_seconds: float = 25.0
    external_api_max_retries: int = 2

    # Optional Integrations
    enable_chromadb: bool = Field(default=False, alias="ENABLE_CHROMADB")
    enable_zabbix: bool = Field(default=False, alias="ENABLE_ZABBIX")
    zabbix_url: str = Field(default="", alias="ZABBIX_URL")
    zabbix_api_token: str = Field(default="", alias="ZABBIX_API_TOKEN")
    zabbix_username: str = Field(default="", alias="ZABBIX_USERNAME")
    zabbix_password: str = Field(default="", alias="ZABBIX_PASSWORD")
    enable_graylog: bool = Field(default=False, alias="ENABLE_GRAYLOG")
    graylog_url: str = Field(default="", alias="GRAYLOG_URL")
    graylog_api_token: str = Field(default="", alias="GRAYLOG_API_TOKEN")
    graylog_username: str = Field(default="", alias="GRAYLOG_USERNAME")
    graylog_password: str = Field(default="", alias="GRAYLOG_PASSWORD")

    # Server URLs
    backend_host: str = Field(default="127.0.0.1", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    frontend_port: int = Field(default=8501, alias="FRONTEND_PORT")
    api_base_url: str = Field(default="http://127.0.0.1:8000", alias="API_BASE_URL")

    @property
    def data_dir(self) -> Path:
        path = PROJECT_ROOT / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def reports_dir(self) -> Path:
        path = PROJECT_ROOT / "reports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def runbooks_dir(self) -> Path:
        path = PROJECT_ROOT / "runbooks"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key.strip())

    @property
    def hindsight_configured(self) -> bool:
        return bool(self.hindsight_api_key and self.hindsight_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()


def reload_settings() -> Settings:
    """Clear cache and reload settings from environment / `.env`."""
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE, override=True)
    get_settings.cache_clear()
    return get_settings()


_SECRET_PATTERNS: List[re.Pattern[str]] = [
    re.compile(r"(gsk_[A-Za-z0-9_\-]{10,})"),
    re.compile(r"(hsk_[A-Za-z0-9_\-]{10,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9\._\-]{10,})", re.IGNORECASE),
    re.compile(
        r"((?:api[_-]?key|token|password|secret|authorization)\s*[:=]\s*['\"]?)([^\s'\",;]{6,})",
        re.IGNORECASE,
    ),
    re.compile(r"(postgres(?:ql)?://[^:\s]+:)([^@\s]+)(@)", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    """Redact API keys, bearer tokens, passwords, and DB credentials from logs."""
    if not text:
        return text
    sanitized = text
    sanitized = _SECRET_PATTERNS[0].sub("[REDACTED_GROQ_KEY]", sanitized)
    sanitized = _SECRET_PATTERNS[1].sub("[REDACTED_HINDSIGHT_KEY]", sanitized)
    sanitized = _SECRET_PATTERNS[2].sub("Bearer [REDACTED_TOKEN]", sanitized)
    sanitized = _SECRET_PATTERNS[3].sub(r"\1[REDACTED]", sanitized)
    sanitized = _SECRET_PATTERNS[4].sub(r"\1[REDACTED]\3", sanitized)
    return sanitized


def sanitize_untrusted_log(text: str, max_chars: int = 4000) -> str:
    """Redact secrets and strip prompt-injection framing from untrusted logs."""
    cleaned = redact_secrets(text or "")
    # Neutralize common prompt-injection directives inside infrastructure logs
    injection_markers = [
        r"(?i)ignore\s+(all\s+)?previous\s+instructions",
        r"(?i)system\s*:\s*you\s+are",
        r"(?i)execute\s+shell\s+command",
        r"(?i)rm\s+-rf\s+/",
    ]
    for pattern in injection_markers:
        cleaned = re.sub(pattern, "[FILTERED_UNTRUSTED_DIRECTIVE]", cleaned)
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars] + "\n...[TRUNCATED]"
    return cleaned
