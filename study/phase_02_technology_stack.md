# PHASE 2 — TECHNOLOGY STACK ANALYSIS

This document breaks down every technology used in the actual codebase, detailing its purpose, exact code locations, educational takeaways, interview questions, and README vs. reality discrepancies.

---

## README vs. Codebase Discrepancies

> [!IMPORTANT]
> **Key Discrepancies Discovered in Code Inspection:**
> 1. **Project Naming Mismatch**: The README and repository root refer to the project as **Pharmalyx**, but the backend python code docstrings, loggers (`pharmalyx.main`), API title (`Pharmalyx API`), database name (`pharmalyx.db`), and Flutter API service (`PharmalyxApiService`) are all branded as **Pharmalyx**.
> 2. **IQVIA, EXIM & Patent Databases**: The README claims integration with live IQVIA commercial databases, EXIM trade registries, and patent search APIs. Inspection of `backend/agents/retrieval/agent.py` and `lib/config/agents.dart` reveals that:
>    - Live connectors only exist for **PubMed (NCBI Entrez)** and **ClinicalTrials.gov v2 API**.
>    - **DrugBank** connector exists in code (`backend/agents/retrieval/connectors/drugbank.py`) but defaults to disabled/unavailable unless a paid API key is supplied.
>    - IQVIA, EXIM trade trends, and Patent searches are either simulated by prompt-driven LLM output or handled in legacy Flutter fallback config.
> 3. **Dual Agent Systems**: The repository contains TWO distinct pipeline architectures:
>    - **FastAPI 6-Agent Pipeline** (`backend/orchestrator/pipeline.py`): The main production 6-agent backend (QUA, RA, ERA, CDA, SA, RGA).
>    - **Legacy Flutter-side Gemini Pipeline** (`lib/providers/app_state.dart` method `startInvestigation` & `lib/config/agents.dart`): Direct client-side calls from Dart to Google AI Studio API for 7 agents (`iqvia_insights`, `exim_trends`, `patent_landscape`, etc.).

---

## 24 Core Technologies Investigated

### 1. Python (v3.10+)
* **What is it?**: A high-level, interpreted programming language known for clean syntax, dynamic typing, and standard AI/ML ecosystem support.
* **Why is it used here?**: Serves as the core language for the backend REST API, 6-agent orchestrator, vector mathematics (`numpy`), and LLM API integrations.
* **Where is it used?**: All files inside `backend/`.
* **What problem does it solve?**: Provides an ecosystem for async network requests (`httpx`), data validation (`pydantic`), and mathematical array processing (`numpy`).
* **What to learn**: Type hints (`str | None`, `list[dict]`), `asyncio`, decorators, class structure, module imports.
* **Interview Question**: *Why use Python for an AI agent backend over Node.js or Java?* (Answer: Ecosystem maturity for LLM SDKs, numerical libraries like NumPy, and clear readable async execution flow).

---

### 2. FastAPI
* **What is it?**: A modern, high-performance web framework for building REST APIs with Python based on standard Python type hints and ASGI (Asynchronous Server Gateway Interface).
* **Why is it used here?**: Routes incoming Flutter HTTP requests to the 6-agent pipeline with automatic request parsing, data validation, and interactive OpenAPI documentation (`/docs`).
* **Where is it used?**: `backend/main.py`, `backend/routes/query.py`, `backend/routes/export.py`.
* **What problem does it solve?**: Eliminates boilerplate routing code, automatically validates incoming JSON against Pydantic models, and handles concurrent HTTP requests cleanly via async ASGI.
* **What to learn**: `@app.get` / `@app.post`, `APIRouter`, `HTTPException`, `Depends()` dependency injection, `lifespan` context manager.
* **Interview Question**: *How does FastAPI achieve high performance compared to Flask or Django?* (Answer: Built on Starlette and Pydantic, using `uvicorn` ASGI server to run non-blocking `async/await` request handlers).

---

### 3. Flutter
* **What is it?**: Google’s open-source UI software development kit for building cross-platform natively compiled applications for mobile, web, and desktop from a single codebase.
* **Why is it used here?**: Powers the entire frontend user interface of Pharmalyx / Pharmalyx across web and desktop displays.
* **Where is it used?**: `lib/main.dart`, `lib/screens/`, `lib/theme/`.
* **What problem does it solve?**: Avoids building separate codebases for iOS, Android, and Web by compiling Dart code directly into high-performance native UI widgets.
* **What to learn**: Widget tree, `StatelessWidget`, `StatefulWidget`, `BuildContext`, layout widgets (`Column`, `Row`, `ListView`), theme configuration.
* **Interview Question**: *How does Flutter render UI compared to React Native?* (Answer: React Native bridges to native OS controls; Flutter paints every pixel directly onto a Skia/Impeller canvas).

