# Band AI Desktop Usage Guide — InfraMind AI

> **Honesty Note:** Band AI Desktop (formerly *Jam*, from [https://www.band.ai/](https://www.band.ai/)) is a **developer multi-agent coordination desktop workspace** — it is **not** a runtime REST API library imported into FastAPI. This guide documents how Band AI Desktop is actually installed and used alongside InfraMind AI according to official Band AI documentation.

---

## 1. What Band AI Desktop Does
Band Desktop connects multiple local AI coding agents (such as **Antigravity**, **Claude Code**, **Codex**, **GitHub Copilot**, **Cursor**, **OpenCode**, and **Gemini CLI**) inside shared **Band rooms** on your laptop so agents can coordinate, hand off tasks via `@mentions`, review each other's diffs, and escalate decisions to you in a single **Work** view.

- **Bring Your Own Account (BYOA):** Band Desktop orchestrates your locally installed coding agents using your existing accounts/subscriptions; it does not supply model tokens.
- **Included CLI & Daemon:** The Windows installer automatically sets up the `band` CLI and local background daemon.

---

## 2. Installing Band AI Desktop on Windows 11
1. Ensure you have a Band account and at least one supported coding agent installed locally.
2. Open **[https://band.ai/download](https://band.ai/download)** and download the official Windows x64 installer (`jam-windows-x64-setup.exe`).
3. Run `jam-windows-x64-setup.exe` (installs for the current user and automatically installs Microsoft Edge WebView2 if missing).
4. Launch **Band Desktop**, sign in through the setup wizard, select your local coding agents, and confirm the readiness checks pass for the `band` CLI and daemon.

---

## 3. How to Use Band AI Desktop in This Hackathon Project
Use Band Desktop as your **engineering collaboration room** for building, testing, and reviewing `e:\InfraMind AI\InfraMind-AI`:
1. Open Band Desktop and create a Band room pointing to workspace `e:\InfraMind AI\InfraMind-AI`.
2. Add two complementary agents (for example, a builder agent and a reviewer/tester agent).
3. Coordinate parallel tasks in the room:
   - Have one agent extend monitoring scenarios or Streamlit components.
   - `@mention` the second agent to review diff safety (secret redaction, Pydantic schemas, SQLite transaction safety) and run `pytest`.
4. Review blockers and approvals directly in Band Desktop's **Work** tab without switching between terminal windows.
