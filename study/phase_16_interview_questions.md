# PHASE 16 — PROJECT-SPECIFIC INTERVIEW QUESTIONS & ANSWERS

This document contains 60 project-specific technical interview questions categorized into Basic, Intermediate, and Advanced levels, complete with detailed answers based on the actual codebase implementation.

---

## Part 1: Basic Interview Questions (20 Questions)

### Q1: What is the core purpose of this project?
**Answer**: Pharmalyx / Pharmalyx is an AI-powered pharmaceutical research intelligence platform. It automates drug repurposing evaluations by executing a 6-agent pipeline that queries PubMed, ClinicalTrials.gov, and DrugBank, ranks literature using a composite Evidence Quality Score (EQS), detects conflicting claims via NLI, and generates a 17-section structured report.

### Q2: Which web framework is used for the backend and why?
**Answer**: FastAPI (Python) is used because it provides high-performance asynchronous ASGI execution (`uvicorn`), native Pydantic data contract validation, dependency injection, and automatic OpenAPI swagger documentation (`/docs`).

### Q3: Which framework is used for the frontend?
**Answer**: Flutter (Dart) is used to compile a cross-platform web/desktop UI from a single codebase (`lib/main.dart`).

### Q4: What database is used in this project?
**Answer**: SQLite 3, accessed asynchronously via `aiosqlite`. It stores session history in `sessions` table and API responses in `api_cache` table at `backend/data/pharmalyx.db`.

### Q5: Why use multiple AI agents instead of a single LLM call?
**Answer**: A single LLM call suffers from hallucination, context drift, static training cutoffs, and unstructured outputs. A 6-agent architecture breaks the task into specialized stages (grounding, retrieval, ranking, contradiction detection, summarization, response formatting) with typed data contracts between stages.

### Q6: What is Molecule Grounding in Agent 1 (QUA)?
**Answer**: Molecule Grounding is the process in `backend/agents/qua/agent.py` that identifies whether the query specifies an approved or experimental drug molecule (e.g. *Montelukast*). It sets `primary_molecule` and `molecule_identified = true` so downstream agents remain anchored to that drug.

### Q7: What external scientific databases does the system query?
**Answer**: PubMed (via NCBI Entrez E-Utilities API), ClinicalTrials.gov (via v2 REST API), and DrugBank (via REST API).

### Q8: How does the system handle an unconfigured DrugBank API key?
**Answer**: In `backend/agents/retrieval/connectors/drugbank.py`, if `DRUGBANK_API_KEY` is missing, it sets `_available = False`, logs a warning, and returns an empty list without throwing an exception or crashing the pipeline.

### Q9: Which LLM providers are supported in `GeminiService`?
**Answer**: Google Gemini (`gemini-2.5-flash` and `text-embedding-004`) and Groq (`llama-3.3-70b-versatile`).

### Q10: What is the entry point file for the FastAPI application?
**Answer**: `backend/main.py`.

### Q11: What is the entry point file for the Flutter application?
**Answer**: `lib/main.dart`.

### Q12: How are environment variables managed in the backend?
**Answer**: Loaded from `.env` using `python-dotenv` and validated using Pydantic's `BaseSettings` class in `backend/config.py`.

### Q13: What format is used to exchange data between Flutter and FastAPI?
**Answer**: JSON over HTTP REST requests (`POST /api/v1/query`).

### Q14: What library is used for retry logic on external API requests?
**Answer**: `tenacity`, using `@retry(stop=stop_after_attempt(3), wait=wait_exponential(...))`.

### Q15: What model library is used for data validation in Python?
**Answer**: Pydantic v2 (`BaseModel`, `Field`).

### Q16: How does the frontend manage state across UI screens?
**Answer**: Using `Provider` package (`ChangeNotifierProvider`) wrapping `AppState` in `lib/providers/app_state.dart`.

### Q17: What happens if a user submits an empty query string?
**Answer**: Flutter returns early without sending a request; if sent directly to FastAPI, `backend/routes/query.py` raises `HTTPException(status_code=400, detail="Query text cannot be empty.")`.

