"""Lightweight event & alert notification logger (read-only safe)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

logger = logging.getLogger("inframind.notifications")

_RECENT_NOTIFICATIONS: List[Dict[str, Any]] = []


def emit_notification(
    level: str,
    title: str,
    message: str,
    incident_code: str = "",
) -> Dict[str, Any]:
    """Record an in-app notification without side effects on infrastructure."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "title": title,
        "message": message,
        "incident_code": incident_code,
    }
    _RECENT_NOTIFICATIONS.insert(0, entry)
    del _RECENT_NOTIFICATIONS[100:]
    logger.info("[%s] %s (%s): %s", level, title, incident_code, message)
    return entry


def get_recent_notifications(limit: int = 20) -> List[Dict[str, Any]]:
    return _RECENT_NOTIFICATIONS[:limit]
