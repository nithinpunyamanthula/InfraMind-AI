"""Log pattern analyzer with secret redaction and prompt-injection defense."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from backend.config import sanitize_untrusted_log

_LOG_SIGNATURES: List[Dict[str, Any]] = [
    {
        "incident_type": "Database Connection Failure",
        "severity": "Critical",
        "pattern": re.compile(
            r"(remaining connection slots|OperationalError|connection to server.*failed|ECONNREFUSED.*5432|could not connect to database|pgbouncer.*max_client_conn)",
            re.IGNORECASE,
        ),
        "signal": "Database connection pool exhaustion or unreachable DB endpoint",
    },
    {
        "incident_type": "Application Crash",
        "severity": "Critical",
        "pattern": re.compile(
            r"(Application crash|Segmentation fault|AccessViolation|ExitCode=\d+|FATAL ERROR|unhandled panic|core dumped)",
            re.IGNORECASE,
        ),
        "signal": "Process crash or fatal runtime termination observed in logs",
    },
    {
        "incident_type": "Service Unavailable",
        "severity": "Critical",
        "pattern": re.compile(
            r"(503 Service Unavailable|stopped unexpectedly|service.*unavailable|unit .* failed|ConnectionRefusedError)",
            re.IGNORECASE,
        ),
        "signal": "Service endpoint unavailable or daemon stopped",
    },
    {
        "incident_type": "HTTP 500 Errors",
        "severity": "Warning",
        "pattern": re.compile(
            r"(HTTP 500|status=500|Internal Server Error)",
            re.IGNORECASE,
        ),
        "signal": "Repeated HTTP 500 responses detected",
    },
    {
        "incident_type": "API Timeout",
        "severity": "Warning",
        "pattern": re.compile(
            r"(ReadTimeout|Gateway Timeout|504|API timeout|timeout after \d+ms|timed out calling)",
            re.IGNORECASE,
        ),
        "signal": "Upstream or downstream API request timeout",
    },
    {
        "incident_type": "Memory Leak",
        "severity": "Critical",
        "pattern": re.compile(
            r"(heap out of memory|Out of memory|OOM|Killed process .* anon-rss|memory climbed steadily)",
            re.IGNORECASE,
        ),
        "signal": "Sustained memory growth / OOM risk in logs",
    },
    {
        "incident_type": "Disk Space Shortage",
        "severity": "Critical",
        "pattern": re.compile(
            r"(No space left on device|Errno 28|disk.*full|capacity.*9[5-9]%)",
            re.IGNORECASE,
        ),
        "signal": "Filesystem write failure due to disk exhaustion",
    },
]


def analyze_logs(raw_logs: str) -> Dict[str, Any]:
    """Sanitize untrusted logs and extract deterministic error signals."""
    sanitized = sanitize_untrusted_log(raw_logs or "")
    lines = [ln.strip() for ln in sanitized.splitlines() if ln.strip()]
    error_lines = [
        ln for ln in lines if re.search(r"\b(ERROR|CRITICAL|FATAL|EXCEPTION|WARN)\b", ln, re.I)
    ]

    matches: List[Dict[str, str]] = []
    for sig in _LOG_SIGNATURES:
        if sig["pattern"].search(sanitized):
            matches.append(
                {
                    "incident_type": sig["incident_type"],
                    "severity": sig["severity"],
                    "signal": sig["signal"],
                }
            )

    return {
        "sanitized_logs": sanitized,
        "total_lines": len(lines),
        "error_line_count": len(error_lines),
        "error_lines": error_lines[:10],
        "detected_signatures": matches,
        "repeated_errors": len(error_lines) >= 3,
    }
