# Installation Guide — InfraMind AI

## 1. Verified Hardware & Environment Profile
InfraMind AI is tuned for Windows 11 laptops with **16 GB RAM** and **4 GB VRAM** (such as Intel Core i5-11400H + NVIDIA RTX 3050 Laptop GPU):
- **Zero simultaneous heavy Docker containers required** (runs natively on Windows via Python `.venv` + SQLite).
- **Cloud-first LLM & Memory**: Groq (`openai/gpt-oss-120b`) and Hindsight Cloud consume 0 GB local VRAM.
- **Optional lightweight local LLM**: Ollama `llama3.2:3b` fits within 4 GB VRAM if offline fallback is desired.
- **ChromaDB disabled by default** (`ENABLE_CHROMADB=false`) to conserve memory; lightweight keyword runbook retrieval is built in.

---

## 2. Step-by-Step Local Setup (Windows PowerShell)

```powershell
cd "e:\InfraMind AI\InfraMind-AI"
.\setup.ps1
```

`setup.ps1` automatically:
1. Creates an isolated virtual environment at `.venv\`.
2. Installs all pinned dependencies from `requirements.txt`.
3. Copies `.env.example` to `.env` if `.env` does not exist.
4. Initializes the SQLite database at `data/inframind.db`.

> **Note on PowerShell Execution Policy:** `.\setup.ps1`, `.\start.ps1`, and `.\stop.ps1` invoke `.\.venv\Scripts\python.exe` directly without weakening your system's PowerShell execution policy. If PowerShell blocks `.ps1` scripts on your profile, run commands directly via `.\.venv\Scripts\python.exe`.

---

## 3. Obtaining & Configuring API Keys Privately

Open `.env` in VS Code (never commit `.env` to Git):

### A. Groq Cloud API Key (Primary LLM)
1. Visit [https://console.groq.com/](https://console.groq.com/) and sign in.
2. Create an API key under **API Keys**.
3. Set in `.env`:
   ```env
   GROQ_API_KEY=gsk_your_key_here
   GROQ_MODEL=openai/gpt-oss-120b
   LLM_PROVIDER=groq
   ```

### B. Hindsight Cloud API Key (Persistent Memory)
1. Visit [https://ui.hindsight.vectorize.io/](https://ui.hindsight.vectorize.io/) and sign in.
2. Check Billing / Credits if redeeming the hackathon promo code **`MEMHACK1218`** (availability depends on the active hackathon campaign window; verify before assuming credits are applied).
3. Create an API key (starts with `hsk_`) and set in `.env`:
   ```env
   HINDSIGHT_API_KEY=hsk_your_key_here
   HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io
   HINDSIGHT_BANK_ID=inframind-demo
   ```

### C. Optional Local Ollama Fallback
If you wish to test local inference:
```powershell
ollama pull llama3.2:3b
```
Ensure `OLLAMA_BASE_URL=http://localhost:11434` and `OLLAMA_MODEL=llama3.2:3b` in `.env`.

---

## 4. Running & Stopping the Application

```powershell
# Start FastAPI (8000) and Streamlit (8501)
.\start.ps1

# Stop both processes
.\stop.ps1
```

### Optional Docker Compose Deployment
```powershell
docker compose up --build
```