### Q18: What is the role of Agent 6 (Response Generation Agent)?
**Answer**: Assembles final `QueryResponse` payload, builds UI evidence cards, constructs contradiction alerts, generates BibTeX/CSV files, and performs pre-export PDF validation.

### Q19: Where are unit and integration tests located?
**Answer**: `backend/tests/test_api.py`.

### Q20: How are CORS requests configured in `main.py`?
**Answer**: Using `CORSMiddleware` with `allow_origins=["*"]`, `allow_methods=["*"]`, and `allow_headers=["*"]`.

---

## Part 2: Intermediate Interview Questions (20 Questions)

### Q21: Explain the formula for Evidence Quality Score (EQS) in Agent 3.
**Answer**: $\text{EQS}(d) = 0.35\cdot\text{Sim}(q,d) + 0.20\cdot\text{IF}(d) + 0.15\cdot\text{Rec}(d) + 0.15\cdot\text{Cite}(d) + 0.15\cdot\text{StudyType}(d)$. It combines vector cosine similarity, normalized impact factor, exponential recency decay, log-normalized citation count, and study methodology type weight.

### Q22: Why use logarithmic scaling for citation counts in EQS?
**Answer**: Citation counts follow a long-tailed distribution where a few papers have thousands of citations while most have few. Applying $\frac{\ln(1 + \text{Cite})}{\ln(1 + \text{MaxCite})}$ compresses extreme outliers, preventing legacy highly-cited papers from completely overwhelming recent high-quality trials.

### Q23: Why use exponential decay for publication recency in EQS?
**Answer**: Medical literature value decays over time. $\exp(-0.1 \times (2025 - Y_{\text{pub}}))$ applies a smooth non-linear penalty for older publications (1 year old = 0.90, 5 years old = 0.60).

### Q24: How does `asyncio.gather()` optimize Agent 2 (Retrieval Agent)?
**Answer**: It executes HTTP requests to PubMed, ClinicalTrials.gov, and DrugBank concurrently on the async event loop. The retrieval stage completes in the time of the single slowest request rather than sequential sum.

### Q25: How does Agent 4 compute `ContraScore` for contradiction detection?
**Answer**: $\text{ContraScore}(c_i, c_j) = P(\text{Contradiction} \mid \text{NLI}(c_i, c_j)) \times \text{TopicOverlap}(c_i, c_j)$. If the score exceeds $\theta = 0.72$, it is flagged as a contradiction.

### Q26: What is Jaccard Topic Overlap and why is it multiplied with NLI probability?
**Answer**: $\text{Jaccard}(c_1, c_2) = \frac{|E(c_1) \cap E(c_2)|}{|E(c_1) \cup E(c_2)|}$ measures shared pharmaceutical entities between two claim sentences. Multiplying it with NLI probability prevents false positive alerts between claims that express logical opposition but refer to completely different drug entities.

### Q27: Explain the LLM provider fallback mechanism in `GeminiService`.
**Answer**: If primary provider call (e.g. Gemini API) raises an exception, `generate_json()` catches the exception, logs a warning, and automatically reroutes the prompt to the secondary provider (Groq API running `llama-3.3-70b-versatile`).

### Q28: How does the system generate embeddings if Gemini API is offline?
**Answer**: It calls `_hash_vector()`, which computes a deterministic 768-dimensional normalized array based on MD5 word hashes, allowing vector similarity ranking in Agent 3 to continue without crashing.

### Q29: What pre-export validation checks occur in `validate_report_for_export()`?
**Answer**: It checks that `molecule_identified` is true, `target_indication` is set, `evidence_cards` list is non-empty, and `executive_summary` contains text before allowing PDF export.

### Q30: How does `SessionService` manage conversation history length?
**Answer**: It implements a sliding window retaining only the 10 most recent messages (`session.conversation_history[-10:]`) to prevent prompt token bloat in multi-turn chats.

### Q31: How does `CacheService` handle expired cache items?
**Answer**: When `get(cache_key)` is called, it compares `expires_at` timestamp with `datetime.utcnow()`. If expired, it deletes the database row and returns `None`.

### Q32: What is the purpose of `lifespan` in `backend/main.py`?
**Answer**: An `asynccontextmanager` handling startup tasks (initializing SQLite database schema via `SessionService().init_db()`) and shutdown cleanup tasks.

