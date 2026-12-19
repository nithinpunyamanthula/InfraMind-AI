# System Architecture — InfraMind AI

## 1. End-to-End Application Data Flow

```mermaid
flowchart TD
    M["Server Metrics & Logs<br/>(Simulation Fleet or Live psutil)"] --> MON["Monitoring Engine<br/>(monitoring/collector.py & simulator.py)"]
    MON --> DET["Incident Detection Engine<br/>(monitoring/detector.py & log_analyzer.py)"]
    DET --> API["FastAPI Backend + SQLite<br/>(backend/main.py & routes/)"]
    API --> LG["Stateful LangGraph Agent<br/>(agents/graph.py)"]
    LG --> REC["Hindsight Memory Recall<br/>(memory/recall.py)"]
    LG --> RB["Markdown Runbook Retrieval<br/>(services/runbook_service.py)"]
    REC --> LLM["Groq LLM Root Cause Analysis<br/>(services/llm_service.py)"]
    RB --> LLM
    LLM --> UI["Streamlit Engineer Dashboard<br/>(frontend/app.py)"]
    UI --> FB["Engineer Feedback & Confirmation<br/>(backend/routes/feedback.py)"]
    FB --> RET["Hindsight Memory Retention<br/>(memory/retain.py)"]
    RET --> REF["Hindsight Pattern Reflection<br/>(memory/reflect.py)"]
    RET --> REC
```

---

## 2. Stateful LangGraph Incident Workflow (13 Nodes + Conditional Routing)

```mermaid
flowchart TD
    S(["START"]) --> N1["1. receive_incident"]
    N1 --> N2["2. validate_input"]
    N2 -->|invalid| N13["13. generate_incident_report"]
    N2 -->|insufficient_evidence| N6["6. retrieve_relevant_runbooks"]
    N2 -->|valid| N3["3. classify_incident"]
    N3 --> N4["4. determine_severity"]
    N4 --> N5["5. retrieve_hindsight_memories"]
    N5 -->|no_memory / similar_found / prev_failed / api_failure| N6
    N6 --> N7["7. analyze_logs"]
    N7 --> N8["8. generate_probable_root_causes"]
    N8 --> N9["9. rank_recommendations"]
    N9 --> N10["10. validate_recommendations"]
    N10 --> N11["11. request_engineer_feedback"]
    N11 -->|awaiting_feedback| PAUSE(["Pause for Human Approval"])
    N11 -->|feedback_submitted| N12["12. store_confirmed_experience"]
    N11 -->|escalation_required| N13
    N12 --> N13
    N13 --> E(["END"])
```

---

## 3. Why Each Technology Is Used

| Layer | Technology | Role & Justification |
|---|---|---|
| **Backend API** | FastAPI + Uvicorn + Pydantic | Fast typed REST endpoints, Swagger docs, strict JSON validation for AI outputs. |
| **Frontend UI** | Streamlit + Plotly | Rapid enterprise observability UI with interactive dark-navy telemetry charts. |
| **Agent Orchestration** | LangGraph | Deterministic stateful graph with conditional branches and human-in-the-loop resumption. |
| **Primary LLM** | Groq (`openai/gpt-oss-120b`) | Ultra-fast cloud reasoning (~500 tps) with zero local VRAM overhead. |
| **Local Fallback LLM** | Ollama (`llama3.2:3b`) | Optional offline model sized to fit a 4 GB RTX 3050 GPU. |
| **Persistent Memory** | Hindsight Cloud (`hindsight-client`) | Structured experiential memory (`retain`, `recall`, `reflect`) tracking root causes, successes, and failures. |
| **Relational Store** | SQLite + SQLAlchemy | Lightweight zero-server persistence for metrics, incidents, feedback audit trails, and analytics. |
| **Live Telemetry** | `psutil` | Cross-platform read-only host metrics without external agents. |
| **Reporting** | ReportLab + HTML | Generates portable, styled HTML and PDF postmortems. |
