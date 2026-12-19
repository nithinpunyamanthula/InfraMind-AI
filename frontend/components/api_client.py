"""HTTP client helper connecting Streamlit frontend to FastAPI backend."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
from dotenv import load_dotenv

_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
if _ENV_PATH.exists():
    load_dotenv(_ENV_PATH, override=False)

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
API_TOKEN = os.getenv("INFRAMIND_API_TOKEN", "").strip()


def _headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if API_TOKEN:
        headers["Authorization"] = f"Bearer {API_TOKEN}"
    return headers


def api_get(path: str, params: Optional[Dict[str, Any]] = None, timeout: float = 20.0) -> Any:
    url = f"{API_BASE_URL}{path}"
    with httpx.Client(timeout=timeout) as client:
        resp = client.get(url, params=params, headers=_headers())
        resp.raise_for_status()
        return resp.json()


def api_post(path: str, json_body: Optional[Dict[str, Any]] = None, timeout: float = 45.0) -> Any:
    url = f"{API_BASE_URL}{path}"
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, json=json_body or {}, headers=_headers())
        resp.raise_for_status()
        return resp.json()


def api_download_bytes(path: str, params: Optional[Dict[str, Any]] = None) -> bytes:
    url = f"{API_BASE_URL}{path}"
    with httpx.Client(timeout=30.0) as client:
        resp = client.get(url, params=params, headers=_headers())
        resp.raise_for_status()
        return resp.content
