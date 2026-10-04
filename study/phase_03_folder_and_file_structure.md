# PHASE 3 — FOLDER AND FILE STRUCTURE ANALYSIS

This document provides a deep structural breakdown of every primary file in the repository, ordering files by architectural importance.

---

## 1. Backend Core Infrastructure

### `backend/config.py`
* **Purpose**: Centralized application configuration management loading environment variables with defaults.
* **Key Classes / Functions**: `Settings(BaseSettings)`, `settings = Settings()`.
* **Who calls it**: Almost every backend module (`main.py`, `pipeline.py`, connectors, agents, services).
* **What it calls**: `pydantic_settings.BaseSettings`, `dotenv.load_dotenv`.
* **Data Entering**: `.env` file or process environment variables.
* **Data Leaving**: Typed `settings` singleton object (e.g., `settings.GEMINI_MODEL`, `settings.CONTRADICTION_THRESHOLD`).
* **Concepts to Learn**: Pydantic `BaseSettings`, environment variable parsing, default settings management.

---

### `backend/main.py`
* **Purpose**: Production ASGI server entry point for Uvicorn. Initializes FastAPI app, CORS middleware, lifespan events, and routers.
* **Key Classes / Functions**: `lifespan(app: FastAPI)`, `FastAPI()`, `root()`.
* **Who calls it**: Uvicorn server (`uvicorn main:app --reload`).
* **What it calls**: `SessionService().init_db()`, `app.include_router(query_router)`, `app.include_router(export_router)`.
* **Data Entering**: HTTP requests on port 8000.
* **Data Leaving**: JSON responses, OpenAPI swagger docs (`/docs`).
* **Concepts to Learn**: ASGI lifespan context managers (`asynccontextmanager`), CORS middleware configuration, route inclusion.

---

### `backend/models/schemas.py`
* **Purpose**: Sole source of truth for all Pydantic data schemas, enums, agent contracts, and database context objects.
* **Key Classes**:
  - `MoleculeGrounding`: Anchors molecule name, indication, intent.
  - `QueryRequest` / `QueryResponse`: HTTP payload contracts.
  - `StructuredQuery`: Agent 1 (QUA) contract.
  - `UnifiedDocument` / `RetrievalResult`: Agent 2 (RA) contract.
  - `RankedDocument` / `EQSComponents`: Agent 3 (ERA) contract.
  - `ContradictionPair` / `ContradictionReport`: Agent 4 (CDA) contract.
  - `EvidenceSummary`: Agent 5 (SA) contract (17 repurposing sections).
  - `EvidenceCard` / `ContradictionAlert`: Agent 6 (RGA) contract.
* **Who calls it**: All backend agents, orchestrator, routes, and services.
* **What it calls**: `pydantic.BaseModel`, `Field`, `enum.Enum`.
* **Data Entering**: Python dicts or raw JSON.
* **Data Leaving**: Strictly validated Pydantic model instances.
* **Concepts to Learn**: Strong typing in Python, schema inheritance (`RankedDocument(UnifiedDocument)`), UUID field defaults.

---

### `backend/orchestrator/pipeline.py`
* **Purpose**: Driver class that instantiates all 6 agents and executes them sequentially in a unified data pipeline.
* **Key Classes / Functions**: `AgentPipeline.run(request: QueryRequest) -> QueryResponse`.
* **Who calls it**: `backend/routes/query.py` (`execute_query`).
* **What it calls**:
  - `QueryUnderstandingAgent.process` (Agent 1)
  - `RetrievalAgent.process` (Agent 2)
  - `EvidenceRankingAgent.process` (Agent 3)
  - `ContradictionDetectionAgent.process` (Agent 4)
  - `SummarisationAgent.process` (Agent 5)
  - `ResponseGenerationAgent.process` (Agent 6)
* **Data Entering**: `QueryRequest` object.
* **Data Leaving**: Final compiled `QueryResponse` object.
* **Concepts to Learn**: Pipeline design pattern, state passing between pipeline stages, execution timing logging.

---

## 2. The 6 Backend AI Agents

### `backend/agents/qua/agent.py` (Agent 1 — Query Understanding Agent)
* **Purpose**: Extracts canonical drug molecule name (*Molecule Grounding*), target indication, intent, entities, and builds search queries.
* **Key Classes / Functions**: `QueryUnderstandingAgent.process()`, `_parse_result()`, `_fallback_query()`.
* **Who calls it**: `AgentPipeline`.
* **What it calls**: `GeminiService.generate_json()`.
* **Data Entering**: Raw natural language string (e.g. `"Evaluate Montelukast for pediatric asthma"`), conversation history.
* **Data Leaving**: `StructuredQuery` object with `MoleculeGrounding`.
* **Concepts to Learn**: Information extraction via LLM, heuristic fallback parsing, PubMed search string construction.

