"""Bearer token guard for sensitive write/remediation endpoints."""

from __future__ import annotations

import secrets
from typing import Optional

from fastapi import Header, HTTPException, status

from backend.config import get_settings


def verify_api_token(authorization: Optional[str] = Header(default=None)) -> None:
    """Enforce Bearer token if INFRAMIND_API_TOKEN is configured or local bypass is disabled."""
    settings = get_settings()
    configured_token = (settings.inframind_api_token or "").strip()

    if not configured_token:
        if settings.allow_unauthenticated_local:
            return
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API authentication required (INFRAMIND_API_TOKEN not set).",
        )

    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token in Authorization header.",
        )

    provided = authorization[7:].strip()
    if not secrets.compare_digest(provided, configured_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API token.",
        )
