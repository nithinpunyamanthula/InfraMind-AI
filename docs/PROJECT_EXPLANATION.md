# Project Explanation — Plain-English Codebase Guide

## File-by-File Overview

### Backend (`backend/`)
- **`backend/config.py`**: Loads `.env` settings, defines CPU/RAM/Disk thresholds, and provides `redact_secrets()` and `sanitize_untrusted_log()` so API keys and prompt injections never leak to logs or LLMs.
- **`backend/database.py`**: Configures SQLAlchemy with SQLite (WAL mode) and provides safe transaction sessions.
- **`backend/models.py`**: Defines database tables: `Server`, `MetricSnapshot`, `Incident`, `FeedbackRecord`, and `ReportRecord`.
- **`backend/schemas.py`**: Defines Pydantic data contracts, including `RootCauseAnalysisOutput` (the strict JSON structure returned by the AI agent).
- **`backend/main.py`**: Starts the FastAPI app, registers all routers, initializes SQLite on startup, and exposes `/health`, `/runbooks`, and `/settings/*`.
- **`backend/routes/monitoring.py`**: Endpoints for `/servers`, `/metrics`, and `/simulation/generate`.
- **`backend/routes/incidents.py`**: Endpoints for `/incidents` CRUD and deduplicated manual incident creation.
- **`backend/routes/analysis.py`**: Triggers the LangGraph workflow via `/incidents/{id}/analyze`.
- **`backend/routes/feedback.py`**: Handles `/incidents/{id}/feedback` and `/incidents/{id}/resolve`, updating SQLite and syncing confirmed experiences to Hindsight.
- **`backend/routes/memory.py`**: Direct `/memory/retain`, `/memory/recall`, `/memory/reflect`, `/memory/status`, and `/memory/list` endpoints.
- **`backend/routes/reports.py`**: Computes real `/analytics` from SQLite and generates/downloads HTML & PDF reports.

### LangGraph Agent (`agents/`)
- **`agents/state.py`**: Shared typed state passed between all 13 workflow nodes.
- **`agents/incident_agent.py`**: Intake, validation, classification, severity determination, and log parsing nodes.
- **`agents/root_cause_agent.py`**: Recalls historical memories from Hindsight, fetches Markdown runbooks, and calls the LLM service.
- **`agents/recommendation_agent.py`**: Ranks recommendations (promoting verified fixes, demoting failed ones), blocks unsafe shell commands, pauses for engineer feedback, retains confirmed outcomes in Hindsight, and prepares the report summary.
- **`agents/graph.py`**: Compiles the stateful LangGraph workflow with conditional routing and feedback resumption.

### Hindsight Memory (`memory/`)
- **`memory/hindsight_client.py`**: Real `hindsight_client.Hindsight` wrapper with explicit status reporting (never simulates cloud responses).
- **`memory/retain.py`**: Formats 14-field incident experience records and stores them via `client.retain()`.
- **`memory/recall.py`**: Searches Hindsight via `client.recall()` and extracts past incident IDs, successes, and failures.
- **`memory/reflect.py`**: Synthesizes cross-incident patterns and preventive opportunities via `client.reflect()`.

### Monitoring & Services (`monitoring/`, `services/`)
- **`monitoring/collector.py`**: Reads real local laptop telemetry using `psutil` (read-only).
- **`monitoring/simulator.py`**: Generates synthetic baseline and failure scenarios across 6 servers.
- **`monitoring/detector.py`**: Evaluates thresholds, persistence windows, deduplication, and auto-recovery.
- **`monitoring/log_analyzer.py`**: Extracts crash/timeout/DB/500/OOM signatures from sanitized logs.
- **`services/llm_service.py`**: Calls Groq Cloud (primary), Ollama (local fallback), or deterministic grounded fallback, validating output against Pydantic.
- **`services/runbook_service.py`**: Indexes and retrieves the 10 Markdown runbooks in `runbooks/`.
- **`services/report_service.py`**: Builds styled HTML and ReportLab PDF reports in `reports/`.