---

### `backend/agents/retrieval/agent.py` (Agent 2 — Retrieval Agent)
* **Purpose**: Fetches scientific literature and trial data from PubMed, ClinicalTrials.gov, and DrugBank concurrently, normalizes data, and deduplicates.
* **Key Classes / Functions**: `RetrievalAgent.process()`, `_fetch_pubmed_safe()`, `_fetch_clinical_trials_safe()`, `_fetch_drugbank_safe()`, `_deduplicate()`.
* **Who calls it**: `AgentPipeline`.
* **What it calls**: `PubMedConnector`, `ClinicalTrialsConnector`, `DrugBankConnector`.
* **Data Entering**: `StructuredQuery` object.
* **Data Leaving**: `RetrievalResult` object containing `list[UnifiedDocument]` and `RetrievalStats`.
* **Concepts to Learn**: `asyncio.gather()`, API error boundaries, document deduplication strategies.

---

### `backend/agents/ranking/agent.py` (Agent 3 — Evidence Ranking Agent)
* **Purpose**: Calculates composite **Evidence Quality Score (EQS)** for every retrieved document and ranks them descending.
* **Key Classes / Functions**: `EvidenceRankingAgent.process()`, `_batch_embed_documents()`, `_batch_classify_study_types()`, `_cosine_similarity()`.
* **Who calls it**: `AgentPipeline`.
* **What it calls**: `GeminiService.get_query_embedding()`, `GeminiService.get_embedding()`, `GeminiService.classify_study_type()`.
* **Data Entering**: `list[UnifiedDocument]`, `StructuredQuery`.
* **Data Leaving**: `list[RankedDocument]` with `eqs_score` and `eqs_components`.
* **Concepts to Learn**: Vector similarity math, logarithmic normalization, exponential recency decay, batching API calls.

---

### `backend/agents/contradiction/agent.py` (Agent 4 — Contradiction Detection Agent)
* **Purpose**: Extracts key outcome claim sentences, groups them by shared entity, compares cross-document claim pairs using NLI, and computes `ContraScore`.
* **Key Classes / Functions**: `ContradictionDetectionAgent.process()`, `_extract_claims()`, `_group_by_entity()`, `_compare_claims()`, `_generate_explanation()`.
* **Who calls it**: `AgentPipeline`.
* **What it calls**: `GeminiService.nli_inference()`, `GeminiService.generate_text()`.
* **Data Entering**: `list[RankedDocument]`.
* **Data Leaving**: `ContradictionReport` containing `list[ContradictionPair]`.
* **Concepts to Learn**: Natural Language Inference, Jaccard topic overlap, claim sentence splitting heuristics.

---

### `backend/agents/summarisation/agent.py` (Agent 5 — Summarisation Agent)
* **Purpose**: Synthesizes top-ranked evidence and contradiction alerts into a 17-section drug repurposing research report anchored to the primary molecule.
* **Key Classes / Functions**: `SummarisationAgent.process()`, `_parse_result()`, `_fallback_summary()`.
* **Who calls it**: `AgentPipeline`.
* **What it calls**: `GeminiService.generate_json()`.
* **Data Entering**: `list[RankedDocument]`, `ContradictionReport`, `StructuredQuery`.
* **Data Leaving**: `EvidenceSummary` object (17 sections).
* **Concepts to Learn**: Multi-document summarization, structured JSON output generation, citation anchoring.

---

### `backend/agents/response/agent.py` (Agent 6 — Response Generation Agent)
* **Purpose**: Compiles all outputs into final `QueryResponse`, formats UI evidence cards, contradiction alerts, generates BibTeX/CSV, and validates report before PDF export.
* **Key Classes / Functions**: `ResponseGenerationAgent.process()`, `validate_report_for_export()`, `_build_evidence_cards()`, `_generate_bibtex()`.
* **Who calls it**: `AgentPipeline`.
* **What it calls**: `GeminiService.generate_json()`.
* **Data Entering**: Outputs from Agents 1 through 5.
* **Data Leaving**: Final `QueryResponse` returned to FastAPI route.
* **Concepts to Learn**: Pre-export report validation, formatting bibliographic citations (BibTeX), CSV string generation.

---

## 3. Backend Services & Routes

### `backend/services/gemini_service.py`
* **Purpose**: Unified LLM provider wrapper managing calls to Gemini SDK (`google.generativeai`) and Groq REST API (`httpx`), with automatic fallback and vector embeddings.
* **Key Classes / Functions**: `GeminiService`, `generate_json()`, `generate_text()`, `get_embedding()`, `nli_inference()`, `_hash_vector()`.
* **Who calls it**: All 6 agents, pipeline, routes.
* **What it calls**: `google.generativeai`, `httpx.AsyncClient`.
* **Concepts to Learn**: Provider abstraction, concurrency rate limiting with `asyncio.Semaphore(5)`, deterministic fallback vector generation.