### Q33: How does FastAPI dependency injection work in `routes/query.py`?
**Answer**: `services=Depends(get_services)` lazily instantiates and provides singleton instances of `AgentPipeline` and `SessionService` to route handlers.

### Q34: What is the purpose of `NoGlowScrollBehavior` in `lib/main.dart`?
**Answer**: A custom Flutter `ScrollBehavior` that removes the default Android overscroll glow visual effect across all scrollable screens.

### Q35: How does `PharmalyxApiService` handle server timeouts?
**Answer**: It attaches `.timeout(const Duration(seconds: 90))` to the HTTP POST request. If the backend fails to respond within 90s, it throws a Dart `TimeoutException`.

### Q36: Explain how BibTeX export is generated in Agent 6.
**Answer**: `_generate_bibtex()` iterates through ranked documents with PMIDs/DOIs and formats strings into standard BibTeX `@article{key, title=..., author=..., journal=..., year=...}` entries.

### Q37: How does Agent 2 deduplicate retrieved documents?
**Answer**: `_deduplicate()` maintains `seen_ids` (PMID, NCT ID, DrugBank ID) and normalized `seen_titles` sets, filtering out duplicate document entries.

### Q38: What study methodology types are assigned highest weight in Agent 3?
**Answer**: Meta-Analyses ($1.0$), Systematic Reviews ($0.9$), and Randomized Controlled Trials ($0.8$).

### Q39: What is the purpose of `PROJECT_FILE_MAP.md`?
**Answer**: Serves as a repository map listing all directories, files, and architectural relationships across the workspace.

### Q40: How does `TestClient` in `test_api.py` test FastAPI routes?
**Answer**: It uses Starlette's `TestClient` built on `httpx.ASGITransport` to execute in-memory HTTP requests against the FastAPI app without needing a running server process.

---

## Part 3: Advanced Interview Questions (20 Questions)

### Q41: Critique the current CORS implementation in `main.py`.
**Answer**: Setting `allow_origins=["*"]` allows any web origin to make cross-origin requests to the backend. In production, this allows malicious sites to trigger pipeline calls or exfiltrate session data. It should be restricted to trusted frontend domain origins.

### Q42: What security risks exist regarding prompt injection in this architecture?
**Answer**: `raw_query` is injected directly into system prompt strings without escaping. An attacker could craft a prompt injection string to bypass instructions. Remediation involves wrapping user input in boundary tags `<user_query>...</user_query>` and instructing the model to treat content strictly as data.

### Q43: How would you scale the database architecture beyond single-file SQLite?
**Answer**: Replace SQLite with PostgreSQL managed by `SQLAlchemy` (async extension) or `Tortoise-ORM`, use Connection Pooling (`pgBouncer`), and move API response caching to Redis with native key TTL expiration.

### Q44: What are the performance bottlenecks in Agent 3 (ERA) vector ranking?
**Answer**: Generating embeddings sequentially for dozens of documents via external HTTP calls introduces latency. Optimizations include batching embedding requests, generating embeddings locally using `ONNX` / `SentenceTransformers`, or indexing documents in a vector database like FAISS or Qdrant.

### Q45: How would you improve the entity extraction logic in Agent 4 (CDA)?
**Answer**: Current regex capitalized-word heuristic (`_extract_simple_entities`) misses lower-case drugs and multi-word terms. It should be replaced with spaCy's `en_ner_bc5cdr_md` or SciSpacy biomedical NER models.

### Q46: How would you implement rate limiting on the `/api/v1/query` endpoint?
**Answer**: Use `slowapi` library (built on `limits`) or Redis token-bucket rate limiting middleware, capping IP addresses to e.g. 10 query requests per minute (`@limiter.limit("10/minute")`).

### Q47: Explain the difference between the FastAPI pipeline and the legacy Flutter Gemini implementation in `AppState`.
**Answer**: FastAPI pipeline is a 6-agent backend orchestrator using Pydantic contracts and multi-source API connectors. Legacy Flutter implementation (`startInvestigation` in `app_state.dart`) calls Google AI Studio directly from client-side Dart for 7 simulated agents (`iqvia_insights`, etc.).