---

### 4. Dart
* **What is it?**: A client-optimized, object-oriented, strongly typed programming language developed by Google used to write Flutter applications.
* **Why is it used here?**: The required programming language for writing Flutter UI screens, providers, and HTTP services.
* **Where is it used?**: All files with `.dart` extension inside `lib/`.
* **What problem does it solve?**: Combines fast Ahead-Of-Time (AOT) compilation for production binaries with Just-In-Time (JIT) sub-second Hot Reload during development.
* **What to learn**: `async`/`await`, `Future`, null safety (`String?`), factory constructors (`fromJson`), `ChangeNotifier`.
* **Interview Question**: *What is null safety in Dart and why is it useful?* (Answer: Sound null safety prevents runtime `NullPointerExceptions` at compile time by distinguishing nullable types `T?` from non-nullable types `T`).

---

### 5. SQLite
* **What is it?**: A self-contained, serverless, zero-configuration SQL database engine.
* **Why is it used here?**: Stores multi-turn conversation sessions (`sessions` table) and caches external API/LLM responses (`api_cache` table) locally.
* **Where is it used?**: `backend/services/session_service.py`, `backend/services/cache_service.py`, stored at `backend/data/pharmalyx.db`.
* **What problem does it solve?**: Prevents losing session history on backend restarts and prevents expensive/duplicate external API requests to PubMed or Gemini.
* **What to learn**: Tables, Primary Keys, `CREATE TABLE IF NOT EXISTS`, SQL `INSERT OR REPLACE`, JSON storage in TEXT columns.
* **Interview Question**: *Why choose SQLite over PostgreSQL for this project?* (Answer: Zero-infrastructure local database embedded in the application process, ideal for prototyping, single-node deployments, and fast local caching).

---

### 6. Pydantic
* **What is it?**: A data validation and settings management library for Python using Python type annotations.
* **Why is it used here?**: Defines strict data contracts for all 6 pipeline agents, API request bodies (`QueryRequest`), final responses (`QueryResponse`), and configuration management (`BaseSettings`).
* **Where is it used?**: `backend/config.py`, `backend/models/schemas.py`.
* **What problem does it solve?**: Ensures LLM JSON outputs and incoming web requests conform strictly to expected fields and types, throwing explicit validation errors instead of silent data corruption.
* **What to learn**: `BaseModel`, `Field(default_factory=...)`, `model_dump()`, `BaseSettings`, `Enum` field validation.
* **Interview Question**: *What happens if an LLM returns a missing field in a Pydantic model?* (Answer: Pydantic raises a `ValidationError` unless default values or optional types are declared).

---

### 7. REST APIs
* **What is it?**: Representational State Transfer — an architectural style for designing networked applications over HTTP using standard endpoints and HTTP verbs.
* **Why is it used here?**: Allows the Flutter frontend to trigger research queries and fetch session data from the FastAPI backend.
* **Where is it used?**: `backend/routes/query.py`, `backend/routes/export.py`, `lib/services/pharmalyx_api_service.dart`.
* **What problem does it solve?**: Decouples the frontend mobile/web client from the backend Python agent execution logic, allowing independent deployments.
* **What to learn**: Endpoints, Resource naming (`/api/v1/query`, `/api/v1/sessions`), request/response headers, status codes.
* **Interview Question**: *What makes an API RESTful?* (Answer: Statelessness, client-server separation, uniform interface using HTTP methods, resource-based URL paths).

---

### 8. HTTP
* **What is it?**: Hypertext Transfer Protocol — the fundamental protocol for transferring data across the Web.
* **Why is it used here?**: Used for Flutter-to-FastAPI communication and FastAPI-to-PubMed/Groq/ClinicalTrials API communication.
* **Where is it used?**: `backend/agents/retrieval/connectors/*.py`, `lib/services/pharmalyx_api_service.dart`.
* **What problem does it solve?**: Provides standardized request-response networking over TCP/IP sockets.
* **What to learn**: HTTP headers (`Content-Type`, `Authorization`), body, URL parameters, status codes.
* **Interview Question**: *What is the difference between GET and POST requests?* (Answer: GET retrieves data without side-effects, passing parameters in the URL query string; POST submits payload data in the request body).

---

