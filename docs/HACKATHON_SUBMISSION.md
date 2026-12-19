# Hackathon Submission Pack — InfraMind AI

> **Note:** All materials below are drafts prepared for manual review and submission. Nothing is published automatically.

---

## 1. 60-Second Hackathon Pitch

"Every engineering team has suffered the 2:00 AM outage where an on-call engineer wastes 40 minutes trying a fix that **already failed three months ago**—because traditional AI chatbots and RAG tools only search static docs, not lived operational experience.

**InfraMind AI** is a self-learning infrastructure incident response agent powered by **Hindsight by Vectorize**, **LangGraph**, and **Groq**. When an incident hits—like CPU spiking to 96% on `Linux-01`—InfraMind AI checks live metrics and logs, **recalls** past incidents from Hindsight Cloud, highlights **what worked** and **what previously failed**, and produces a structured, human-approved root cause analysis in seconds. Even better: it checks whether current process evidence actually matches the memory, so it never blindly repeats an old fix when the root cause differs. Once the engineer confirms the real outcome, Hindsight **retains** that verified experience and **reflects** across incidents—turning every outage into permanent institutional intelligence."

---

## 2. 3-Minute Demo Video Script

- **0:00–0:30 (Problem):** Explain alert fatigue and organizational amnesia—why static runbook RAG misses what worked vs. what failed in production.
- **0:30–1:00 (Architecture):** Show the Mermaid pipeline (`psutil`/Simulation -> Incident Detector -> FastAPI -> 13-node LangGraph -> Hindsight `recall`/`retain`/`reflect` + Groq `openai/gpt-oss-120b` -> Streamlit Dashboard).
- **1:00–2:15 (Live AI Learning Demonstration Page):**
  - Run **Scenario 1 (Without Memory)**: generic recommendations on `Linux-01` 96% CPU.
  - Run **Scenario 2 (Engineer Feedback)**: confirm Python `batch_worker.py` infinite loop & retain in Hindsight Cloud.
  - Run **Scenario 3 (With Memory)**: fresh incident immediately recalls Scenario 2 and surfaces the exact fix.
  - Run **Scenario 4 (Failed Solution Memory)**: log a failed thread-pool tweak and show the agent warning against repeating it.
  - Run **Scenario 5 (Evidence Discrimination)**: trigger `pigz` backup CPU spike on `Linux-01` and prove the agent distinguishes root causes instead of parroting old memory.
- **2:15–2:45 (Memory Explorer, Reflect & Analytics):** Show Hindsight Memory Explorer (`recall` + `reflect`), real DB-calculated Learning Analytics, and one-click PDF postmortem generation.
- **2:45–3:00 (Wrap-up):** Highlight hardware efficiency (runs natively on a 16 GB RAM / 4 GB VRAM laptop), safety guardrails (read-only monitoring + human approval), and call to action.

---

## 3. LinkedIn Project Announcement Draft

Excited to share **InfraMind AI** — a Self-Learning Infrastructure Incident Response Agent built for the hackathon using **Hindsight by Vectorize**, **LangGraph**, **Groq**, **FastAPI**, and **Streamlit**!

Traditional incident assistants forget everything once the chat closes. InfraMind AI closes the feedback loop:
- Detects CPU, RAM, Disk, DB, timeout, and HTTP 500 anomalies (via `psutil` live telemetry or a 6-server simulation fleet)
- Orchestrates a 13-node **LangGraph** workflow with human-in-the-loop approval
- Uses **Hindsight Cloud** (`retain`, `recall`, `reflect`) to remember confirmed root causes, successful runbooks, AND previously failed troubleshooting attempts
- Prevents blind repetition by verifying current process/log evidence before recommending historical fixes

#AI #AgenticAI #DevOps #SRE #Hindsight #LangGraph #Groq #Python #Hackathon

---

## 4. Technical Article Draft (Outline & Summary)

**Title:** *Why Incident Response Agents Need Experiential Memory, Not Just Static RAG*
- **Section 1: The Limits of Stateless Runbook RAG** — Static docs tell you what *might* happen; operational memory tells you what *actually* happened on `Linux-01` last Tuesday and what failed.
- **Section 2: Designing the Truth Boundary** — Separating AI hypotheses (`probable_root_cause`) from engineer-confirmed ground truth (`actual_root_cause`) before calling `Hindsight.retain()`.
- **Section 3: Stateful 13-Node LangGraph Orchestration** — Pausing for human approval and resuming into Hindsight retention.
- **Section 4: Evidence Discrimination** — Preventing confirmation bias when two incidents share symptoms (95% CPU) but have different underlying processes (`batch_worker.py` vs `pigz`).

---

## 5. Judge / Interview Q&A

1. **Q: How is InfraMind AI different from a traditional RAG chatbot?**  
   *A:* Traditional RAG embeds static documents once. InfraMind AI retains structured 14-field incident outcomes (confirmed root cause, successful fixes, AND failed attempts) into Hindsight, retrieves via multi-strategy TEMPR (`recall`), synthesizes cross-incident patterns (`reflect`), and pauses for human confirmation before storing new memories.
2. **Q: How do you prevent the AI from hallucinating past incidents or repeating wrong fixes?**  
   *A:* Two layers: (1) `LLMService` strips any cited historical incident ID not actually present in the `recall()` response, and (2) the prompt and deterministic logic cross-check current `top_processes` and logs against recalled memories (proven in Scenario 5).
3. **Q: Is the agent allowed to restart servers or kill processes automatically?**  
   *A:* No. Monitoring is read-only by default, dangerous shell commands are filtered in `validate_recommendations`, and `requires_human_approval` is enforced as `true`.

---

## 6. Resume Project Description

**InfraMind AI — Self-Learning Infrastructure Incident Response Agent**  
*Python, FastAPI, LangGraph, Hindsight Cloud, Groq API, Streamlit, SQLAlchemy, psutil, ReportLab, Pytest*
- Architected a 13-node stateful LangGraph incident response agent integrating Hindsight persistent memory (`retain`, `recall`, `reflect`) and Groq LLM structured JSON analysis (`openai/gpt-oss-120b`) validated via Pydantic.
- Built dual-mode infrastructure telemetry (read-only `psutil` live metrics + 6-server failure simulator) with persistence windows, alert deduplication, recovery detection, secret redaction, and prompt-injection sanitization.
- Implemented an engineer feedback loop with HTML/PDF postmortem generation and a live before-and-after learning benchmark demonstrating failed-solution avoidance and evidence-grounded root cause discrimination.
