# PHASE 18 — REALISTIC DEBUGGING TRAINING & TROUBLESHOOTING

This document presents 5 realistic bug scenarios based on actual code failures, designed to train your diagnostic skills.

---

## Scenario 1 (Easy): Pydantic ValidationError on Missing Enum Value

### 1. Symptom
The user sends a research query. FastAPI returns an HTTP 500 server error, and the console displays a validation traceback.

### 2. Error Log
```text
pydantic_core._pydantic_core.ValidationError: 1 validation error for StructuredQuery
grounding -> user_intent
  Input should be 'drug_repurposing', 'evidence_retrieval', 'drug_interaction', 'clinical_trial', 'contradiction_check', 'drug_comparison' or 'general_summary' [type=enum, input_value='repurpose_drug', input_type=str]
```

### 3. Diagnostic Question
What caused this error and where in the code did it occur?

### 4. Solution & Fix
* **Root Cause**: In `backend/agents/qua/agent.py`, Gemini LLM returned `"user_intent": "repurpose_drug"`, which is not a valid string in the `IntentType` Enum defined in `backend/models/schemas.py`.
* **Fix**: In `_parse_result()`, wrap Enum initialization in a `try-except ValueError` block:
  ```python
  try:
      intent = IntentType(intent_str)
  except ValueError:
      intent = IntentType.DRUG_REPURPOSING # Default fallback
  ```

---

## Scenario 2 (Easy): Missing Environment Variable Crash

### 1. Symptom
The FastAPI server fails to generate LLM outputs, returning error messages saying `API key not found`.

### 2. Error Log
```text
ValueError: API key not provided for Gemini SDK. Set GEMINI_API_KEY environment variable.
```

### 3. Diagnostic Question
Why did `.env` fail to load?

### 4. Solution & Fix
* **Root Cause**: In `backend/config.py`, the loop checking `env_path` searched `backend/.env` and `project_root/.env`. If `.env` is named `.env.example` or placed in a different folder, `load_dotenv` skips it, leaving `GEMINI_API_KEY = ""`.
* **Fix**: Ensure `.env` is located in `d:\Pharmalyx-main\backend\.env` and contains `GEMINI_API_KEY=AIzaSy...`.

---

## Scenario 3 (Intermediate): PubMed Rate Limit (HTTP 429)

### 1. Symptom
The Retrieval Agent completes, but `total_sources_retrieved` is `0` and logs show repeated retry warnings.

### 2. Error Log
```text
WARNING | pharmalyx.connector.pubmed | PubMed connector failed: 429 Client Error: Too Many Requests for url: https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi
```

### 3. Diagnostic Question
Why is PubMed returning 429 errors and how should rate limits be handled?

### 4. Solution & Fix
* **Root Cause**: NCBI Entrez API caps unauthenticated requests at 3 requests per second. Making rapid concurrent searches exceeds this limit.
* **Fix**: Add a valid NCBI API key (`PUBMED_API_KEY`) in `.env` (which increases rate limit to 10 requests/sec) or add `asyncio.sleep(0.35)` delays between batch requests in `backend/agents/retrieval/connectors/pubmed.py`.

---

## Scenario 4 (Intermediate): SQLite Database Lock Error

### 1. Symptom
Under multiple concurrent query requests, the backend throws an `OperationalError`.

### 2. Error Log
```text
sqlite3.OperationalError: database is locked
```

### 3. Diagnostic Question
Why is SQLite throwing a lock error during async requests?

### 4. Solution & Fix
* **Root Cause**: Multiple async worker threads in `session_service.py` and `cache_service.py` open independent connection handles trying to write (`INSERT OR REPLACE`) to `pharmalyx.db` simultaneously. SQLite locks the entire database file during writes.
* **Fix**: Enable Write-Ahead Logging (WAL mode) during DB initialization in `SessionService.init_db()`:
  ```python
  await db.execute("PRAGMA journal_mode=WAL;")
  ```

---

## Scenario 5 (Hard): JSON Decode Error from LLM Markdown Fencing

### 1. Symptom
Agent 5 (Summarisation Agent) fails, falling back to `_fallback_summary()` with empty 17 sections.

### 2. Error Log
```text
ERROR | pharmalyx.agent.summarisation | SA summarisation failed: Expecting value: line 1 column 1 (char 0)
Raw LLM Text: ```json
{
  "executive_summary": "Montelukast..."
}
```
```

### 3. Diagnostic Question
Why did `json.loads()` fail when the text clearly contains JSON?

### 4. Solution & Fix
* **Root Cause**: The LLM wrapped its JSON response in Markdown code block fences (````json ... ````). Passing raw fenced text directly into standard `json.loads()` raises a `JSONDecodeError`.
* **Fix**: In `backend/services/gemini_service.py`, `_parse_json_string()` strips code fences before parsing:
  ```python
  if text.startswith("```"):
      text = text.split("\n", 1)[1] if "\n" in text else text[3:]
      if text.endswith("```"):
          text = text[:-3]
      text = text.strip()
  ```