### 9. JSON
* **What is it?**: JavaScript Object Notation — a lightweight human-readable data-interchange text format.
* **Why is it used here?**: Universal payload structure for all HTTP requests, responses, LLM structured outputs, and database serialization.
* **Where is it used?**: Every file communicating across modules or APIs.
* **What problem does it solve?**: Allows different programming languages (Python and Dart) to seamlessly exchange complex nested data structures.
* **What to learn**: Objects, Arrays, key-value pairs, `json.loads()`, `json.dumps()` in Python, `jsonDecode()`, `jsonEncode()` in Dart.
* **Interview Question**: *How do you handle invalid JSON returned by an LLM?* (Answer: Use defensive parsing like `_parse_json_string` regex trimming codeblocks and try-except fallbacks).

---

### 10. Gemini (Google AI)
* **What is it?**: Google’s multimodal generative AI model family (`gemini-2.5-flash`, `text-embedding-004`).
* **Why is it used here?**: Primary LLM used for Query Understanding (Agent 1), NLI inference (Agent 4), Summarisation (Agent 5), Response Generation (Agent 6), and vector embeddings.
* **Where is it used?**: `backend/services/gemini_service.py`, `backend/config.py`.
* **What problem does it solve?**: High-speed, high-reasoning scientific text generation and structured JSON production.
* **What to learn**: `google.generativeai` SDK, `GenerativeModel`, `GenerationConfig(response_mime_type="application/json")`, `embed_content`.
* **Interview Question**: *How do you enforce JSON output in Gemini?* (Answer: Set `response_mime_type="application/json"` in `GenerationConfig` and provide a strict JSON schema in the system prompt).

---

### 11. Groq
* **What is it?**: An AI hardware and cloud platform utilizing LPUs (Language Processing Units) to achieve extremely fast LLM inference speeds.
* **Why is it used here?**: Serves as a high-speed secondary/fallback LLM provider running `llama-3.3-70b-versatile`.
* **Where is it used?**: `backend/services/gemini_service.py` (`_generate_json_groq`), `backend/config.py`.
* **What problem does it solve?**: Prevents system outage if Google Gemini experiences rate-limiting or downtime.
* **What to learn**: OpenAI-compatible REST endpoints (`/chat/completions`), Bearer token authentication, fallback logic.
* **Interview Question**: *Why implement dual LLM providers (Gemini + Groq)?* (Answer: Provider redundancy, avoiding single point of failure, and optimizing latency vs cost).

---

### 12. LLMs (Large Language Models)
* **What is it?**: Deep learning models trained on vast text corpora to understand, process, and generate natural language.
* **Why is it used here?**: Synthesizes biomedical literature, extracts scientific entities, assesses repurposing viability, and drafts structured reports.
* **Where is it used?**: All 6 agents via `GeminiService`.
* **What problem does it solve?**: Converts unstructured biomedical text into structured scientific insights.
* **What to learn**: Tokenization, context windows, temperature, system prompts, latency trade-offs.
* **Interview Question**: *What is temperature in LLM generation?* (Answer: A parameter controlling randomness; lower values like `0.1` produce deterministic/factual output, higher values increase creativity).

---

### 13. Prompt Engineering
* **What is it?**: The practice of structuring and phrasing instructions given to LLMs to maximize accuracy and obtain desired formatting.
* **Why is it used here?**: Every agent uses specialized, multi-rule system prompts specifying Molecule Grounding, output JSON schemas, and citation formats.
* **Where is it used?**: `QUA_SYSTEM_PROMPT` (`backend/agents/qua/agent.py`), `CDA_EXPLANATION_PROMPT` (`backend/agents/contradiction/agent.py`), `SA_REPURPOSING_PROMPT`, `RGA_SYSTEM_PROMPT`.
* **What problem does it solve?**: Prevents LLMs from outputting conversational filler, markdown formatting errors, or hallucinating off-topic molecules.
* **What to learn**: System vs user roles, schema injection, negative constraints ("DO NOT INVENT..."), few-shot prompting.
* **Interview Question**: *What is Molecule Grounding in your prompt engineering strategy?* (Answer: Explicitly injecting primary drug molecule anchors into every prompt to prevent the model from drifting into generic answers).

---

