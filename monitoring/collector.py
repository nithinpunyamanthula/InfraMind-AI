"""Live local system metric collector using psutil (read-only)."""

from __future__ import annotations

import platform
import socket
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

import psutil

from backend.config import sanitize_untrusted_log

_PREV_NET: Dict[str, Any] = {"bytes_recv": None, "bytes_sent": None, "ts": None}


def collect_live_metrics(server_name: str | None = None) -> Dict[str, Any]:
    """Collect real local laptop metrics via psutil without modifying system state."""
    global _PREV_NET

    hostname = socket.gethostname()
    resolved_name = server_name or f"Local-{hostname}"

    # Short interval keeps UI responsive while reading accurate CPU %
    cpu_percent = round(float(psutil.cpu_percent(interval=0.2)), 2)
    vm = psutil.virtual_memory()
    ram_percent = round(float(vm.percent), 2)

    disk_path = "C:\\" if platform.system().lower() == "windows" else "/"
    try:
        disk = psutil.disk_usage(disk_path)
        disk_percent = round(float(disk.percent), 2)
    except OSError:
        disk_percent = 0.0

    net = psutil.net_io_counters()
    now_ts = time.time()
    net_in_kbps = 0.0
    net_out_kbps = 0.0
    if _PREV_NET["ts"] is not None and now_ts > _PREV_NET["ts"]:
        elapsed = now_ts - _PREV_NET["ts"]
        net_in_kbps = round(max(0.0, (net.bytes_recv - _PREV_NET["bytes_recv"]) * 8 / 1000 / elapsed), 2)
        net_out_kbps = round(max(0.0, (net.bytes_sent - _PREV_NET["bytes_sent"]) * 8 / 1000 / elapsed), 2)
    _PREV_NET = {"bytes_recv": net.bytes_recv, "bytes_sent": net.bytes_sent, "ts": now_ts}

    uptime_seconds = max(0, int(now_ts - psutil.boot_time()))

    processes: List[Dict[str, Any]] = []
    active_count = 0
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        active_count += 1
        try:
            info = proc.info
            processes.append(
                {
                    "pid": int(info.get("pid") or 0),
                    "name": str(info.get("name") or "unknown"),
                    "cpu_percent": round(float(info.get("cpu_percent") or 0.0), 2),
                    "memory_percent": round(float(info.get("memory_percent") or 0.0), 2),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    top_processes = sorted(
        processes,
        key=lambda p: (p["cpu_percent"], p["memory_percent"]),
        reverse=True,
    )[:5]

    raw_logs = sanitize_untrusted_log(
        f"[LIVE PSUTIL] Host={hostname} OS={platform.system()} {platform.release()} "
        f"CPU={cpu_percent}% RAM={ram_percent}% Disk={disk_percent}% Processes={active_count}"
    )

    return {
        "server_name": resolved_name,
        "hostname": hostname,
        "os_type": platform.system(),
        "environment": "local-live",
        "ip_address": "127.0.0.1",
        "timestamp": datetime.now(timezone.utc),
        "cpu_percent": cpu_percent,
        "ram_percent": ram_percent,
        "disk_percent": disk_percent,
        "network_in_kbps": net_in_kbps,
        "network_out_kbps": net_out_kbps,
        "uptime_seconds": uptime_seconds,
        "active_processes": active_count,
        "service_available": True,
        "error_count": 0,
        "mode": "live",
        "is_synthetic": False,
        "top_processes": top_processes,
        "raw_logs": raw_logs,
    }
