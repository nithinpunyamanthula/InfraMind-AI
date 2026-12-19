# Hindsight Integration Guide — InfraMind AI

InfraMind AI uses the official **`hindsight-client`** Python SDK (`Hindsight`) by Vectorize connected to **Hindsight Cloud** (`https://api.hindsight.vectorize.io`).

---

## 1. Why Hindsight vs. a Traditional RAG Chatbot

| Dimension | Traditional RAG Chatbot | InfraMind AI + Hindsight |
|---|---|---|
| **What it stores** | Static PDF/Markdown chunks | Structured **experiential memories** of real incidents |
| **Learning loop** | Static unless re-indexed manually | Continuous `retain` after engineer confirmation |
| **Failure awareness** | Rarely tracks failed attempts | Explicitly records & surfaces `failed_solutions` to avoid |
| **Retrieval engine** | Single-pass cosine similarity | Hindsight **TEMPR** (semantic, BM25, entity graph, temporal) |
| **Cross-incident reasoning** | None | `reflect()` synthesizes recurring causes & maintenance gaps |
| **Truth boundary** | Often confuses LLM guesses with fact | Separates AI hypothesis from engineer-confirmed resolution |

---

## 2. Exact SDK Methods Used

Installed package: `hindsight-client` (`from hindsight_client import Hindsight`).

1. **Initialization** (`memory/hindsight_client.py`):
   ```python
   client = Hindsight(
       base_url="https://api.hindsight.vectorize.io",
       api_key=HINDSIGHT_API_KEY,
       timeout=25.0,
       max_attempts=2,
   )
   ```
2. **Retain** (`memory/retain.py`):
   Calls `client.retain(bank_id=..., content=..., timestamp=..., context=..., document_id=incident_id, metadata=..., tags=...)`.
   Only invoked after an engineer confirms a root cause or solution outcome (never stores unverified AI guesses as successful resolutions).
3. **Recall** (`memory/recall.py`):
   Calls `client.recall(bank_id=..., query=..., max_tokens=2048, budget="mid", include_source_facts=True, tags=...)` to retrieve historical incident IDs, confirmed root causes, successful fixes, and previously failed attempts.
4. **Reflect** (`memory/reflect.py`):
   Calls `client.reflect(bank_id=..., query=..., budget="low", context=..., include_facts=True)` to uncover recurring infrastructure bottlenecks and preventive actions.

---

## 3. Promo Code & Cloud Setup (`MEMHACK1218`)
1. Sign in at [https://ui.hindsight.vectorize.io/](https://ui.hindsight.vectorize.io/).
2. Open Billing / Credits and check whether promotional code **`MEMHACK1218`** is currently active for your hackathon account. Do not assume the code is active until confirmed in the UI.
3. Generate an API key (`hsk_...`) and set `HINDSIGHT_API_KEY` in `.env`.
4. To verify real connectivity:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests/test_external_integration.py -v
   ```
   Or check `/memory/status` in the **Settings** or **Hindsight Memory Explorer** page.
