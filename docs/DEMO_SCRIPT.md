# 60-Second Hackathon Judge Demo Script

## Goal
Prove in under 60 seconds that **InfraMind AI** gets measurably smarter through **persistent Hindsight memory**, avoids repeating **failed solutions**, and refuses to **blindly hallucinate** past fixes when current evidence differs.

---

## Pre-Demo Checklist
1. `.env` has valid `GROQ_API_KEY` and `HINDSIGHT_API_KEY`.
2. Services running via `.\start.ps1`:
   - Dashboard open at `http://localhost:8501`
   - Navigate to **AI Learning Demonstration** in the sidebar.
   - Confirm the green **Hindsight Cloud Connected** banner is visible.

---

## Live 60-Second Walkthrough

1. **0:00–0:10 — Scenario 1 (Without Memory):**
   - Click **1. Generate Incident** (`Linux-01`, CPU 96%, RAM 72%, Disk 55%, `python3 batch_worker.py` spinning).
   - Click **2. Analyze Without Memory**.
   - Point out to judges: *"With memory off, the AI gives generic CPU troubleshooting advice with zero historical incident links."*

2. **0:10–0:25 — Scenario 2 (Engineer Feedback -> Hindsight Retain):**
   - Click **3. Save Engineer Feedback**.
   - Explain: *"The SRE confirms the root cause was an infinite retry loop in `batch_worker.py`, fixes it, restarts the service, and Hindsight retains this verified 14-field experience."*

3. **0:25–0:40 — Scenario 3 (With Memory in Fresh Session):**
   - Click **4. Analyze With Memory** -> **5. Show Retrieved Memories** -> **6. Compare Results**.
   - Point out side-by-side comparison: *"In a brand-new incident session, Hindsight recalls Scenario 1's incident ID and immediately recommends checking `batch_worker.py`, while checking current evidence."*

4. **0:40–0:50 — Scenario 4 (Failed Solution Memory):**
   - Click **Scenario 4: Record Failed Solution & Re-Analyze**.
   - Point out `previous_failed_actions`: *"Because an engineer logged that increasing the thread pool failed, the agent warns future responders NOT to repeat it."*

5. **0:50–1:00 — Scenario 5 (Different Root Cause — Evidence Discrimination):**
   - Click **Scenario 5: Different Root Cause (pigz Backup)**.
   - Point out: *"CPU is 94.5% on the same server Linux-01, but logs show `pigz` backup compression while `batch-processor-service` is idle. The agent recognizes the evidence differs and does NOT blindly repeat the Python batch fix."*
