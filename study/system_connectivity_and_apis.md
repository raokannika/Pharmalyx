# SYSTEM CONNECTIVITY, NETWORKING & API ARCHITECTURE

This document details how every component in Pharmalyx / Pharmalyx connects to others, how data flows between frontend, backend, databases, and external APIs, and why each specific API and dataset was chosen.

---

## 1. End-to-End System Connectivity Diagram

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                                 FRONTEND (FLUTTER / DART)                         │
│                                                                                  │
│   User Enters Query ──► AppState.submitResearchQuery()                           │
│                                 │                                                │
│                                 ▼                                                │
│                   PharmalyxApiService.submitQuery()                              │
└─────────────────────────────────┬────────────────────────────────────────────────┘
                                  │
                                  │  HTTP POST /api/v1/query
                                  │  Header: Content-Type: application/json
                                  │  Payload: QueryRequest JSON
                                  ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│                                 BACKEND (FASTAPI / PYTHON)                       │
│                                                                                  │
│   backend/main.py (FastAPI App, CORSMiddleware, Lifespan)                        │
│                                 │                                                │
│                                 ▼                                                │
│   backend/routes/query.py (execute_query endpoint -> QueryRequest validation)    │
│                                 │                                                │
│                                 ▼                                                │
│   backend/orchestrator/pipeline.py (AgentPipeline orchestrates 6 agents)         │
└───────┬─────────────────────────┬─────────────────────────┬──────────────────────┘
        │                         │                         │
        │ SQLite (aiosqlite)      │ HTTP REST (httpx)       │ Google / Groq SDKs
        ▼                         ▼                         ▼
┌───────────────┐        ┌─────────────────┐       ┌─────────────────┐
│ LOCAL DB      │        │ EXTERNAL APIs   │       │ LLM PROVIDERS   │
│               │        │                 │       │                 │
│ pharmalyx.db  │        │ • PubMed Entrez │       │ • Gemini 2.5    │
│ • sessions    │        │ • ClinicalTrials│       │   Flash         │
│ • api_cache   │        │ • DrugBank      │       │ • Groq Llama-3.3│
└───────────────┘        └─────────────────┘       └─────────────────┘
```

---

## 2. Frontend to Backend Connection (Flutter $\rightarrow$ FastAPI)

### Protocol & Stack
* **Protocol**: HTTP/1.1 REST JSON.
* **Frontend HTTP Client**: `http` Dart package (`package:http/http.as_http`).
* **Backend ASGI Server**: Uvicorn running FastAPI on `http://0.0.0.0:8000`.

### Request & Response Data Flow
1. **Frontend Request Invocation**:
   In `lib/services/pharmalyx_api_service.dart`:
   ```dart
   final url = Uri.parse('$baseUrl/api/v1/query');
   final response = await http.post(
     url,
     headers: {'Content-Type': 'application/json'},
     body: jsonEncode({
       'raw_query': rawQuery,
       'session_id': sessionId,
       'conversation_history': conversationHistory,
       'user_preferences': {'verbosity': 'standard'},
     }),
   ).timeout(const Duration(seconds: 90));
   ```
2. **Backend Route Handler & Deserialization**:
   In `backend/routes/query.py`:
   FastAPI reads incoming JSON, parses it into `request: QueryRequest` Pydantic model (`backend/models/schemas.py`), and invokes `pipeline.run(request)`.
3. **Backend Serialization & Response**:
   `AgentPipeline` returns a validated `QueryResponse` Pydantic object. FastAPI converts it to JSON and returns HTTP `200 OK`.
4. **Frontend UI Re-render**:
   `PharmalyxApiService` converts JSON to `PharmalyxQueryResponse` Dart model (`lib/models/research_models.dart`). `AppState` calls `notifyListeners()`, causing Flutter widgets to paint the updated cards and text.

---

## 3. Backend to External Scientific APIs & Datasets

### 1. PubMed API (NCBI Entrez E-Utilities)
* **Connector Location**: `backend/agents/retrieval/connectors/pubmed.py`
* **Protocol**: HTTP GET over TLS using `httpx.AsyncClient(timeout=30)`.
* **Endpoints**:
  - `esearch.fcgi`: Queries PubMed literature index $\rightarrow$ returns JSON PMID list.
  - `efetch.fcgi`: Fetches full XML abstracts for PMIDs in batches of 200.
* **Why Used**: PubMed is the world's premier biomedical database containing over 36 million peer-reviewed literature citations.
* **XML Parsing**: Uses Python's `xml.etree.ElementTree` to parse `<PubmedArticle>`, `<ArticleTitle>`, `<AbstractText>`, `<PubDate>`, `<Author>`, and `<MeshHeading>` XML elements into `UnifiedDocument` instances.

### 2. ClinicalTrials.gov v2 API
* **Connector Location**: `backend/agents/retrieval/connectors/clinicaltrials.py`
* **Protocol**: HTTP GET over TLS using `httpx.AsyncClient`.
* **Endpoint**: `https://clinicaltrials.gov/api/v2/studies?query.cond={condition}&query.intr={intervention}&format=json`
* **Why Used**: Provides live official data on active/completed clinical trial phases, NCT IDs, lead sponsors, enrollment counts, and primary outcome metrics.

### 3. DrugBank API
* **Connector Location**: `backend/agents/retrieval/connectors/drugbank.py`
* **Protocol**: HTTP GET with `Authorization: Bearer {DRUGBANK_API_KEY}` header.
* **Endpoints**: `/v1/drugs?q={name}` and `/v1/drugs/{drugbank_id}`.
* **Why Used**: Provides official structural pharmacology data, drug targets, approved indications, mechanisms of action, and drug-drug interactions (DDIs).
* **Fault Tolerance**: If no API key is present in `.env`, the connector gracefully sets `_available = False` and returns empty lists without crashing the application.

---

## 4. Backend to LLM Providers (`GeminiService`)

### Code Location: `backend/services/gemini_service.py`

### Supported Providers:
1. **Google Gemini API**: Uses `google.generativeai` official Python SDK. Model: `gemini-2.5-flash` for JSON/text generation and `text-embedding-004` for 768-dim embeddings.
2. **Groq LPU API**: Uses `httpx.AsyncClient` posting to `https://api.groq.com/openai/v1/chat/completions` with Bearer auth running `llama-3.3-70b-versatile`.

### Dual-Provider Failover & Concurrency Control:
* **Concurrency Control**: `self._semaphore = asyncio.semaphore(5)` limits active concurrent LLM API calls to 5 to avoid rate-limiting exceptions.
* **Automatic Failover**:
  ```python
  if self.primary_provider == "gemini":
      try:
          return await self._generate_json_gemini(...)
      except Exception as e:
          if settings.GROQ_API_KEY:
              return await self._generate_json_groq(...) # Failover to Groq
          raise
  ```

---

## 5. Backend to Database (SQLite Persistence)

### Code Location: `backend/services/session_service.py` & `cache_service.py`
* **Database Engine**: Embedded SQLite 3 at `backend/data/pharmalyx.db`.
* **Async Library**: `aiosqlite`.
* **Tables**:
  - `sessions`: Stores `session_id`, `conversation_history` (JSON string array), `user_preferences`, `created_at`, `updated_at`. Retains a sliding window of the 10 most recent messages.
  - `api_cache`: Stores MD5 hash `cache_key`, `cache_type`, `payload` (JSON string), `created_at`, `expires_at` (TTL timestamp). Prevents duplicate expensive queries to PubMed or Gemini.