### 14. NLP (Natural Language Processing)
* **What is it?**: The subfield of AI focused on enabling computers to understand, parse, and manipulate human language.
* **Why is it used here?**: Sentence splitting, named entity recognition (NER), and claim extraction from PubMed abstracts.
* **Where is it used?**: `backend/agents/contradiction/agent.py` (`_sentence_split`, `_extract_claims`, `_extract_simple_entities`).
* **What problem does it solve?**: Breaks raw medical abstract text down into discrete claim sentences containing pharmaceutical entities.
* **What to learn**: Sentence boundary detection, tokenization, keyword matching, entity recognition heuristics.
* **Interview Question**: *How are claim sentences extracted in Agent 4?* (Answer: Splitting abstracts by punctuation, matching outcome keywords like `significantly reduced` or `p<0.05`, and validating entity presence).

---

### 15. NLI (Natural Language Inference)
* **What is it?**: An NLP task that determines whether a *hypothesis* statement is entailed by, neutral to, or contradicts a *premise* statement.
* **Why is it used here?**: Core technology behind **Agent 4 (Contradiction Detection Agent)** to compare scientific claims pairwise and output $P(\text{Contradiction})$.
* **Where is it used?**: `backend/agents/contradiction/agent.py`, `backend/services/gemini_service.py` (`nli_inference`).
* **What problem does it solve?**: Mathematically identifies opposing scientific findings across different clinical trials or studies.
* **What to learn**: Premise/Hypothesis pairs, Entailment vs Neutral vs Contradiction classification, probability distribution.
* **Interview Question**: *How does NLI differ from basic sentiment analysis?* (Answer: Sentiment analysis checks positive/negative mood; NLI evaluates semantic truth relationship between two logical assertions).

---

### 16. Semantic Similarity
* **What is it?**: A metric measuring how close two text passages are in underlying meaning, regardless of exact keyword overlap.
* **Why is it used here?**: Used in **Agent 3 (Evidence Ranking Agent)** to score document relevance against the user's research query.
* **Where is it used?**: `backend/agents/ranking/agent.py` (`_cosine_similarity`).
* **What problem does it solve?**: Ranks papers highly even if they use synonyms (e.g., matching "asthma" with "bronchospasm").
* **What to learn**: Vector dot products, cosine distance, semantic vs lexical search (BM25 vs embeddings).
* **Interview Question**: *Why measure semantic similarity in evidence ranking?* (Answer: To capture conceptual alignment between query intent and publication abstracts beyond rigid keyword matching).

---

### 17. Vector Embeddings
* **What is it?**: Numerical vector representations (e.g. 768-dimensional floating point arrays) of text capture semantic meaning in high-dimensional space.
* **Why is it used here?**: Generated via `text-embedding-004` (or fallback `_hash_vector`) to compute cosine similarity between query and documents.
* **Where is it used?**: `backend/services/gemini_service.py` (`get_embedding`), `backend/agents/ranking/agent.py`.
* **What problem does it solve?**: Converts text into mathematical vectors that can be compared instantly using matrix algebra.
* **What to learn**: Embedding dimension size, vector normalization, distance metrics (Euclidean, Cosine, Inner Product).
* **Interview Question**: *What is your fallback if the embedding API fails?* (Answer: A deterministic MD5 word-hash vector normalized to 768 dimensions in `_hash_vector`).

---

### 18. PubMed API (NCBI Entrez E-Utilities)
* **What is it?**: The official REST/XML web service for searching over 36 million biomedical literature citations in PubMed.
* **Why is it used here?**: Primary external scientific data source in **Agent 2 (Retrieval Agent)**.
* **Where is it used?**: `backend/agents/retrieval/connectors/pubmed.py` (`esearch.fcgi`, `efetch.fcgi`).
* **What problem does it solve?**: Fetches real peer-reviewed scientific titles, abstracts, MeSH terms, DOIs, and publication years.
* **What to learn**: NCBI E-Utilities (`esearch` for PMIDs, `efetch` for XML abstracts), XML parsing with `ElementTree`.
* **Interview Question**: *How does the code parse PubMed abstracts?* (Answer: Uses `xml.etree.ElementTree` to parse `PubmedArticle` tags and concatenates multi-part `AbstractText` sections).

---

### 19. ClinicalTrials.gov API (v2)
* **What is it?**: The official REST API provided by the U.S. National Library of Medicine to search registered clinical study protocols.
* **Why is it used here?**: Secondary external data source in **Agent 2 (Retrieval Agent)**.
* **Where is it used?**: `backend/agents/retrieval/connectors/clinicaltrials.py` (`https://clinicaltrials.gov/api/v2/studies`).
* **What problem does it solve?**: Retrieves active/completed trial phases, NCT IDs, lead sponsors, enrollment numbers, and primary outcomes.
* **What to learn**: REST API query parameters (`query.cond`, `query.intr`), JSON payload normalization from `protocolSection`.
* **Interview Question**: *What key information is extracted from ClinicalTrials.gov?* (Answer: NCT ID, official title, phase distribution, overall status, lead sponsor, and primary outcome measures).

