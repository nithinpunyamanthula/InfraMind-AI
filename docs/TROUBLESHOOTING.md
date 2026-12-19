# Troubleshooting Guide — InfraMind AI

## 1. PowerShell Script Execution Policy Blocked
- **Symptom:** Running `.\setup.ps1` fails with `running scripts is disabled on this system`.
- **Fix (without weakening system security):** Run commands directly using the venv Python executable:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
  .\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.port 8501
  ```

## 2. Hindsight Cloud Shows "Not Configured" or Connection Error
- **Symptom:** Memory Explorer displays `HINDSIGHT_API_KEY is not set in .env` or HTTP 401/403.
- **Fix:** Ensure `.env` exists in `InfraMind-AI\.env` with valid `HINDSIGHT_API_KEY=hsk_...` and `HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io`. Restart the backend (`.\stop.ps1` then `.\start.ps1`).

## 3. Groq API Model Error or Rate Limit
- **Symptom:** `LLM provider 'groq' failed` in LangGraph trace.
- **Fix:** Verify `GROQ_API_KEY` in `.env` and confirm `GROQ_MODEL` is a supported model on [console.groq.com/docs/models](https://console.groq.com/docs/models) (e.g., `openai/gpt-oss-120b` or `llama-3.3-70b-versatile`). If offline, switch `LLM_PROVIDER=ollama` with `ollama serve` running `llama3.2:3b`, or `fallback` for deterministic offline demos.

## 4. Port 8000 or 8501 Already in Use
- **Fix:** Run `.\stop.ps1` or inspect listening processes via `netstat -ano | findstr :8000`.

## 5. High RAM Usage on 16 GB Laptop
- Keep `ENABLE_CHROMADB=false` in `.env`, avoid running unused Docker containers, and use Groq Cloud rather than large local models.
