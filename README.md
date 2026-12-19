# InfraMind AI — Self-Learning Infrastructure Incident Response Agent

> **Persistent Incident Memory (Hindsight Cloud) · Stateful Agentic Reasoning (LangGraph) · Fast Inference (Groq) · Enterprise Observability (Streamlit + FastAPI)**

InfraMind AI is a self-learning infrastructure incident response agent built for production-style SRE workflows and hackathon demonstration. Unlike stateless RAG chatbots that only search static documentation, InfraMind AI remembers **real historical infrastructure incidents**, **confirmed root causes**, **what worked**, and **what failed** across sessions using **Hindsight by Vectorize** (`retain`, `recall`, `reflect`), and continuously improves as engineers confirm outcomes.

---

## Core Capabilities

- **Dual-Mode Infrastructure Monitoring**:
  - **Simulation Mode**: Safe, zero-container synthetic fleet (`Linux-01`, `Linux-02`, `Windows-01`, `Database-01`, `API-Server-01`, `Web-Server-01`) with realistic failure injection.
  - **Live Local Mode**: Read-only local laptop telemetry collected via `psutil` (CPU, RAM, Disk, Network I/O, Uptime, Top Processes), clearly tagged `[LIVE LOCAL]` vs `[SIMULATED DATA]`.
- **Deterministic Incident Detection**: Threshold evaluation (CPU/RAM 75%/90%, Disk 80%/95%), log signature matching, persistence windows, deduplication, and automatic recovery detection.
- **Persistent Memory via Hindsight Cloud (`hindsight-client`)**:
  - **Retain**: Stores 14-field confirmed incident experience records only after engineer confirmation.
  - **Recall**: Retrieves relevant historical incidents, successful resolutions, and failed troubleshooting attempts.
  - **Reflect**: Synthesizes recurring infrastructure failure patterns, root causes, and preventive maintenance opportunities.
- **Stateful 13-Node LangGraph Workflow**:
  - Intake -> Validation -> Classification -> Severity -> Hindsight Recall -> Runbook Retrieval -> Log Analysis -> Root Cause Hypothesis -> Ranking -> Safety Guardrails -> Engineer Feedback Checkpoint -> Hindsight Retention -> Report Generation.
- **Structured Root Cause Analysis (Pydantic-Validated)**:
  - Routes across **Groq Cloud** (default `openai/gpt-oss-120b`), optional **Ollama** (`llama3.2:3b`), and an honest evidence-grounded deterministic fallback when offline.
- **60-Second Hackathon Showcase ("AI Learning Demonstration")**:
  - Proves Before-Memory vs After-Memory improvement, failed-solution avoidance, and evidence discrimination (not blindly repeating an old solution when the process/logs differ).
- **Downloadable HTML & PDF Reports**: Individual incident postmortems and daily fleet health summaries.

---

## Quick Start (Windows PowerShell)

```powershell
cd "e:\InfraMind AI\InfraMind-AI"
.\setup.ps1
# Add GROQ_API_KEY and HINDSIGHT_API_KEY privately in .env
.\start.ps1
```

### Local URLs
- **Streamlit Dashboard**: http://localhost:8501
- **FastAPI Backend**: http://127.0.0.1:8000
- **Swagger / OpenAPI Docs**: http://127.0.0.1:8000/docs
- **Health Endpoint**: http://127.0.0.1:8000/health

### Separate Data & Demo Commands
```powershell
# Generate 32 synthetic sample incidents & 6 simulated servers in SQLite
.\.venv\Scripts\python.exe scripts\generate_sample_data.py

# Explicitly seed Hindsight Cloud with verified demo memories (only when credentials are ready)
.\.venv\Scripts\python.exe scripts\seed_hindsight.py --limit 10

# Reset local SQLite DB for a clean demonstration
.\.venv\Scripts\python.exe scripts\reset_demo.py
```

---

## Documentation Index
- [INSTALLATION.md](docs/INSTALLATION.md) — Hardware optimization, Python venv setup, API key & promo code instructions
- [ARCHITECTURE.md](docs/ARCHITECTURE.md) — Mermaid system & LangGraph diagrams + module-by-module explanation
- [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) — REST endpoints and request/response contracts
- [HINDSIGHT_INTEGRATION.md](docs/HINDSIGHT_INTEGRATION.md) — Exact `hindsight-client` SDK integration & anti-hallucination design
- [BAND_AI_USAGE.md](docs/BAND_AI_USAGE.md) — Official Band AI Desktop installation and multi-agent workflow guide
- [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) — 60-second live judge walkthrough
- [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — Common Windows/API/SDK errors and fixes
- [PROJECT_EXPLANATION.md](docs/PROJECT_EXPLANATION.md) — Plain-English explanation of every Python file & technology choice
- [HACKATHON_SUBMISSION.md](docs/HACKATHON_SUBMISSION.md) — Pitch, 3-minute script, LinkedIn post, technical article, Q&A, resume bullets
