"""Synthetic server fleet simulator for Simulation Mode and Hackathon Demos."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any, Dict, List

SIMULATED_FLEET: List[Dict[str, str]] = [
    {
        "name": "Linux-01",
        "hostname": "linux-01.internal.sim",
        "os_type": "Linux",
        "environment": "production",
        "ip_address": "10.20.1.11",
    },
    {
        "name": "Linux-02",
        "hostname": "linux-02.internal.sim",
        "os_type": "Linux",
        "environment": "production",
        "ip_address": "10.20.1.12",
    },
    {
        "name": "Windows-01",
        "hostname": "win-01.internal.sim",
        "os_type": "Windows",
        "environment": "production",
        "ip_address": "10.20.1.21",
    },
    {
        "name": "Database-01",
        "hostname": "db-01.internal.sim",
        "os_type": "Linux",
        "environment": "production",
        "ip_address": "10.20.2.10",
    },
    {
        "name": "API-Server-01",
        "hostname": "api-01.internal.sim",
        "os_type": "Linux",
        "environment": "production",
        "ip_address": "10.20.3.15",
    },
    {
        "name": "Web-Server-01",
        "hostname": "web-01.internal.sim",
        "os_type": "Linux",
        "environment": "production",
        "ip_address": "10.20.4.20",
    },
]


def _base_healthy_metric(server: Dict[str, str]) -> Dict[str, Any]:
    return {
        "server_name": server["name"],
        "hostname": server["hostname"],
        "os_type": server["os_type"],
        "environment": server["environment"],
        "ip_address": server["ip_address"],
        "timestamp": datetime.now(timezone.utc),
        "cpu_percent": round(random.uniform(18.0, 48.0), 1),
        "ram_percent": round(random.uniform(32.0, 62.0), 1),
        "disk_percent": round(random.uniform(35.0, 68.0), 1),
        "network_in_kbps": round(random.uniform(250.0, 1400.0), 1),
        "network_out_kbps": round(random.uniform(180.0, 1100.0), 1),
        "uptime_seconds": random.randint(86400, 2592000),
        "active_processes": random.randint(85, 195),
        "service_available": True,
        "error_count": 0,
        "mode": "simulation",
        "is_synthetic": True,
        "top_processes": [
            {"pid": 1104, "name": "systemd" if server["os_type"] == "Linux" else "System", "cpu_percent": 2.4, "memory_percent": 3.1},
            {"pid": 2241, "name": "uvicorn", "cpu_percent": 8.5, "memory_percent": 11.2},
        ],
        "raw_logs": f"[SIMULATED] {server['name']} health check OK. All core services responding normally.",
    }


def simulate_fleet_snapshot() -> List[Dict[str, Any]]:
    """Generate one baseline simulated metric snapshot for every server in the fleet."""
    return [_base_healthy_metric(srv) for srv in SIMULATED_FLEET]


def simulate_scenario(
    scenario: str = "random_spike", server_name: str | None = None
) -> Dict[str, Any]:
    """Generate a targeted synthetic incident metric & log payload for demos/testing."""
    if scenario == "random_spike":
        scenario = random.choice(
            [
                "high_cpu_python_loop",
                "high_cpu_backup_compression",
                "memory_leak",
                "disk_full",
                "db_connection_error",
                "api_timeout",
                "http_500_spike",
                "service_unavailable",
            ]
        )

    default_server_map = {
        "high_cpu_python_loop": "Linux-01",
        "high_cpu_backup_compression": "Linux-01",
        "memory_leak": "API-Server-01",
        "disk_full": "Linux-02",
        "db_connection_error": "Database-01",
        "api_timeout": "API-Server-01",
        "http_500_spike": "Web-Server-01",
        "service_unavailable": "Windows-01",
        "healthy": "Linux-01",
    }
    target_name = server_name or default_server_map.get(scenario, "Linux-01")
    server = next((s for s in SIMULATED_FLEET if s["name"] == target_name), SIMULATED_FLEET[0])
    payload = _base_healthy_metric(server)

    if scenario == "healthy":
        return payload

    if scenario == "high_cpu_python_loop":
        payload["cpu_percent"] = 96.0
        payload["ram_percent"] = 72.0
        payload["disk_percent"] = 55.0
        payload["error_count"] = 2
        payload["top_processes"] = [
            {"pid": 4821, "name": "python3 batch_worker.py", "cpu_percent": 91.4, "memory_percent": 18.2},
            {"pid": 1201, "name": "systemd-journald", "cpu_percent": 2.1, "memory_percent": 1.4},
        ]
        payload["raw_logs"] = (
            "[SIMULATED] INFO cpu_monitor: CPU utilization sustained at 96.0% on Linux-01.\n"
            "[SIMULATED] ERROR batch_worker[4821]: Iteration cycle stuck on retry loop for job_id=88412; thread spinning at 91.4% CPU.\n"
            "[SIMULATED] INFO supervisor: batch-processor-service health check latency 4500ms."
        )
    elif scenario == "high_cpu_backup_compression":
        payload["cpu_percent"] = 94.5
        payload["ram_percent"] = 68.0
        payload["disk_percent"] = 61.0
        payload["error_count"] = 2
        payload["top_processes"] = [
            {"pid": 7710, "name": "pigz -9 /var/backups/nightly.tar", "cpu_percent": 88.6, "memory_percent": 9.4},
            {"pid": 7708, "name": "tar -cf - /var/lib/app", "cpu_percent": 4.2, "memory_percent": 2.1},
        ]
        payload["raw_logs"] = (
            "[SIMULATED] WARN cpu_monitor: CPU utilization at 94.5% on Linux-01.\n"
            "[SIMULATED] INFO cron[7705]: Started unscheduled manual backup job via pigz compression across all 12 cores.\n"
            "[SIMULATED] INFO batch-processor-service: Normal idle state (0.2% CPU)."
        )
    elif scenario == "memory_leak":
        payload["cpu_percent"] = 64.0
        payload["ram_percent"] = 93.8
        payload["disk_percent"] = 58.0
        payload["error_count"] = 7
        payload["top_processes"] = [
            {"pid": 3319, "name": "node api-gateway.js", "cpu_percent": 24.5, "memory_percent": 79.4},
            {"pid": 1440, "name": "redis-server", "cpu_percent": 3.2, "memory_percent": 8.1},
        ]
        payload["raw_logs"] = (
            "[SIMULATED] WARN mem_monitor: RAM usage climbed steadily 76% -> 84% -> 93.8% over 25 minutes.\n"
            "[SIMULATED] ERROR api-gateway[3319]: JavaScript heap out of memory warning; GC pause 2100ms.\n"
            "[SIMULATED] ERROR kernel: Out of memory risk on node process pid=3319."
        )
    elif scenario == "disk_full":
        payload["cpu_percent"] = 41.0
        payload["ram_percent"] = 59.0
        payload["disk_percent"] = 96.4
        payload["error_count"] = 9
        payload["top_processes"] = [
            {"pid": 2090, "name": "rsyslogd", "cpu_percent": 11.2, "memory_percent": 4.0},
        ]
        payload["raw_logs"] = (
            "[SIMULATED] CRITICAL disk_monitor: /var partition at 96.4% capacity (only 1.4 GB free).\n"
            "[SIMULATED] ERROR app_writer: IOError: [Errno 28] No space left on device writing /var/log/app/events.log.\n"
            "[SIMULATED] WARN logrotate: Rotation skipped due to stale lockfile."
        )
    elif scenario == "db_connection_error":
        payload["cpu_percent"] = 78.5
        payload["ram_percent"] = 81.2
        payload["disk_percent"] = 70.0
        payload["error_count"] = 14
        payload["top_processes"] = [
            {"pid": 1822, "name": "postgres: writer", "cpu_percent": 48.0, "memory_percent": 52.0},
        ]
        payload["raw_logs"] = (
            "[SIMULATED] ERROR db_pool: FATAL: remaining connection slots are reserved for non-replication superuser connections.\n"
            "[SIMULATED] ERROR api_service: sqlalchemy.exc.OperationalError: connection to server at 10.20.2.10 port 5432 failed: timeout expired.\n"
            "[SIMULATED] WARN pgbouncer: Active client connections reached max_client_conn=200."
        )
    elif scenario == "api_timeout":
        payload["cpu_percent"] = 68.0
        payload["ram_percent"] = 73.0
        payload["disk_percent"] = 50.0
        payload["error_count"] = 11
        payload["raw_logs"] = (
            "[SIMULATED] ERROR gateway: Upstream API timeout after 30000ms calling payment-auth-upstream:8443.\n"
            "[SIMULATED] ERROR httpx: ReadTimeoutError on POST /v2/checkout/authorize (retry 3/3 failed).\n"
            "[SIMULATED] WARN circuit_breaker: Opening circuit for upstream auth-service due to consecutive timeouts."
        )
    elif scenario == "http_500_spike":
        payload["cpu_percent"] = 71.0
        payload["ram_percent"] = 76.5
        payload["disk_percent"] = 54.0
        payload["error_count"] = 18
        payload["raw_logs"] = (
            "[SIMULATED] ERROR nginx: 18 responses returned HTTP 500 Internal Server Error in last 60s on /api/v1/orders.\n"
            "[SIMULATED] ERROR web_worker: Unhandled KeyError 'tenant_config' in order_serializer.py line 142.\n"
            "[SIMULATED] ERROR healthcheck: /api/v1/orders returned status=500."
        )
    elif scenario == "service_unavailable":
        payload["cpu_percent"] = 22.0
        payload["ram_percent"] = 48.0
        payload["disk_percent"] = 52.0
        payload["service_available"] = False
        payload["error_count"] = 12
        payload["raw_logs"] = (
            "[SIMULATED] CRITICAL service_monitor: Service 'InfraWorkerService' on Windows-01 stopped unexpectedly (ExitCode=1067).\n"
            "[SIMULATED] ERROR health_probe: HTTP 503 Service Unavailable on http://10.20.1.21:9000/health.\n"
            "[SIMULATED] ERROR application: Application crash detected in worker runtime; unhandled AccessViolation."
        )

    return payload