---

### `backend/services/session_service.py`
* **Purpose**: SQLite persistence layer managing multi-turn chat sessions and conversation history.
* **Key Classes / Functions**: `SessionService`, `init_db()`, `create_session()`, `get_session()`, `add_message()`, `list_sessions()`.
* **Who calls it**: `backend/main.py`, `backend/routes/query.py`.
* **What it calls**: `aiosqlite.connect()`.
* **Concepts to Learn**: Async SQLite interactions, JSON column serialization, session sliding window history (keeping last 10 messages).

---

### `backend/services/cache_service.py`
* **Purpose**: SQLite-backed response cache storing MD5-hashed keys for external API calls and LLM outputs with TTL expiry.
* **Key Classes / Functions**: `CacheService`, `generate_key()`, `get()`, `set()`.
* **Who calls it**: API connectors (optional/utility).
* **What it calls**: `aiosqlite.connect()`, `hashlib.md5()`.
* **Concepts to Learn**: Time-To-Live (TTL) cache invalidation, key hashing.

---

### `backend/routes/query.py`
* **Purpose**: FastAPI route controller exposing endpoints for research query execution and session management.
* **Key Endpoints**:
  - `POST /api/v1/query`: Runs 6-agent pipeline via `AgentPipeline`.
  - `POST /api/v1/sessions`: Creates session.
  - `GET /api/v1/sessions/{session_id}`: Retrieves session history.
  - `GET /api/v1/health`: Returns API health status.
* **Who calls it**: External HTTP clients (Flutter `PharmalyxApiService`).
* **What it calls**: `AgentPipeline.run()`, `SessionService`.

---

### `backend/routes/export.py`
* **Purpose**: FastAPI route controller handling report pre-validation, CSV streaming downloads, and BibTeX file downloads.
* **Key Endpoints**:
  - `POST /api/v1/export/validate`: Pre-PDF validation check.
  - `POST /api/v1/export/csv`: Returns `text/csv` stream.
  - `POST /api/v1/export/bibtex`: Returns `application/x-bibtex` payload.

---

### `backend/tests/test_api.py`
* **Purpose**: Comprehensive Pytest unit and integration test suite.
* **Key Functions**: `test_root_endpoint()`, `test_health_endpoint()`, `test_session_lifecycle()`, `test_report_validation_endpoint()`, `test_dynamic_molecule_grounding_fallback_parsing()`, `test_full_pipeline_montelukast_query()`.
* **Concepts to Learn**: FastIn-memory API testing via Starlette `TestClient`.

---

## 4. Frontend (Flutter / Dart) Architecture

### `lib/main.dart`
* **Purpose**: Flutter application entry point. Loads `.env`, initializes `AppState` with `MultiProvider`, sets custom scroll behaviors, and configures MaterialApp routes.
* **Key Widgets**: `PharmalyxApp`, `main()`.

---

### `lib/services/pharmalyx_api_service.dart`
* **Purpose**: HTTP networking client sending JSON requests to FastAPI backend on `/api/v1/query`.
* **Key Classes / Functions**: `PharmalyxApiService.submitQuery()`, `checkHealth()`.
* **Who calls it**: `lib/providers/app_state.dart`.

---

### `lib/models/research_models.dart`
* **Purpose**: Strongly typed Dart model classes matching backend JSON schemas (`PharmalyxQueryResponse`, `PharmalyxEvidenceCard`, `PharmalyxContradictionAlert`, `KeyFinding`, `EQSComponents`).
* **Who calls it**: `PharmalyxApiService`, `AppState`, Flutter UI screens.

---

### `lib/providers/app_state.dart`
* **Purpose**: Central state management provider using `ChangeNotifier`. Manages chat history, active query state, backend response state, and tab indices.
* **Key Methods**: `submitResearchQuery()`, `clearResearchChat()`, `startInvestigation()`.

---

### `lib/screens/research_chat_screen.dart`
* **Purpose**: Primary interactive chat screen allowing researchers to input queries, view streaming response cards, evidence badges, and contradiction alerts.

---

### `lib/screens/evidence_results_screen.dart`
* **Purpose**: Displays interactive list of retrieved evidence cards, showing EQS scores, component breakdown, study design types, and PubMed/DOIs links.

---

### `lib/screens/contradiction_detail_screen.dart`
* **Purpose**: Dedicated screen rendering side-by-side conflicting scientific claim pairs, NLI confidence meters, and PhD explanations.

---

### `lib/screens/report_preview_screen.dart`
* **Purpose**: Renders the complete 17-section Markdown repurposing report with export buttons for CSV, BibTeX, and PDF.
