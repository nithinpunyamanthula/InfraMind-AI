"""Optional read-only Zabbix & Graylog integrations (supports API token or username/password)."""

from __future__ import annotations

from typing import Any, Dict

import httpx

from backend.config import Settings, get_settings, redact_secrets, sanitize_untrusted_log


def fetch_zabbix_problems(settings: Settings | None = None) -> Dict[str, Any]:
    """Read-only fetch of active Zabbix problems via API token or user.login."""
    cfg = settings or get_settings()
    if not cfg.enable_zabbix:
        return {"enabled": False, "ok": False, "problems": [], "error": "Zabbix disabled"}
    if not cfg.zabbix_url:
        return {"enabled": True, "ok": False, "problems": [], "error": "ZABBIX_URL missing"}

    headers = {"Content-Type": "application/json-rpc"}
    auth_token = cfg.zabbix_api_token.strip()

    try:
        with httpx.Client(timeout=10.0) as client:
            if not auth_token:
                if not (cfg.zabbix_username and cfg.zabbix_password):
                    return {
                        "enabled": True,
                        "ok": False,
                        "problems": [],
                        "error": "Provide ZABBIX_API_TOKEN or ZABBIX_USERNAME + ZABBIX_PASSWORD",
                    }
                login_resp = client.post(
                    cfg.zabbix_url,
                    headers=headers,
                    json={
                        "jsonrpc": "2.0",
                        "method": "user.login",
                        "params": {"username": cfg.zabbix_username, "password": cfg.zabbix_password},
                        "id": 1,
                    },
                )
                login_resp.raise_for_status()
                login_data = login_resp.json()
                if login_data.get("error"):
                    return {"enabled": True, "ok": False, "problems": [], "error": redact_secrets(str(login_data["error"]))}
                auth_token = str(login_data.get("result") or "")

            prob_headers = {**headers, "Authorization": f"Bearer {auth_token}"}
            resp = client.post(
                cfg.zabbix_url,
                headers=prob_headers,
                json={
                    "jsonrpc": "2.0",
                    "method": "problem.get",
                    "params": {"output": ["eventid", "name", "severity", "clock"], "recent": True, "limit": 20},
                    "id": 2,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("error"):
                return {"enabled": True, "ok": False, "problems": [], "error": redact_secrets(str(data["error"]))}
            return {"enabled": True, "ok": True, "problems": data.get("result", []), "error": None}
    except Exception as exc:
        return {"enabled": True, "ok": False, "problems": [], "error": redact_secrets(str(exc))}


def fetch_graylog_errors(settings: Settings | None = None, query: str = "level:ERROR OR level:CRITICAL") -> Dict[str, Any]:
    """Read-only fetch of recent Graylog messages via API token or username/password BasicAuth."""
    cfg = settings or get_settings()
    if not cfg.enable_graylog:
        return {"enabled": False, "ok": False, "messages": [], "error": "Graylog disabled"}
    if not cfg.graylog_url:
        return {"enabled": True, "ok": False, "messages": [], "error": "GRAYLOG_URL missing"}

    base = cfg.graylog_url.rstrip("/")
    endpoint = f"{base}/search/universal/relative"
    auth = None
    if cfg.graylog_api_token.strip():
        auth = (cfg.graylog_api_token.strip(), "token")
    elif cfg.graylog_username and cfg.graylog_password:
        auth = (cfg.graylog_username, cfg.graylog_password)
    else:
        return {
            "enabled": True,
            "ok": False,
            "messages": [],
            "error": "Provide GRAYLOG_API_TOKEN or GRAYLOG_USERNAME + GRAYLOG_PASSWORD",
        }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                endpoint,
                params={"query": query, "range": 900, "limit": 20},
                auth=auth,
                headers={"Accept": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
            messages = [
                sanitize_untrusted_log(str(m.get("message", {}).get("message", "")))
                for m in data.get("messages", [])
            ]
            return {"enabled": True, "ok": True, "messages": messages, "error": None}
    except Exception as exc:
        return {"enabled": True, "ok": False, "messages": [], "error": redact_secrets(str(exc))}