### Q48: How does `aiosqlite` prevent blocking the ASGI event loop?
**Answer**: `aiosqlite` executes synchronous SQLite C-library calls inside worker threads via `asyncio.to_thread()`, keeping the main asyncio event loop unblocked.

### Q49: What is the time complexity of the pairwise contradiction comparison in Agent 4?
**Answer**: For $M$ claims sharing an entity, total combinations are $\binom{M}{2} = \mathcal{O}(M^2)$. To prevent exponential API call growth, Agent 4 caps comparisons to the top 10 pairs per entity group ($\mathcal{O}(1)$ bound).

### Q50: How would you implement user authentication for this system?
**Answer**: Add OAuth2 with Password Bearer or JWT token authentication using FastAPI `Security(HTTPBearer())`. Include `user_id` foreign keys in `sessions` table so users can only view their own research sessions.

### Q51: Why is `response_mime_type="application/json"` crucial for Agent 1 and Agent 5?
**Answer**: It forces Gemini's decoder to constrain token generation to valid JSON syntax, preventing markdown backticks or conversational text from breaking Pydantic deserialization.

### Q52: How would you handle a scenario where PubMed API goes completely offline?
**Answer**: `_fetch_pubmed_safe` catches the connection exception, sets `stats.pubmed_status = SourceStatus.ERROR`, and returns `[]`. The pipeline continues executing using ClinicalTrials.gov and DrugBank documents without throwing a 500 error.

### Q53: What design pattern is used in `backend/orchestrator/pipeline.py`?
**Answer**: The **Pipeline Pattern** (and Facade Pattern), where data flows sequentially through discrete processing stages, with each stage accepting output from the previous stage and returning a validated contract.

### Q54: How would you add a 7th agent (e.g. Patent Intelligence Agent) to the backend pipeline?
**Answer**:
1. Create `backend/agents/patent/agent.py` implementing `PatentAgent.process()`.
2. Define Pydantic output schema in `backend/models/schemas.py`.
3. Instantiate `PatentAgent` in `AgentPipeline.__init__()`.
4. Call `self.patent.process()` in `AgentPipeline.run()` between RA and SA.

### Q55: How would you optimize memory usage during vector embedding calculations?
**Answer**: Embed document titles and abstracts in chunks, compute dot products using vectorized NumPy matrix multiplication (`np.dot(query_vec, doc_matrix.T)`), and cast float64 vectors to float32 or float16.

### Q56: Why does `SessionService` use ISO 8601 UTC timestamp strings?
**Answer**: ISO 8601 strings (`2026-08-24T13:38:02.123456`) sort lexicographically in SQL queries (`ORDER BY updated_at DESC`) without requiring unix epoch integer conversions.

### Q57: Critique the fallback vector generation in `GeminiService._hash_vector`.
**Answer**: While it prevents runtime crashes when embedding APIs fail, MD5 word hashing lacks semantic awareness (synonyms won't cluster together). It should be logged explicitly so users know semantic similarity ranking was degraded.

### Q58: How does `ReportValidationResult` assist in PDF generation?
**Answer**: It inspects response payloads before invoking PDF rendering engines, returning `is_valid: false` and a list of `missing_fields` if required report sections are empty.

### Q59: How would you deploy this application in production?
**Answer**:
- Backend: Containerize via Docker, deploy to AWS ECS or GCP Cloud Run running `uvicorn main:app --workers 4`.
- Frontend: Build Flutter Web (`flutter build web`), host static assets on AWS S3 / CloudFront CDN.
- Database: Managed PostgreSQL (AWS RDS) + ElastiCache Redis.

### Q60: If an interviewer asks: "What was your biggest technical challenge in this project and how did you solve it?" What should you answer?
**Answer**: "The biggest challenge was maintaining strict context anchoring (*Molecule Grounding*) across a multi-agent pipeline without letting downstream LLM agents hallucinate or drift into generic summaries. I solved this by designing a unified `MoleculeGrounding` Pydantic contract in Agent 1, propagating it through every pipeline stage, enforcing JSON mode constraints, and developing a composite Evidence Quality Score (EQS) formula to rank evidence objectively."
