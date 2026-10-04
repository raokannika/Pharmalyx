# PHASE 6 — BACKEND FUNDAMENTALS DEMONSTRATED

This document explains the core backend concepts implemented in this project, connecting general theory directly to file paths in the codebase.

---

## 1. Python Object-Oriented Programming (OOP) & Design Patterns

### Theoretical Concept
Object-Oriented Programming (OOP) structures code into modular **Classes** containing state (attributes) and behavior (methods). Key principles include Encapsulation, Abstraction, and Polymorphism.

### How It Appears in This Project
Every agent and service in the backend is designed as an encapsulated class:
* `AgentPipeline` (`backend/orchestrator/pipeline.py`) acts as the **Orchestrator / Facade Pattern**, encapsulating the complexity of 6 sub-agents behind a single `.run()` interface.
* `QueryUnderstandingAgent`, `EvidenceRankingAgent`, `ContradictionDetectionAgent` each encapsulate specialized logic and take `GeminiService` as an injected dependency in `__init__(self, gemini: GeminiService)`.
* `PubMedConnector`, `ClinicalTrialsConnector`, `DrugBankConnector` implement the **Connector / Strategy Pattern** for external data retrieval.

---

## 2. Strong Typing & Pydantic Validation

### Theoretical Concept
Python is dynamically typed by default. Type hints (`str`, `int`, `list[dict]`) combined with Pydantic enable compile-time type checking and runtime data validation.

### How It Appears in This Project
In `backend/models/schemas.py`:
```python
class MoleculeGrounding(BaseModel):
    primary_molecule: str = "Unspecified Molecule"
    molecule_identified: bool = False
    target_indication: str = "Unspecified Indication"
    user_intent: IntentType = IntentType.DRUG_REPURPOSING
```
Pydantic automatically coerces input data, validates enum values against `IntentType`, sets default values, and dumps models to Python dicts (`model_dump()`) or JSON strings (`model_dump_json()`).

---

## 3. Asynchronous Programming (`async` / `await`)

### Theoretical Concept
Asynchronous programming allows an application to handle multiple I/O operations (network requests, database reads/writes) concurrently on a single thread without blocking execution.

### How It Appears in This Project
In `backend/agents/retrieval/agent.py`:
```python
results = await asyncio.gather(
    self._fetch_pubmed_safe(sq, stats),
    self._fetch_clinical_trials_safe(sq, stats),
    self._fetch_drugbank_safe(sq, stats),
    return_exceptions=True,
)
```
Instead of sequentially querying PubMed (e.g. 2s), ClinicalTrials (1.5s), and DrugBank (1s) taking 4.5 seconds total, `asyncio.gather()` launches all three HTTP requests concurrently, returning in ~2.0 seconds.

In `backend/services/gemini_service.py`:
```python
self._semaphore = asyncio.Semaphore(5)
```
`asyncio.Semaphore(5)` limits the max number of concurrent outgoing LLM requests to 5 to avoid hitting API rate limits.

---

## 4. FastAPI Routing & Lifespan Management

### Theoretical Concept
FastAPI uses Starlette for routing and Uvicorn for ASGI server execution. Lifespan context managers handle application startup (e.g., initializing DB connections) and shutdown (closing connection pools).

### How It Appears in This Project
In `backend/main.py`:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Pharmalyx Backend Service...")
    session_service = SessionService()
    await session_service.init_db()
    yield
    logger.info("Shutting down Pharmalyx Backend Service...")
```
And route mounting via `APIRouter`:
```python
app.include_router(query_router) # /api/v1/query, /api/v1/sessions
app.include_router(export_router) # /api/v1/export/validate, csv, bibtex
```

---

## 5. Dependency Injection

### Theoretical Concept
Dependency Injection (DI) is a software design pattern where an object receives its dependent services from an outside provider rather than instantiating them internally.

### How It Appears in This Project
In `backend/routes/query.py`:
```python
def get_services():
    global gemini_service, session_service, pipeline
    if gemini_service is None:
        gemini_service = GeminiService()
        session_service = SessionService()
        pipeline = AgentPipeline(gemini_service)
    return pipeline, session_service

@router.post("/query", response_model=QueryResponse)
async def execute_query(
    request: QueryRequest,
    services=Depends(get_services),
):
    pipe, sessions = services
    response = await pipe.run(request)
```
FastAPI's `Depends(get_services)` automatically injects the singleton `AgentPipeline` and `SessionService` instances into the route handler.

---

## 6. Fault Tolerance & Resiliency with Tenacity

### Theoretical Concept
External Web APIs and LLM services suffer from intermittent network glitches, rate-limit 429 status codes, and transient timeouts. Exponential backoff retries retry failed requests with exponentially increasing wait times (2s, 4s, 8s).

### How It Appears in This Project
In `backend/agents/retrieval/connectors/pubmed.py`:
```python
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def search(self, query: str, ...):
```
If NCBI Entrez returns a transient HTTP 503 or network socket error, `tenacity` automatically retries the function up to 3 times before re-raising the exception.

---

## 7. SQLite Async Database Operations & Caching

### Theoretical Concept
Accessing disk-based relational databases synchronously can block the async event loop. Using `aiosqlite` allows non-blocking SQL queries.

### How It Appears in This Project
In `backend/services/session_service.py`:
```python
async with aiosqlite.connect(self._db_path) as db:
    await db.execute(
        "UPDATE sessions SET conversation_history = ?, updated_at = ? WHERE session_id = ?",
        (json.dumps([m.model_dump() for m in session.conversation_history]), session.updated_at, session_id),
    )
    await db.commit()
```
And sliding window session history retention:
```python
if len(session.conversation_history) > 10:
    session.conversation_history = session.conversation_history[-10:]
```
Only the last 10 turns are retained in active session memory to prevent prompt token bloat.

---

## 8. Middleware & CORS Configuration

### Theoretical Concept
Cross-Origin Resource Sharing (CORS) dictates which frontend origins are permitted to make HTTP requests to the backend server.

### How It Appears in This Project
In `backend/main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```
Allows cross-origin requests from Flutter Web running on port 3000/5000 to FastAPI running on port 8000.
