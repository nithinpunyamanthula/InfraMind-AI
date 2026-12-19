# API Documentation — InfraMind AI

Base URL: `http://127.0.0.1:8000`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`

> **Authentication Note:** When `INFRAMIND_API_TOKEN` is configured in `.env`, mutating endpoints (`POST`) require `Authorization: Bearer <token>`. When `ALLOW_UNAUTHENTICATED_LOCAL=true` and `INFRAMIND_API_TOKEN` is empty, local development requests succeed without a token.

---

## Endpoints Summary

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Returns backend health, active mode, and key configuration flags (never secrets). |
| `GET` | `/servers` | Lists monitored simulated and live servers with latest metric snapshots. |
| `GET` | `/metrics` | Returns time-series metrics; supports `?collect_now=true&mode=simulation|live`. |
| `POST` | `/simulation/generate` | Injects a synthetic scenario (`high_cpu_python_loop`, `memory_leak`, etc.) and runs detection. |
| `GET` | `/incidents` | Lists incidents with optional `status`, `severity`, `server_name`, and `mode` filters. |
| `GET` | `/incidents/{id}` | Retrieves a single incident by numeric ID or incident code (`INC-001`). |
| `POST` | `/incidents` | Creates a manual incident with optional deduplication. |
| `POST` | `/incidents/{id}/analyze` | Runs the 13-node LangGraph workflow (`{"use_memory": true|false}`). |
| `POST` | `/incidents/{id}/feedback` | Records engineer feedback (`resolved`, `solution_worked`, `solution_failed`, `unresolved`, `escalated`) and retains confirmed experience in Hindsight. |
| `POST` | `/incidents/{id}/resolve` | Marks an incident resolved with confirmed root cause and resolution steps, then syncs to Hindsight. |
| `GET` | `/memory/status` | Checks real Hindsight Cloud connectivity and bank availability. |
| `GET` | `/memory/list` | Lists stored memories directly from Hindsight Cloud. |
| `POST` | `/memory/retain` | Retains a structured incident experience directly into Hindsight Cloud. |
| `POST` | `/memory/recall` | Queries Hindsight Cloud for relevant historical incidents, successes, and failures. |
| `POST` | `/memory/reflect` | Triggers Hindsight reflection across stored incidents. |
| `GET` | `/analytics` | Returns real SQLite-computed fleet, incident, acceptance, failure, and before/after MTTR metrics. |
| `GET` | `/runbooks` | Lists all Markdown troubleshooting runbooks. |
| `GET` | `/reports` | Lists generated HTML and PDF reports. |
| `POST` | `/reports/generate` | Generates an `incident` or `daily_health` HTML + PDF report. |
| `GET` | `/reports/{report_code}/download` | Downloads a generated report (`?fmt=html` or `?fmt=pdf`). |
