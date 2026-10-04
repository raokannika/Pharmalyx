# PHASE 11 — APIS AND NETWORKING ARCHITECTURE

This document details the networking architecture, HTTP protocols, API endpoints, external connectors, and resiliency mechanisms implemented in the project.

---

## 1. Client-Server Architecture Overview

The system follows a classic **Three-Tier Architecture**:
1. **Presentation Tier (Client)**: Flutter application running in the user browser or mobile device (`lib/`).
2. **Application Tier (Backend Server)**: FastAPI Python ASGI application (`backend/`).
3. **Data Tier (Database & External Services)**: SQLite local persistence (`pharmalyx.db`) + Third-party Scientific APIs (PubMed, ClinicalTrials.gov, DrugBank) + LLM Cloud APIs (Google Gemini, Groq).

```
[ Flutter Web / App ]
         │
         │  HTTP / REST (JSON)
         ▼
┌──────────────────┐
│  FastAPI Backend │
└────────┬─────────┘
         │
         ├───► SQLite DB (Session & Cache)
         ├───► PubMed Entrez API (XML)
         ├───► ClinicalTrials.gov v2 API (JSON)
         ├───► DrugBank REST API (JSON)
         └───► Gemini / Groq LLM APIs (JSON)
```

---

## 2. Backend REST Endpoints Registry

| Method | Endpoint Path | Description | Request Body | Response Payload |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/query` | Triggers the 6-agent research pipeline. | `QueryRequest` JSON | `QueryResponse` JSON |
| `POST` | `/api/v1/sessions` | Creates a new research session. | `{"session_id": "..."}` | `SessionContext` JSON |
| `GET` | `/api/v1/sessions/{session_id}` | Fetches session chat history. | None | `SessionContext` JSON |
| `GET` | `/api/v1/sessions` | Lists recent research sessions. | Query `limit=20` | `list[dict]` JSON |
| `GET` | `/api/v1/health` | Backend health check & API keys check. | None | Health status dict |
| `POST` | `/api/v1/export/validate` | Validates report payload before PDF. | Response payload dict | `ReportValidationResult` |
| `POST` | `/api/v1/export/csv` | Generates downloadable CSV stream. | Response payload dict | `text/csv` attachment |
| `POST` | `/api/v1/export/bibtex` | Generates BibTeX citations file. | Response payload dict | `application/x-bibtex` |

---

## 3. HTTP Status Codes Handled

* **`200 OK`**: Request succeeded; pipeline completed successfully.
* **`400 Bad Request`**: Request text was empty or invalid (`backend/routes/query.py`).
* **`404 Not Found`**: Requested `session_id` does not exist in SQLite DB.
* **`422 Unprocessable Entity`**: FastAPI/Pydantic validation failed due to missing required fields.
* **`500 Internal Server Error`**: Pipeline runtime exception unhandled by agent fallbacks.

---

## 4. External API Integration Details

### 1. PubMed API (NCBI Entrez)
* **Base URL**: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils`
* **Protocol**: HTTP GET over TLS.
* **Endpoints**:
  - `/esearch.fcgi`: Searches literature index, returns JSON list of PMIDs.
  - `/efetch.fcgi`: Fetches XML abstract data for up to 200 PMIDs per batch.
* **Data Format**: XML parsed with `xml.etree.ElementTree`.

### 2. ClinicalTrials.gov API (v2)
* **Base URL**: `https://clinicaltrials.gov/api/v2`
* **Endpoint**: `/studies?format=json&query.cond={condition}&query.intr={intervention}`
* **Data Format**: JSON parsed into `UnifiedDocument` schema.

### 3. DrugBank API
* **Base URL**: `https://api.drugbank.com/v1`
* **Authentication**: `Authorization: Bearer {DRUGBANK_API_KEY}` header.
* **Endpoints**: `/drugs?q={name}` and `/drugs/{drugbank_id}`.

---

## 5. Resiliency, Retries, and Timeouts

### Connection Timeouts
* `httpx.AsyncClient(timeout=30)` in PubMed, ClinicalTrials, and Groq connectors ensures network hangs don't freeze backend worker threads forever.
* Flutter `http.post(...).timeout(const Duration(seconds: 90))` provides a 90-second client-side timeout boundary for full pipeline execution.

### Retries with Exponential Backoff
All connectors use the `tenacity` library:
```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
```
If an external service throws a network connection exception or HTTP 503 error, `tenacity` pauses for 2s, then 4s, then 8s before retrying up to 3 attempts.