---

### 20. DrugBank API
* **What is it?**: A comprehensive online database containing detailed drug, drug-target, and drug-interaction data.
* **Why is it used here?**: Specialized connector for fetching official drug profiles, indications, mechanisms of action, and drug-drug interactions.
* **Where is it used?**: `backend/agents/retrieval/connectors/drugbank.py`.
* **What problem does it solve?**: Supplies structural pharmacology and contraindication facts for approved drug molecules.
* **What to learn**: Bearer token headers, graceful degradation when third-party API keys are unconfigured.
* **Interview Question**: *How does the system handle missing DrugBank API keys?* (Answer: Sets `_available = False`, logs a warning, returns an empty list, and marks `drugbank_status = SourceStatus.UNAVAILABLE` without crashing).

---

### 21. Pytest
* **What is it?**: The standard testing framework for Python, used for writing simple unit tests and complex functional integration suites.
* **Why is it used here?**: Executes the backend test suite verifying endpoints, session management, CSV/BibTeX export, and QUA molecule grounding.
* **Where is it used?**: `backend/tests/test_api.py`.
* **What problem does it solve?**: Validates code correctness automatically before deploying changes.
* **What to learn**: Test discovery, assertions, `TestClient`, `@pytest.mark.skipif`.
* **Interview Question**: *How do you test FastAPI endpoints without launching a live HTTP server?* (Answer: Use Starlette's `TestClient` built on `httpx.ASGITransport` to simulate in-memory ASGI HTTP requests).

---

### 22. Environment Variables (`.env`)
* **What is it?**: Externalized key-value configuration variables stored outside the application source code.
* **Why is it used here?**: Holds API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, `PUBMED_API_KEY`) and server flags (`USE_GEMINI`, `BACKEND_PORT`).
* **Where is it used?**: `backend/config.py` (via `python-dotenv` & `pydantic-settings`), `lib/main.dart` (via `flutter_dotenv`).
* **What problem does it solve?**: Prevents hardcoding sensitive credentials into version control (git).
* **What to learn**: `.env` format, `load_dotenv()`, `pydantic_settings.BaseSettings`, `.gitignore` rules.
* **Interview Question**: *Why load environment variables via Pydantic BaseSettings?* (Answer: Provides type casting, default values, environment override precedence, and runtime validation of required keys).

---

### 23. CORS (Cross-Origin Resource Sharing)
* **What is it?**: An HTTP-header-based browser security mechanism that allows a server to indicate any origins other than its own from which a browser should permit loading resources.
* **Why is it used here?**: Enables the Flutter web application (running on e.g. `http://localhost:3000`) to send AJAX/Fetch requests to the FastAPI backend (`http://localhost:8000`).
* **Where is it used?**: `backend/main.py` (`CORSMiddleware`).
* **What problem does it solve?**: Fixes browser `Cross-Origin Request Blocked` security exceptions during development.
* **What to learn**: `allow_origins`, `allow_credentials`, `allow_methods`, `allow_headers`, preflight `OPTIONS` requests.
* **Interview Question**: *Is setting `allow_origins=["*"]` safe for production?* (Answer: No; in production it should be restricted to specific trusted domain origins to prevent unauthorized cross-origin requests).

---

### 24. Async Programming (`async` / `await`)
* **What is it?**: A concurrent programming paradigm executing non-blocking tasks on a single event loop thread.
* **Why is it used here?**: Critical for parallel document retrieval across PubMed, ClinicalTrials.gov, and DrugBank, as well as concurrent LLM calls.
* **Where is it used?**: Throughout `backend/` (`async def`, `asyncio.gather`, `aiosqlite`, `httpx.AsyncClient`).
* **What problem does it solve?**: Prevents the backend thread from blocking while waiting for network I/O from external scientific APIs, allowing high throughput.
* **What to learn**: Event loop, `async def`, `await`, `asyncio.gather()`, `asyncio.Semaphore()`.
* **Interview Question**: *How does `asyncio.gather` speed up Agent 2 (Retrieval Agent)?* (Answer: It fires HTTP requests to PubMed, ClinicalTrials, and DrugBank concurrently, completing in the time of the single slowest request rather than the sum of all three).
