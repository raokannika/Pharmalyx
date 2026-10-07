# Pharmalyx — Complete Development History & Technical Notes
**Master Engineering Study Guide: Phase 0 through Phase 16**

---

## 1. Document Purpose

This document serves as the master technical record and comprehensive study guide for **Pharmalyx**, an AI-powered pharmaceutical research intelligence platform. It documents the complete engineering journey from initial conception (**Phase 0**) through production readiness and deployment preparation (**Phase 16**).

This guide is designed for:
- Deep technical review and architectural analysis.
- Technical interview and placement preparation.
- Academic and project evaluation defense.
- Step-by-step understanding of design decisions, data contracts, mathematical models, algorithms, and problem resolutions.

---

## 2. Project at a Glance

- **Project Name:** Pharmalyx (AI-Powered Pharmaceutical Research Intelligence System)
- **Primary Objective:** Transform natural-language pharmaceutical queries into ranked, citation-backed, contradiction-aware drug repurposing intelligence dossiers.
- **Core Problem Addressed:** Fragmented scientific databases (PubMed, ClinicalTrials.gov, DrugBank), unweighted evidence quality, undetected clinical contradictions, and LLM hallucinations in biomedical literature review.
- **System Architecture:** Client-Server architecture combining a cross-platform **Flutter** frontend (Web, Desktop, Mobile) with a **FastAPI** ASGI backend orchestrating a 6-agent sequential pipeline with asynchronous **SQLite** persistence and response caching.
- **Six-Agent Pipeline:**
  $$\text{User Query} \longrightarrow \text{QUA} \longrightarrow \text{RA} \longrightarrow \text{ERA} \longrightarrow \text{CDA} \longrightarrow \text{SA} \longrightarrow \text{RGA} \longrightarrow \text{SQLite} \longrightarrow \text{Flutter UI \& Exports}$$
- **Key Capabilities:** Strict molecule grounding, concurrent biomedical retrieval, Evidence Quality Scoring ($\text{EQS}$), Natural Language Inference ($\text{NLI}$) contradiction detection, 17-section structured synthesis, dual LLM switching (Gemini 2.5 Flash / Groq Llama-3.3), deterministic fallback, and multi-format export (PDF, CSV, BibTeX, Markdown).
- **Completion Status:** All 16 Development Phases complete; 100% automated test pass rate across 146 tests (25 Flutter, 121 Backend); Docker containerized and Web release verified.

---

## 3. Complete Phase Roadmap

| Phase | Phase Name | Overall Concept |
| :---: | :--- | :--- |
| **Phase 0** | Project Planning, Requirements & Initial Concept | Defines the research intelligence problem, user personas, functional scope, mathematical models, and architectural strategy prior to implementation. |
| **Phase 1** | Project Scaffolding & Architecture Setup | Establishes project directory structure, Flutter UI foundation, FastAPI backend skeleton, Git configuration, and development environment. |
| **Phase 2** | Backend Foundation & API Setup | Builds the core FastAPI server, ASGI entry points, CORS configuration, routing infrastructure, and initial `/health` diagnostic endpoints. |
| **Phase 3** | Data Models & Validation Layer | Implements strict Pydantic schemas acting as data contracts between agents, covering molecule grounding, evidence records, rankings, and 17 synthesis sections. |
| **Phase 4** | Query Understanding Agent (QUA) | Develops Agent 1 to extract primary molecule, target indication, research intent, MeSH terms, and formatted PubMed query strings. |
| **Phase 5** | Retrieval Agent (RA) | Builds Agent 2 to query NCBI PubMed, ClinicalTrials.gov v2, and DrugBank, normalizing disparate records into unified evidence schemas. |
| **Phase 6** | Evidence Ranking Agent (ERA) | Implements Agent 3 to evaluate candidate evidence and compute composite Evidence Quality Scores ($\text{EQS}$) combining semantic similarity, impact factor, recency, citations, and study type. |
| **Phase 7** | Contradiction Detection Agent (CDA) | Develops Agent 4 to extract biomedical claims, perform pairwise Natural Language Inference ($\text{NLI}$), calculate $\text{ContraScore}$, and flag conflicting findings ($\theta \ge 0.72$). |
| **Phase 8** | Summarisation Agent (SA) | Implements Agent 5 to synthesize evidence across all 17 drug repurposing sections with inline academic citations mapped to verified document IDs. |
| **Phase 9** | Response Generation Agent (RGA) | Creates Agent 6 to assemble the final response payload, enforce pre-PDF export validation gates, format evidence cards, and suggest follow-up queries. |
| **Phase 10** | Multi-Agent Pipeline Orchestrator | Builds the central orchestrator coordinating sequential data flow across all 6 agents with exception handling, timing instrumentation, and execution logging. |
| **Phase 11** | AI Model Integration | Integrates Google GenAI SDK (Gemini 2.5 Flash) and Groq Cloud with prompt management, JSON parsing, citation validation, and deterministic fallbacks. |
| **Phase 12** | Database & Session Management | Implements asynchronous SQLite persistence (`aiosqlite`) for multi-turn sessions, query logging, investigation result archiving, and response caching. |
| **Phase 13** | Flutter–Backend Integration | Connects Flutter client to FastAPI via `PharmalyxApiService`, handling HTTP serialization, progress state tracking, and live results rendering. |
| **Phase 14** | Flutter UI & User Experience | Develops complete user interface including Command Center Dashboard, Results Workspace (4 tabs), Evidence Viewer, Contradiction Viewer, and Insights Library. |
| **Phase 15** | Export & Report Generation | Implements comprehensive report export across PDF, CSV, BibTeX, and Markdown with interactive preview and historical session re-export. |
| **Phase 16** | Testing, Optimization & Deployment | Performs full test suite expansion, test database isolation, concurrent retrieval optimization, production security hardening, Docker containerization, and release builds. |

---

# Phase 0 — Project Planning, Requirements & Initial Concept

## 0.1 Phase Objective
To establish the conceptual foundation, requirements baseline, mathematical formulations, and system architecture for an AI-powered pharmaceutical research intelligence platform before writing code.

## 0.2 Overall Concept
Phase 0 defines the core research problem: biomedical literature is growing too fast for manual synthesis, studies vary widely in methodological quality, and generic LLMs hallucinate citations. The concept plans a 6-agent modular pipeline that combines deterministic scientific retrieval with structured LLM reasoning.

## 0.3 Starting State
- **Existing Assets:** None. Blank repository.
- **Missing Elements:** Architecture diagrams, data schemas, mathematical formulations, frontend design, and backend specifications.

## 0.4 What Was Planned & Specified
1. **Target User Personas:** Pharmacologists, drug discovery scientists, academic researchers, clinical research analysts.
2. **Core Functional Requirements:**
   - Natural language query interface.
   - Molecule grounding (extracting drug entity, target indication, patient group).
   - Multi-source biomedical retrieval (PubMed, ClinicalTrials.gov, DrugBank).
   - Evidence quality scoring ($\text{EQS}$) combining 5 distinct scientific dimensions.
   - Pairwise claim contradiction detection ($\text{ContraScore} \ge 0.72$).
   - 17 structured drug repurposing sections.
   - Multi-format exports (PDF, CSV, BibTeX, Markdown).
3. **Architectural Decisions:** Client-server separation (Flutter frontend + FastAPI backend) to allow cross-platform UI and high-performance asynchronous Python AI processing.

## 0.5 Technologies Evaluated
- **Flutter (Dart):** Selected for cross-platform desktop/web/mobile capability with a single codebase.
- **FastAPI (Python):** Selected for native async execution, automatic OpenAPI schema generation, and deep Python AI/data ecosystem integration.
- **Pydantic:** Selected for strict data contracts between agents.
- **SQLite (`aiosqlite`):** Selected for lightweight, serverless, self-contained relational storage with zero external database dependencies.

## 0.6 Conceptual Architecture
$$\text{User Query} \longrightarrow \text{Flutter UI} \longrightarrow \text{FastAPI Gateway} \longrightarrow \text{6-Agent Pipeline} \longrightarrow \text{Scientific APIs} \longrightarrow \text{SQLite Storage} \longrightarrow \text{Reports}$$

## 0.7 Data Flow Design
1. User enters natural-language query $\rightarrow$ 2. QUA parses intent and entities $\rightarrow$ 3. RA retrieves abstracts $\rightarrow$ 4. ERA ranks evidence by EQS $\rightarrow$ 5. CDA checks claim contradictions $\rightarrow$ 6. SA synthesizes 17 sections $\rightarrow$ 7. RGA validates and formats output $\rightarrow$ 8. SQLite persists turn $\rightarrow$ 9. Flutter renders results.

## 0.8 Important Specifications
- Specification of the 17 Drug Repurposing Sections.
- Mathematical definition of Evidence Quality Score ($\text{EQS}$).
- Mathematical definition of Contradiction Score ($\text{ContraScore}$).

## 0.9 Key Architectural Modules Defined
- `QUA`: Query Understanding Agent
- `RA`: Retrieval Agent
- `ERA`: Evidence Ranking Agent
- `CDA`: Contradiction Detection Agent
- `SA`: Summarisation Agent
- `RGA`: Response Generation Agent

## 0.10 Concepts You Must Understand
- **Simple Explanation:** Planning a system where AI agents work like specialized research assistants (one understands the question, one searches the library, one checks paper quality, one spots conflicting data, one writes the report, and one formats it).
- **Technical Explanation:** A sequential multi-agent architecture with strict schema enforcement where each agent is an isolated transform step over a Pydantic state model.
- **Pharmalyx Example:** Ensuring a query like *"Can Montelukast be repurposed for asthma?"* preserves *"Montelukast"* as the anchor molecule throughout all 6 processing stages.

## 0.11 Why Was This Approach Chosen?
- **Why Multi-Agent over Monolithic LLM Prompt?** A single prompt asking an LLM to retrieve, rank, detect contradictions, and synthesize results in severe hallucination, ignored constraints, and fabricated PMIDs. Dividing the workflow into discrete agents enables independent verification, deterministic retrieval, and transparent scoring.

## 0.12 Problems / Challenges
- *Problem:* LLMs hallucinate non-existent PMIDs.
- *Cause:* Generative autoregressive models predict plausible-looking numbers rather than querying a database.
- *Solution:* Enforce deterministic retrieval through NCBI Entrez APIs first, and validate that LLM citations strictly reference retrieved IDs.
- *Result:* 100% citation traceability.

## 0.13 Testing & Verification
- Theoretical validation of EQS mathematical bounds ($0.0 \le \text{EQS} \le 1.0$) and NLI threshold modeling.

## 0.14 Result of Phase 0
- Complete system blueprint, data contract designs, and phase execution plan ready for implementation.

## 0.15 What Was NOT Yet Implemented
- No code, scripts, or project directories existed.

## 0.16 Later Evolution
- The conceptual 17 sections and mathematical models established in Phase 0 remained consistent throughout all 16 phases.

## 0.17 Interview Questions
- **Beginner:** What problem does Pharmalyx solve in pharmaceutical research? (*Key point: Automates multi-source evidence aggregation, quality ranking, contradiction detection, and structured synthesis.*)
- **Intermediate:** Why use a multi-agent sequential architecture instead of a single LLM prompt? (*Key point: Prevents hallucinations, enforces schema contracts, enables deterministic retrieval, and isolates failure domains.*)
- **Advanced:** How does Pharmalyx prevent molecule drift during multi-stage processing? (*Key point: Upfront Molecule Grounding in QUA that is passed immutably to all downstream agents.*)

## 0.18 Important Terms / Glossary
- **Molecule Grounding:** Identifying and locking the primary chemical entity and target clinical indication at query initiation.

## 0.19 Must-Know Points
1. 6-agent sequential architecture.
2. Strict separation between deterministic retrieval and generative synthesis.
3. 17 standardized repurposing sections.
4. Composite EQS quality scoring.
5. Pairwise NLI contradiction detection ($\theta = 0.72$).

## 0.20 Source Confidence
- **VERIFIED FROM PROJECT HISTORY & REPOSITORY BLUEPRINTS.**

---

# Phase 1 — Project Scaffolding & Architecture Setup

## 1.1 Phase Objective
To create the physical repository structure, configure package dependencies for both Flutter and FastAPI, establish Clean Architecture folder hierarchies, and initialize version control.

## 1.2 Overall Concept
Establishes the complete project foundation by creating the Flutter frontend structure, FastAPI backend, Clean Architecture folders, Git repository, documentation, configuration files, and development environment.

## 1.3 Starting State
- **Existing Assets:** Conceptual blueprint from Phase 0.
- **Missing Elements:** Directory trees, `pubspec.yaml`, `requirements.txt`, environment loaders, and base entry files.

## 1.4 What Was Implemented
- Created root workspace: `lib/`, `backend/`, `test/`.
- Configured Flutter `pubspec.yaml` with core dependencies (`provider`, `http`, `intl`, `flutter_markdown`, `font_awesome_flutter`, `google_fonts`, `pdf`, `flutter_dotenv`).
- Configured Python `backend/requirements.txt` with FastAPI, Uvicorn, HTTPX, Pydantic, python-dotenv, and Tenacity.
- Set up Clean Architecture folders in `backend/`: `agents/`, `models/`, `routes/`, `services/`, `orchestrator/`, `database/`, `tests/`.
- Initialized Git repository, `.gitignore`, and environment configuration templates (`.env.example`).

## 1.5 Technologies Introduced
- **Flutter SDK (Dart):** Cross-platform client UI engine.
- **FastAPI (Python 3.10+):** Modern, asynchronous Python web framework for backend endpoints.
- **Pip & Virtualenv:** Dependency and environment isolation for Python.

## 1.6 Architecture
```
Pharmalyx Workspace
├── backend/ (FastAPI Clean Architecture)
└── lib/     (Flutter Clean Architecture)
```

## 1.7 Data Flow
Initialization stage: verified package installation and development environment readiness.

## 1.8 Important Files
- [`pubspec.yaml`](file:///d:/pharmalyx_test/pubspec.yaml): Defines client dependencies and asset declarations (`.env`).
- [`backend/requirements.txt`](file:///d:/pharmalyx_test/backend/requirements.txt): Lists backend dependencies.
- [`.gitignore`](file:///d:/pharmalyx_test/.gitignore): Excludes build artifacts, virtual environments, and local credentials.

## 1.9 Important Modules
- `backend/config.py`: Initial environment variable loading infrastructure.

## 1.10 Concepts You Must Understand
- **Clean Architecture:** Separating software into layers (Domain Models, Services/Use Cases, API/Presentation, Infrastructure) so business logic does not depend on external frameworks.

## 1.11 Why Was This Approach Chosen?
- Placing Flutter and FastAPI in a single monorepo allows unified versioning, synchronized schema updates, and streamlined deployment.

## 1.12 Problems / Challenges
- *Problem:* Dart and Python environment conflicts on local developer machines.
- *Solution:* Isolated Python virtualenv (`backend/venv`) and declarative `pubspec.yaml`.
- *Result:* Clean, reproducible development builds.

## 1.13 Testing & Verification
- Verified `flutter pub get` completed with exit code 0.
- Verified `pip install -r requirements.txt` installed all dependencies without conflicts.

## 1.14 Result of Phase 1
- Full directory scaffolding created; both Flutter and Python environments initialized and ready for component development.

## 1.15 What Was NOT Yet Implemented
- No API routes, data models, AI agents, databases, or UI screens existed.

## 1.16 Later Evolution
- Package versions in `requirements.txt` were later upgraded to include `aiosqlite` and `google-genai` in Phase 11 & 12.

## 1.17 Interview Questions
- **Beginner:** What is the role of `pubspec.yaml` and `requirements.txt`? (*Key point: Package dependency and metadata management for Flutter and Python respectively.*)
- **Intermediate:** Why is Clean Architecture important in multi-agent software? (*Key point: Decouples agent business logic from web frameworks and external database drivers.*)
- **Advanced:** How does monorepo structure benefit full-stack AI development? (*Key point: Synchronized data contracts between frontend models and backend Pydantic schemas.*)

## 1.18 Important Terms / Glossary
- **Clean Architecture:** Architectural pattern promoting independent layers of concern.

## 1.19 Must-Know Points
1. Flutter for client UI; FastAPI for Python AI backend.
2. Monorepo structure with `backend/` and `lib/`.
3. Strict dependency locking via requirements files.

## 1.20 Source Confidence
- **VERIFIED FROM CODE & REPOSITORY STRUCTURE.**

---

# Phase 2 — Backend Foundation & API Setup

## 2.1 Phase Objective
To build the foundational FastAPI application, configure Uvicorn ASGI server execution, set up CORS middleware, establish routing infrastructure, and provide a `/health` endpoint.

## 2.2 Overall Concept
Builds the backend server using FastAPI. Creates the application entry point, configures the server, verifies the backend runs successfully, and implements the initial health-check endpoint. This serves as the backbone for all future API communication.

## 2.3 Starting State
- **Existing Assets:** Project scaffolding from Phase 1.
- **Missing Elements:** ASGI entry point (`backend/main.py`), settings management (`backend/config.py`), router files, and operational web server.

## 2.4 What Was Implemented
- Created `backend/main.py` with FastAPI initialization, lifespan management, and CORS middleware.
- Implemented `backend/config.py` using `pydantic_settings.BaseSettings` to load environment variables from `.env`.
- Added initial diagnostic endpoints:
  - `GET /` — API root information.
  - `GET /api/v1/health` — Service health and LLM provider availability probe.
- Created `start_backend.sh` for one-command server startup.

## 2.5 Technologies Introduced
- **FastAPI (`fastapi.FastAPI`):** Web framework with built-in OpenAPI `/docs` (Swagger UI).
- **Uvicorn (`uvicorn`):** Lightning-fast ASGI web server implementation for Python.
- **Pydantic Settings (`pydantic_settings.BaseSettings`):** Type-safe configuration management reading environment variables.
- **CORS Middleware (`fastapi.middleware.cors.CORSMiddleware`):** Cross-Origin Resource Sharing handling for browser requests.

## 2.6 Architecture
$$\text{HTTP Client} \longleftrightarrow \text{Uvicorn (Port 8000)} \longleftrightarrow \text{FastAPI App} \longleftrightarrow \text{Router (/health, /)}$$

## 2.7 Data Flow
1. Client sends `GET /api/v1/health` $\rightarrow$ 2. FastAPI matches route $\rightarrow$ 3. Inspects `settings` flags $\rightarrow$ 4. Returns JSON `{ "status": "healthy", "service": "Pharmalyx Backend API", ... }`.

## 2.8 Important Files
- [`backend/main.py`](file:///d:/pharmalyx_test/backend/main.py): Primary ASGI entry point and middleware configuration.
- [`backend/config.py`](file:///d:/pharmalyx_test/backend/config.py): BaseSettings class loading provider flags, host, port, and debug state.

## 2.9 Important Classes / Functions
- `Settings`: Pydantic settings model.
- `app = FastAPI(...)`: Central application instance.
- `health_check()`: Health probe endpoint.

## 2.10 Concepts You Must Understand
- **Simple Explanation:** Starting the web server that listens on port 8000 and responds when asked if it is alive.
- **Technical Explanation:** ASGI (Asynchronous Server Gateway Interface) event loop management handling non-blocking HTTP requests.
- **Pharmalyx Example:** The Flutter app calls `/api/v1/health` on startup to verify backend connectivity before allowing queries.

## 2.11 Why Was This Approach Chosen?
- FastAPI was chosen over Flask/Django due to native `async/await` support, high throughput with Uvicorn, and automatic request validation via Pydantic.

## 2.12 Problems / Challenges
- *Problem:* Loading `.env` reliably when executing from different working directories.
- *Solution:* Traversed parent paths in `config.py` to check both `backend/.env` and root `.env`.
- *Result:* Robust environment loading regardless of execution root.

## 2.13 Testing & Verification
- Verified server starts on `http://localhost:8000`.
- Verified `GET /api/v1/health` returns HTTP 200 with JSON payload.
- Verified interactive docs rendered at `http://localhost:8000/docs`.

## 2.14 Result of Phase 2
- Working FastAPI backend server capable of handling HTTP requests and serving automated API documentation.

## 2.15 What Was NOT Yet Implemented
- No agent logic, query endpoints, SQLite database, or frontend integration existed.

## 2.16 Later Evolution
- In Phase 16, CORS configuration was hardened to eliminate unconstrained wildcards with credentials, and `DEBUG` was configured to default to `False`.

## 2.17 Interview Questions
- **Beginner:** What is Uvicorn? (*Key point: An ASGI web server used to run asynchronous Python web applications like FastAPI.*)
- **Intermediate:** How does `pydantic_settings` load environment variables? (*Key point: Reads system environment variables and `.env` files, coercing values into strongly-typed Python attributes.*)
- **Advanced:** Explain the significance of ASGI vs WSGI in AI pipeline backends. (*Key point: ASGI handles asynchronous, non-blocking I/O concurrently, allowing multiple long-running AI/LLM requests to process simultaneously without blocking worker threads.*)

## 2.18 Important Terms / Glossary
- **ASGI:** Asynchronous Server Gateway Interface.
- **CORS:** Cross-Origin Resource Sharing security mechanism enforced by web browsers.

## 2.19 Must-Know Points
1. FastAPI app initialized in `backend/main.py`.
2. Port 8000 default.
3. `/docs` provides Swagger UI.
4. Settings managed in `backend/config.py`.

## 2.20 Source Confidence
- **VERIFIED FROM CODE.**

---

# Phase 3 — Data Models & Validation Layer

## 3.1 Phase Objective
To establish strict, type-safe Pydantic data schemas acting as immutable contracts between all 6 AI agents, backend routes, and database repositories.

## 3.2 Overall Concept
Defines all core Pydantic data models that act as contracts between every AI agent. Implements validation rules, common schemas, research response models, and unit tests to ensure data consistency throughout the system.

## 3.3 Starting State
- **Existing Assets:** FastAPI server running from Phase 2.
- **Missing Elements:** Domain data models, structured schemas, validation rules, and agent communication contracts.

## 3.4 What Was Implemented
- Created `backend/models/schemas.py` defining core data models:
  - `MoleculeGrounding`: Primary molecule, target indication, patient population, therapy area, geography, time horizon, user intent.
  - `StructuredQuery`: Output of QUA containing molecule grounding, extracted keywords, PubMed query string, and ClinicalTrials params.
  - `UnifiedDocument`: Normalized document representation for PubMed articles, ClinicalTrials studies, and DrugBank entries.
  - `RetrievalStats` & `RetrievalResult`: Source statuses, document counts, and retrieval timing.
  - `RankedDocument`: Document enriched with composite EQS score and component scores.
  - `ContradictionAlert` & `ContradictionReport`: Pairwise contradiction claims, NLI probabilities, and ContraScore.
  - `SynthesisModel`: The 17 standardized drug repurposing sections.
  - `QueryRequest` & `QueryResponse`: End-to-end API request and response contracts.
- Added field validators and boundary constraints (e.g. scores $\in [0.0, 1.0]$).

## 3.5 Technologies Introduced
- **Pydantic v2 (`pydantic.BaseModel`, `Field`, `validator`):** Data parsing, validation, and serialization library using Python type annotations.
- **Python `Enum` (`enum.Enum`):** Categorical enumerations for `IntentType`, `DocumentSource`, `SourceStatus`, and `StudyDesignType`.

## 3.6 Architecture
$$\text{QueryRequest} \longrightarrow \text{StructuredQuery} \longrightarrow \text{UnifiedDocument[]} \longrightarrow \text{RankedDocument[]} \longrightarrow \text{SynthesisModel} \longrightarrow \text{QueryResponse}$$

## 3.7 Data Flow
Pydantic schemas enforce type validation at every step: invalid payloads immediately raise `ValidationError` before reaching downstream agent logic.

## 3.8 Important Files
- [`backend/models/schemas.py`](file:///d:/pharmalyx_test/backend/models/schemas.py): Master Pydantic data contracts for the entire backend.

## 3.9 Important Classes
- `MoleculeGrounding`: Anchors the chemical entity throughout processing.
- `UnifiedDocument`: Harmonizes heterogeneous scientific data sources.
- `RankedDocument`: Encapsulates Evidence Quality Scores.
- `SynthesisModel`: Models all 17 drug repurposing sections.

## 3.10 Concepts You Must Understand
- **Simple Explanation:** Creating standard forms and rules for passing information between agents so Agent 2 always understands what Agent 1 produced.
- **Technical Explanation:** Explicit schema contracts enforcing compile-time and runtime type validation, eliminating schema drift across micro-agent boundaries.
- **Pharmalyx Example:** `RankedDocument` guarantees that every ranked study contains an `eqs_score` float between $0.0$ and $1.0$.

## 3.11 Why Was This Approach Chosen?
- Pydantic v2 was chosen because it compiles validation logic in Rust for speed, integrates natively with FastAPI, and generates standard JSON Schemas.

## 3.12 Problems / Challenges
- *Problem:* Representing scientific papers from PubMed vs ClinicalTrials.gov with differing fields (e.g. PMIDs vs NCT IDs).
- *Solution:* Created `UnifiedDocument` with optional source-specific identifiers (`pmid`, `nct_id`, `drugbank_id`) and common unified fields (`title`, `abstract`, `authors`, `publication_year`).
- *Result:* Seamless downstream processing regardless of original data source.

## 3.13 Testing & Verification
- Unit tests created in `backend/tests/test_models.py` verifying valid schemas pass and invalid values (e.g. negative citation counts or out-of-range EQS scores) raise validation errors.

## 3.14 Result of Phase 3
- Full data contract layer established; all 6 agents have type-safe inputs and outputs.

## 3.15 What Was NOT Yet Implemented
- Agent business logic, retrieval connectors, LLM integrations, and frontend models.

## 3.16 Later Evolution
- Minor schema enhancements added in Phase 15 to support metadata for BibTeX and CSV export fields.

## 3.17 Interview Questions
- **Beginner:** What is the purpose of Pydantic in FastAPI? (*Key point: Request/response serialization, type coercion, and validation against defined schemas.*)
- **Intermediate:** How does `MoleculeGrounding` prevent LLM hallucination? (*Key point: By strictly isolating extracted entities into structured attributes that downstream prompts explicitly reference.*)
- **Advanced:** Explain how `UnifiedDocument` normalizes disparate biomedical sources. (*Key point: Maps PMIDs, NCT trial numbers, and DrugBank IDs to a single unified schema while preserving source provenance.*)

## 3.18 Important Terms / Glossary
- **Data Contract:** An agreed-upon formal schema defining inputs and outputs between software modules.

## 3.19 Must-Know Points
1. `backend/models/schemas.py` defines all data structures.
2. `MoleculeGrounding` holds entity anchors.
3. `RankedDocument` holds EQS scores.
4. `SynthesisModel` defines the 17 sections.

## 3.20 Source Confidence
- **VERIFIED FROM CODE (`backend/models/schemas.py` & `backend/tests/test_models.py`).**

---

# Phase 4 — Query Understanding Agent (QUA)

## 4.1 Phase Objective
To implement **Agent 1 (Query Understanding Agent)**, responsible for analyzing raw natural-language queries, classifying intent, extracting structured molecule grounding, expanding MeSH terms, and generating targeted search strings.

## 4.2 Overall Concept
Develops the first AI agent that receives a user's natural-language pharmaceutical query and converts it into a structured format. It extracts the drug, disease, research intent, and keywords, producing a validated StructuredQuery for downstream agents.

## 4.3 Starting State
- **Existing Assets:** Data models from Phase 3.
- **Missing Elements:** Query parsing logic, intent classification, entity extraction, and search term formulation.

## 4.4 What Was Implemented
- Implemented `QueryUnderstandingAgent` in `backend/agents/qua/agent.py`.
- Rule-based and LLM-assisted entity extraction identifying:
  - `primary_molecule`: Target drug name (e.g. "Montelukast", "Metformin").
  - `target_indication`: Target disease/condition (e.g. "Pediatric Asthma", "Alzheimer's Disease").
  - `patient_population`, `therapy_area`, `geography`, `time_horizon`.
- Intent detection across 7 categories (`drug_repurposing`, `evidence_retrieval`, `drug_interaction`, `clinical_trial`, `contradiction_check`, `drug_comparison`, `general_summary`).
- MeSH (Medical Subject Headings) term expansion and generation of formatted PubMed boolean search strings (e.g. `'"Montelukast"[TIAB] AND "Asthma"[TIAB]'`).
- Fallback logic: when no molecule is identified, safely sets `"molecule_identified": false` and `"primary_molecule": "Unspecified Molecule"`.

## 4.5 Technologies Introduced
- **Biomedical NLP Pattern Matching:** Regular expressions and entity normalization dictionaries for common pharmaceutical molecules.
- **MeSH Term Expansion:** Keyword expansion mapping informal disease names to standard Medical Subject Headings.

## 4.6 Architecture
$$\text{Raw Query String} \longrightarrow \text{QUA Agent} \longrightarrow \text{Entity Extraction + Intent Classifier} \longrightarrow \text{StructuredQuery Output}$$

## 4.7 Data Flow
1. User input: *"Can Metformin treat Alzheimer's disease?"*
2. QUA extracts entity: Drug="Metformin", Condition="Alzheimer's Disease", Intent="drug_repurposing".
3. Builds PubMed query: `'"Metformin"[TIAB] AND "Alzheimer"[TIAB]'`.
4. Builds ClinicalTrials parameters: `{"condition": "Alzheimer", "intervention": "Metformin"}`.
5. Returns `StructuredQuery`.

## 4.8 Important Files
- [`backend/agents/qua/agent.py`](file:///d:/pharmalyx_test/backend/agents/qua/agent.py): Query Understanding Agent implementation.

## 4.9 Important Classes / Functions
- `QueryUnderstandingAgent`: Core agent class.
- `process(raw_query, conversation_history, user_preferences) -> StructuredQuery`: Main entry point.
- `_extract_grounding()`: Entity and intent extraction logic.

## 4.10 Concepts You Must Understand
- **Simple Explanation:** The agent reads the user's question, figures out which drug and disease they are asking about, and writes precise search queries for medical databases.
- **Technical Explanation:** Semantic entity extraction and intent disambiguation that converts unconstrained natural language into a deterministic parametric query object (`StructuredQuery`).
- **Pharmalyx Example:** Converts *"Evaluate whether Montelukast works for kids with asthma"* into `primary_molecule="Montelukast"`, `target_indication="Pediatric Asthma"`, `patient_population="Pediatric Patients"`.

## 4.11 Why Was This Approach Chosen?
- Separating query understanding into Agent 1 ensures that complex query formulation and entity resolution happen once, giving all downstream agents consistent parameters.

## 4.12 Problems / Challenges
- *Problem:* Handling queries that contain conversational filler (e.g. *"Can you please tell me about..."*).
- *Solution:* Entity extraction strips conversational noise and isolates canonical drug and disease tokens.
- *Result:* Clean, high-precision PubMed and ClinicalTrials search terms.

## 4.13 Testing & Verification
- Tested in `backend/tests/test_qua.py` across diverse queries:
  - Montelukast for pediatric asthma.
  - Metformin for NAFLD.
  - Propranolol for anxiety.
  - General queries without explicit indication.

## 4.14 Result of Phase 4
- Fully functional QUA agent producing validated `StructuredQuery` objects.

## 4.15 What Was NOT Yet Implemented
- External retrieval connectors (RA), evidence ranking (ERA), contradiction detection (CDA), and summarization (SA).

## 4.16 Later Evolution
- Integration with live Gemini LLM in Phase 11 allowed hybrid rule-based and LLM entity extraction with instant fallback.

## 4.17 Interview Questions
- **Beginner:** What is the primary role of the Query Understanding Agent? (*Key point: To parse user text, extract key entities like drug and disease, and formulate search queries.*)
- **Intermediate:** How does QUA handle queries where no drug molecule is mentioned? (*Key point: It sets `molecule_identified=False` and uses fallback search terms without fabricating an entity.*)
- **Advanced:** Why are MeSH terms and field tags (`[TIAB]`) used in PubMed query strings? (*Key point: To restrict searches to titles and abstracts for high-relevance biomedical indexing.*)

## 4.18 Important Terms / Glossary
- **MeSH:** Medical Subject Headings controlled vocabulary thesaurus used for indexing biomedical literature.

## 4.19 Must-Know Points
1. QUA is Agent 1.
2. Produces `StructuredQuery` with `MoleculeGrounding`.
3. Handles 7 research intents.
4. Generates targeted PubMed boolean query strings.

## 4.20 Source Confidence
- **VERIFIED FROM CODE (`backend/agents/qua/agent.py` & `backend/tests/test_qua.py`).**

---

# Phase 5 — Retrieval Agent (RA)

## 5.1 Phase Objective
To build **Agent 2 (Retrieval Agent)** and external scientific connectors to query NCBI PubMed, ClinicalTrials.gov v2, and DrugBank, converting raw external responses into unified evidence records.

## 5.2 Overall Concept
Builds the research retrieval engine. It searches biomedical databases such as PubMed (initially) and later ClinicalTrials.gov and DrugBank to collect relevant scientific literature. The retrieved information is converted into structured evidence records for further analysis.

## 5.3 Starting State
- **Existing Assets:** QUA agent producing `StructuredQuery` from Phase 4.
- **Missing Elements:** External API connectors, XML parsers, document normalizers, and deduplication logic.

## 5.4 What Was Implemented
- Implemented `RetrievalAgent` in `backend/agents/retrieval/agent.py` and `backend/app/agents/ra/service.py`.
- Developed three dedicated API connectors in `backend/agents/retrieval/connectors/`:
  - `PubMedConnector`: Queries NCBI Entrez `esearch.fcgi` for PMIDs and `efetch.fcgi` for XML abstracts; parses title, abstract, authors, journal, year, and MeSH terms.
  - `ClinicalTrialsConnector`: Queries ClinicalTrials.gov v2 `/studies` endpoint; parses NCT ID, brief summary, study phase, enrollment, and primary outcomes.
  - `DrugBankConnector`: Searches drug profiles by molecule name, extracting mechanism of action, pharmacokinetics, and contraindications.
- Implemented `deduplicate_evidence()` utility removing duplicates based on PMID, NCT ID, or normalized title strings.
- Added source status tracking (`SourceStatus.SUCCESS`, `EMPTY`, `UNAVAILABLE`, `ERROR`).

## 5.5 Technologies Introduced
- **HTTPX (`httpx.AsyncClient`):** Asynchronous HTTP client supporting connection pooling and timeouts.
- **ElementTree XML Parser (`xml.etree.ElementTree`):** Parses structured PubMed Entrez XML responses.
- **Tenacity (`@retry`):** Exponential backoff retry handler for transient third-party network failures.

## 5.6 Architecture
```
StructuredQuery ──► Retrieval Agent (RA)
                          ├──► PubMed Connector (NCBI Entrez XML)
                          ├──► ClinicalTrials.gov Connector (REST API)
                          └──► DrugBank Connector (Monograph API)
                                    │
                                    ▼
                         [Deduplicate & Normalize] ──► RetrievedEvidenceSet
```

## 5.7 Data Flow
1. RA receives `StructuredQuery`.
2. Dispatches search parameters to PubMed, ClinicalTrials.gov, and DrugBank.
3. Parses XML/JSON payloads into `UnifiedDocument` objects.
4. Removes duplicate studies by ID and title hash.
5. Computes keyword relevance scores.
6. Returns `RetrievalResult` with document list and `RetrievalStats`.

## 5.8 Important Files
- [`backend/agents/retrieval/agent.py`](file:///d:/pharmalyx_test/backend/agents/retrieval/agent.py): Retrieval Agent facade.
- [`backend/agents/retrieval/connectors/pubmed.py`](file:///d:/pharmalyx_test/backend/agents/retrieval/connectors/pubmed.py): NCBI Entrez XML client.
- [`backend/agents/retrieval/connectors/clinicaltrials.py`](file:///d:/pharmalyx_test/backend/agents/retrieval/connectors/clinicaltrials.py): ClinicalTrials.gov v2 REST client.
- [`backend/agents/retrieval/connectors/drugbank.py`](file:///d:/pharmalyx_test/backend/agents/retrieval/connectors/drugbank.py): DrugBank connector.

## 5.9 Important Classes / Functions
- `PubMedConnector.search()`, `fetch_abstracts()`
- `ClinicalTrialsConnector.search()`
- `DrugBankConnector.get_drug()`
- `deduplicate_evidence()`

## 5.10 Concepts You Must Understand
- **Simple Explanation:** The retrieval agent reaches out to medical libraries on the internet, downloads scientific studies matching our search terms, and cleans up any duplicates.
- **Technical Explanation:** Multi-source asynchronous ETL (Extract, Transform, Load) pipeline normalizing heterogeneous XML/JSON payloads into an in-memory unified evidence schema.
- **Pharmalyx Example:** A single query retrieves 10 PubMed abstracts, 5 ClinicalTrials records, and 1 DrugBank monograph, producing 16 deduplicated records.

## 5.11 Why Was This Approach Chosen?
- Direct REST/XML communication with official scientific databases ensures live, up-to-date biomedical data rather than static training data.

## 5.12 Problems / Challenges
- *Problem:* Occasional NCBI 503 Service Unavailable errors during peak traffic.
- *Solution:* Implemented Tenacity exponential backoff retries and independent error boundaries per connector.
- *Result:* Transient API errors are automatically resolved without crashing the pipeline.

## 5.13 Testing & Verification
- Unit tested in `backend/tests/test_ra.py`: verified PubMed XML parsing, ClinicalTrials study extraction, DrugBank lookup, and deduplication logic.

## 5.14 Result of Phase 5
- Working retrieval engine capable of fetching real biomedical literature from multiple live scientific repositories.

## 5.15 What Was NOT Yet Implemented
- Evidence ranking (ERA), contradiction detection (CDA), summarization (SA), and response generation (RGA).

## 5.16 Later Evolution
- In Phase 16, connector execution was upgraded from sequential to concurrent parallel execution (`ThreadPoolExecutor`), achieving a 1.34x speedup.

## 5.17 Interview Questions
- **Beginner:** Which scientific databases does Pharmalyx query? (*Key point: NCBI PubMed, ClinicalTrials.gov, and DrugBank.*)
- **Intermediate:** How does Pharmalyx handle deduplication across disparate databases? (*Key point: Deduplicates by unique identifiers like PMID/NCT ID and normalized title strings.*)
- **Advanced:** How does the system guarantee resilience if ClinicalTrials.gov is offline? (*Key point: Independent error boundaries per connector allow the remaining sources to proceed and record source health statuses.*)

## 5.18 Important Terms / Glossary
- **NCBI Entrez:** National Center for Biotechnology Information search and retrieval system.
- **PMID:** PubMed Unique Identifier.
- **NCT ID:** ClinicalTrials.gov registry identifier.

## 5.19 Must-Know Points
1. RA is Agent 2.
2. Queries PubMed (XML), ClinicalTrials.gov (JSON), DrugBank.
3. Normalizes all records to `UnifiedDocument`.
4. Deduplicates and tracks source health.

## 5.20 Source Confidence
- **VERIFIED FROM CODE (`backend/agents/retrieval/`).**

---

# Phase 6 — Evidence Ranking Agent (ERA)

## 6.1 Phase Objective
To develop **Agent 3 (Evidence Ranking Agent)** to objectively score and re-rank retrieved biomedical documents using the composite **Evidence Quality Score ($\text{EQS}$)** formula.

## 6.2 Overall Concept
Implements the Evidence Ranking Agent, which evaluates the quality of each retrieved research paper. It calculates an Evidence Quality Score (EQS) based on relevance, publication quality, study type, citations, and recency, then ranks the evidence accordingly.

## 6.3 Starting State
- **Existing Assets:** Unranked `UnifiedDocument[]` from Retrieval Agent (Phase 5).
- **Missing Elements:** Vector similarity scoring, journal impact factor lookup, recency decay algorithms, study design weights, and EQS ranking engine.

## 6.4 What Was Implemented
- Implemented `EvidenceRankingAgent` in `backend/agents/ranking/agent.py`.
- Formulated and coded the composite **Evidence Quality Score ($\text{EQS}$)**:
  $$\text{EQS}(d) = 0.35 \cdot \text{Sim}(q,d) + 0.20 \cdot \text{IF}(d) + 0.15 \cdot \text{Rec}(d) + 0.15 \cdot \text{Cite}(d) + 0.15 \cdot \text{StudyType}(d)$$
- Implemented **Study Methodology Quality Weights**:
  - Meta-Analysis: $1.00$ | Systematic Review: $0.90$ | RCT: $0.80$ | Cohort: $0.60$ | Case-Control: $0.50$ | Cross-Sectional: $0.40$ | Narrative Review: $0.35$ | In Vitro: $0.30$ | Computational: $0.25$ | Case Report: $0.20$.
- Built exponential recency decay: $\text{Rec}(d) = \exp(-0.1 \times (2026 - \text{year}))$.
- Built log-normalized citation impact: $\text{Cite}(d) = \frac{\log(1 + c_d)}{\log(1 + c_{\max})}$.
- Integrated embedding cosine similarity $\text{Sim}(q,d)$ with deterministic term-frequency vector fallbacks.

## 6.5 Technologies Introduced
- **Vector Mathematics (NumPy / Pure Python):** Cosine similarity between query and document vectors.
- **Biomedical Journal Impact Factor Database:** Mapping impact factors for prominent medical journals (e.g. *NEJM*, *Lancet*, *JAMA*, *Nature Medicine*).

## 6.6 Architecture
$$\text{UnifiedDocument[]} \longrightarrow \text{ERA Agent} \longrightarrow \left[ \text{Compute EQS Component Scores} \right] \longrightarrow \text{RankedDocument[] (Sorted by EQS)}$$

## 6.7 Data Flow
1. ERA receives document list and `StructuredQuery`.
2. Computes 5 sub-scores for each paper: Semantic Similarity, Impact Factor, Recency, Citation Count, Study Design Weight.
3. Multiplies by canonical weights and sums to produce `eqs_score`.
4. Sorts documents in descending order of `eqs_score`.
5. Returns `RankedDocument[]`.

## 6.8 Important Files
- [`backend/agents/ranking/agent.py`](file:///d:/pharmalyx_test/backend/agents/ranking/agent.py): Evidence Ranking Agent implementation.

## 6.9 Important Classes / Functions
- `EvidenceRankingAgent.process(documents, structured_query)`
- `_calculate_eqs(doc, query)`
- `_compute_study_type_score(study_type)`
- `_compute_recency_score(year)`

## 6.10 Concepts You Must Understand
- **Simple Explanation:** Not all scientific papers are equal. A high-quality clinical trial in *The Lancet* from 2024 is ranked higher than a small laboratory dish study from 1998.
- **Technical Explanation:** Multi-criteria decision analysis (MCDA) combining vector space semantic relevance with bibliometric and methodological quality metrics into a single normalized score $\in [0.0, 1.0]$.
- **Pharmalyx Example:** A 2023 Phase 3 Randomized Controlled Trial for Montelukast with 150 citations receives an EQS of $0.88$, placing it at the top of the evidence cards.

## 6.11 Why Was This Approach Chosen?
- Pure keyword search or pure vector similarity ignores scientific methodology rigor. A low-quality paper matching exact keywords could outrank a high-level systematic review without EQS weighting.

## 6.12 Problems / Challenges
- *Problem:* Older foundational papers with hundreds of citations getting penalized excessively by recency decay.
- *Solution:* Balanced citation impact ($\delta = 0.15$) against recency ($\gamma = 0.15$) with exponential smoothing so landmark papers maintain high composite scores.
- *Result:* Harmonious ranking favoring both recent clinical trials and landmark foundational literature.

## 6.13 Testing & Verification
- Unit tested in `backend/tests/test_era.py`: verified deterministic ranking, mathematical score boundaries, missing metadata handling, and study type weighting hierarchy.

## 6.14 Result of Phase 6
- Fully functional ERA agent outputting objectively ranked candidate studies for contradiction analysis and summarization.

## 6.15 What Was NOT Yet Implemented
- Contradiction detection (CDA), 17-section summarization (SA), and response formatting (RGA).

## 6.16 Later Evolution
- Maintained strict mathematical consistency; embedding provider upgraded in Phase 11 to support Gemini Embedding 001.

## 6.17 Interview Questions
- **Beginner:** What is the Evidence Quality Score (EQS)? (*Key point: A composite score from 0.0 to 1.0 ranking scientific papers by relevance and rigor.*)
- **Intermediate:** Name the 5 components of the EQS formula. (*Key point: Semantic similarity, journal impact factor, publication recency, citation count, and study design weight.*)
- **Advanced:** Why is a Meta-Analysis weighted $1.00$ while a Case Report is weighted $0.20$? (*Key point: Reflects the established hierarchy of scientific evidence where pooled randomized data carries higher clinical validity than single-patient observations.*)

## 6.18 Important Terms / Glossary
- **EQS:** Evidence Quality Score.
- **Evidence Hierarchy:** Systematic ordering of clinical study designs according to susceptibility to bias.

## 6.19 Must-Know Points
1. ERA is Agent 3.
2. Evaluates 5 dimensions: Sim, IF, Rec, Cite, StudyType.
3. Weights: $0.35, 0.20, 0.15, 0.15, 0.15$.
4. Sorts documents by EQS descending.

## 6.20 Source Confidence
- **VERIFIED FROM CODE (`backend/agents/ranking/agent.py` & `backend/tests/test_era.py`).**

---

# Phase 7 — Contradiction Detection Agent (CDA)

## 7.1 Phase Objective
To develop **Agent 4 (Contradiction Detection Agent)** to analyze ranked studies, extract biomedical outcome claims, perform pairwise Natural Language Inference ($\text{NLI}$), and flag conflicting scientific findings.

## 7.2 Overall Concept
Develops the Contradiction Detection Agent to compare research findings and identify agreements, contradictions, or neutral relationships between scientific studies. This helps users understand conflicting evidence in pharmaceutical research.

## 7.3 Starting State
- **Existing Assets:** Ranked evidence documents from ERA (Phase 6).
- **Missing Elements:** Claim sentence segmenter, biomedical entity grouping, pairwise NLI comparison, ContraScore calculation, and contradiction alert generator.

## 7.4 What Was Implemented
- Implemented `ContradictionDetectionAgent` in `backend/agents/contradiction/agent.py`.
- Claim sentence extraction isolating outcome statements containing drug entities and clinical efficacy verbs.
- Entity-based grouping clustering claims sharing common biomedical entities.
- Implemented **Contradiction Score ($\text{ContraScore}$)**:
  $$\text{ContraScore}(c_i, c_j) = P(\text{Contradiction} \mid \text{NLI}(c_i, c_j)) \times \text{TopicOverlap}(c_i, c_j)$$
  $$\text{TopicOverlap}(c_i, c_j) = \frac{|E(c_i) \cap E(c_j)|}{|E(c_i) \cup E(c_j)|} \quad \text{(Jaccard Entity Similarity)}$$
- Threshold gate: flags high-risk contradiction alerts when $\text{ContraScore} \ge 0.72$.
- Natural-language explanation generator providing clinical context for flagged conflicts.

## 7.5 Technologies Introduced
- **Natural Language Inference (NLI):** Zero-shot probabilistic classification evaluating whether Claim B contradicts Claim A.
- **Jaccard Entity Overlap:** Set-theoretic similarity metric ensuring contradictions are only evaluated between claims discussing the same clinical endpoints.

## 7.6 Architecture
$$\text{RankedDocument[]} \longrightarrow \text{Claim Extraction} \longrightarrow \text{Entity Grouping} \longrightarrow \text{Pairwise NLI Inference} \longrightarrow \text{ContradictionReport}$$

## 7.7 Data Flow
1. CDA takes top-20 ranked documents from ERA.
2. Extracts clinical claim sentences.
3. Groups claims by shared disease/drug entities.
4. Performs pairwise NLI inference between claims from different studies.
5. Computes $\text{ContraScore}$.
6. If score $\ge 0.72$, constructs `ContradictionAlert` with source citations, opposing excerpts, and severity badge.
7. Outputs `ContradictionReport`.

## 7.8 Important Files
- [`backend/agents/contradiction/agent.py`](file:///d:/pharmalyx_test/backend/agents/contradiction/agent.py): Contradiction Detection Agent implementation.

## 7.9 Important Classes / Functions
- `ContradictionDetectionAgent.process(ranked_documents, top_n=20)`
- `_extract_claims(doc)`
- `_calculate_contra_score(claim_a, claim_b)`
- `_generate_explanation(alert)`

## 7.10 Concepts You Must Understand
- **Simple Explanation:** Checking whether Study A says the drug is safe and effective while Study B says it caused serious side effects or failed its primary endpoint.
- **Technical Explanation:** Automated cross-document contradiction detection using pairwise zero-shot Natural Language Inference modulated by Jaccard entity overlap similarity.
- **Pharmalyx Example:** Study 1 reports *"Montelukast demonstrated statistically significant improvement in pediatric FEV1"*, while Study 2 reports *"Montelukast failed to show significant improvement in pediatric exacerbation rates"*. CDA flags this contradiction with $\text{ContraScore} = 0.81$.

## 7.11 Why Was This Approach Chosen?
- Computing NLI across every arbitrary sentence in 20 papers is computationally prohibitive ($O(N^2)$). Jaccard entity grouping filters candidate pairs to only those sharing clinical topics, reducing comparisons by >80%.

## 7.12 Problems / Challenges
- *Problem:* False positive contradictions between papers studying entirely different patient cohorts (e.g. adult vs pediatric).
- *Solution:* Entity overlap gating checks patient population tokens; if populations differ, topic overlap drops below the threshold.
- *Result:* High precision, clinically relevant contradiction alerts.

## 7.13 Testing & Verification
- Unit tested in `backend/tests/test_cda.py`: verified claim extraction, NLI inference calculation, threshold filtering, and synthetic contradiction detection.

## 7.14 Result of Phase 7
- Working CDA agent producing structured `ContradictionReport` alerts for contradictory scientific evidence.

## 7.15 What Was NOT Yet Implemented
- 17-section summarization (SA), response formatting (RGA), database persistence, and UI.

## 7.16 Later Evolution
- LLM prompt enhancement in Phase 11 refined NLI probability accuracy and natural-language explanation generation.

## 7.17 Interview Questions
- **Beginner:** What is a scientific contradiction in Pharmalyx? (*Key point: Conflicting efficacy or safety claims between two different published clinical studies.*)
- **Intermediate:** What is the formula for $\text{ContraScore}$? (*Key point: The NLI contradiction probability multiplied by the Jaccard entity topic overlap.*)
- **Advanced:** Why is the threshold set at $\theta = 0.72$? (*Key point: Empirically calibrated to filter out minor statistical variances while reliably capturing direct clinical outcome discrepancies.*)

## 7.18 Important Terms / Glossary
- **NLI:** Natural Language Inference (evaluating Entailment, Neutral, Contradiction).
- **Jaccard Similarity:** Size of intersection divided by size of union of two sets.

## 7.19 Must-Know Points
1. CDA is Agent 4.
2. Extracts claims and groups by shared entities.
3. Computes $\text{ContraScore} = P(\text{Contradiction}) \times \text{TopicOverlap}$.
4. Threshold $\theta = 0.72$ triggers alert.

## 7.20 Source Confidence
- **VERIFIED FROM CODE (`backend/agents/contradiction/agent.py` & `backend/tests/test_cda.py`).**

---

# Phase 8 — Summarisation Agent (SA)

## 8.1 Phase Objective
To build **Agent 5 (Summarisation Agent)** to synthesize ranked evidence and contradiction insights across all **17 standardized drug repurposing sections** with inline citation tags.

## 8.2 Overall Concept
Creates the AI agent responsible for generating the complete pharmaceutical research report. Using the ranked evidence and contradiction analysis, it produces all 17 structured research sections in a coherent and evidence-based format.

## 8.3 Starting State
- **Existing Assets:** Ranked documents (ERA) and contradiction report (CDA) from Phases 6 & 7.
- **Missing Elements:** 17-section synthesis engine, citation grounding validators, evidence strength evaluators, and deterministic fallback generators.

## 8.4 What Was Implemented
- Implemented `SummarisationAgent` in `backend/agents/summarisation/agent.py`.
- Formulated prompts generating all 17 structured sections:
  1. Executive Summary 2. Molecule Overview 3. Current Approved Uses 4. Target Indication Analysis 5. Unmet Medical Need 6. Clinical Evidence Synthesis 7. Ongoing/Completed Trials 8. Patent/IP Landscape 9. Freedom-to-Operate (FTO) 10. Market Opportunity 11. Competitive Landscape 12. Regulatory Feasibility 13. Evidence Strength 14. Contradictions & Uncertainties 15. Risks & Limitations 16. Repurposing Assessment 17. Final Recommendation.
- Implemented **Citation Traceability Engine**: enforces inline academic citations (`[1]`, `[2]`) referencing only verified retrieved document IDs (PMIDs, NCTs, DBs).
- Built deterministic rule-based synthesis fallback when LLM API keys are unconfigured or rate-limited.
- Evaluated overall evidence strength rating (`Strong`, `Moderate`, `Weak`, `Insufficient`).

## 8.5 Technologies Introduced
- **Structured Prompt Engineering:** Markdown-structured system prompts enforcing JSON object schemas matching `SynthesisModel`.
- **Citation Boundary Validation:** Regex scanner verifying all bracketed citations reference valid document identifiers in the active evidence set.

## 8.6 Architecture
$$\text{RankedDocument[]} + \text{ContradictionReport} + \text{StructuredQuery} \longrightarrow \text{SA Agent} \longrightarrow \text{17-Section SynthesisModel}$$

## 8.7 Data Flow
1. SA receives top ranked documents, contradiction report, and molecule grounding.
2. Injects evidence abstracts and contradiction alerts into synthesis prompt.
3. Calls LLM or executes deterministic fallback.
4. Validates citation integrity.
5. Populates `SynthesisModel` with all 17 sections.
6. Returns `EvidenceSummary`.

## 8.8 Important Files
- [`backend/agents/summarisation/agent.py`](file:///d:/pharmalyx_test/backend/agents/summarisation/agent.py): Summarisation Agent implementation.

## 8.9 Important Classes / Functions
- `SummarisationAgent.process(ranked_documents, contradiction_report, sq, verbosity)`
- `_generate_synthesis_llm()`
- `_generate_deterministic_synthesis()`
- `_validate_citations()`

## 8.10 Concepts You Must Understand
- **Simple Explanation:** The agent reads all top papers and contradiction alerts, and writes a professional 17-chapter scientific report citing every paper accurately.
- **Technical Explanation:** Multi-document abstractive summarization constrained by strict entity grounding and closed-domain citation validation.
- **Pharmalyx Example:** Section 6 (Clinical Evidence Synthesis) quotes trial efficacy numbers and attaches inline citation `[PMID:34567890]`.

## 8.11 Why Was This Approach Chosen?
- Fixed 17-section structure ensures consistent, audit-ready clinical intelligence across every drug investigation.

## 8.12 Problems / Challenges
- *Problem:* LLMs injecting plausible but non-retrieved PMIDs into text.
- *Solution:* Post-generation citation scanner: if any non-retrieved PMID is detected, the agent rejects the output and activates controlled deterministic fallback.
- *Result:* Zero hallucinated citations in production reports.

## 8.13 Testing & Verification
- Tested in `backend/tests/test_sa.py`: verified 17-section structure generation, evidence traceability, deterministic synthesis, and empty evidence handling.

## 8.14 Result of Phase 8
- Working SA agent producing complete 17-section drug repurposing reports.

## 8.15 What Was NOT Yet Implemented
- Response assembly (RGA), pipeline orchestrator, SQLite database, and UI.

## 8.16 Later Evolution
- Integration with Gemini 2.5 Flash in Phase 11 added deep abstractive synthesis and reasoning.

## 8.17 Interview Questions
- **Beginner:** How many sections are in a Pharmalyx research report? (*Key point: Exactly 17 standardized sections.*)
- **Intermediate:** How does Pharmalyx ensure citations in the summary are real? (*Key point: Validates that all citations point to PMIDs/NCTs in the retrieved evidence set; rejects hallucinated citations.*)
- **Advanced:** What happens if the LLM API fails or rate-limits during summarization? (*Key point: The SA agent falls back immediately to a deterministic rule-based 17-section synthesis engine.*)

## 8.18 Important Terms / Glossary
- **Abstractive Synthesis:** Generating original summary prose synthesizing key points from multiple source documents.

## 8.19 Must-Know Points
1. SA is Agent 5.
2. Generates all 17 drug repurposing sections.
3. Enforces inline citation tags `[1]`, `[2]`.
4. Has complete deterministic fallback.

## 8.20 Source Confidence
- **VERIFIED FROM CODE (`backend/agents/summarisation/agent.py` & `backend/tests/test_sa.py`).**

---

# Phase 9 — Response Generation Agent (RGA)

## 9.1 Phase Objective
To build **Agent 6 (Response Generation Agent)** to aggregate all upstream agent outputs, enforce pre-PDF export validation gates, format evidence cards for client UI rendering, and generate BibTeX/CSV/Markdown citation exports.

## 9.2 Overall Concept
Implements the final AI agent that assembles all outputs into a user-friendly response. It prepares formatted research reports with citations and structures the data for display in the application and export features.

## 9.3 Starting State
- **Existing Assets:** Outputs from QUA, RA, ERA, CDA, and SA (Phases 4–8).
- **Missing Elements:** Response payload builder, evidence card UI formatters, pre-export safety validator, BibTeX generator, and follow-up query recommender.

## 9.4 What Was Implemented
- Implemented `ResponseGenerationAgent` in `backend/agents/response/agent.py`.
- Formatted `evidence_cards` data model containing study badges, EQS component breakdowns, authors, journal, year, and URLs.
- Implemented **Pre-PDF Export Validation Gate (`validate_report_for_export`)**:
  - Verifies `primary_molecule` is identified.
  - Verifies `target_indication` is specified.
  - Verifies non-empty evidence cards exist.
  - Verifies executive summary is present.
  - Sets `is_valid_for_pdf = True/False` with missing fields list.
- Implemented automatic **BibTeX (`@article{...}`)** and **CSV row** citation generation.
- Generated relevant follow-up query suggestions based on research findings.

## 9.5 Technologies Introduced
- **Data Serialization & Aggregation:** Assembling multi-agent outputs into a unified `QueryResponse` Pydantic model.
- **BibTeX Formatter:** Formats academic bibliography entries with author, title, journal, year, and PMID.

## 9.6 Architecture
$$\text{All Upstream Outputs (QUA, RA, ERA, CDA, SA)} \longrightarrow \text{RGA Agent} \longrightarrow \left[ \text{Pre-PDF Validation Gate} \right] \longrightarrow \text{QueryResponse}$$

## 9.7 Data Flow
1. RGA receives all outputs from Agents 1–5.
2. Formats evidence cards for Flutter card components.
3. Generates BibTeX and CSV citation strings.
4. Executes `validate_report_for_export`.
5. Suggests 3–5 intelligent follow-up research queries.
6. Constructs and returns complete `QueryResponse`.

## 9.8 Important Files
- [`backend/agents/response/agent.py`](file:///d:/pharmalyx_test/backend/agents/response/agent.py): Response Generation Agent implementation.

## 9.9 Important Classes / Functions
- `ResponseGenerationAgent.process(...)`
- `validate_report_for_export(response_dict)`
- `_generate_bibtex(ranked_docs)`
- `_format_evidence_cards(ranked_docs)`

## 9.10 Concepts You Must Understand
- **Simple Explanation:** The final agent puts all pieces together, checks if the report is complete enough to be safely exported to PDF, creates citation cards, and packages everything for the UI.
- **Technical Explanation:** Response marshaling, client payload transformation, and safety gating enforcing report completeness before client delivery.
- **Pharmalyx Example:** If a query has zero evidence cards, RGA marks `is_valid_for_pdf = False`, preventing the user from generating an empty, misleading PDF.

## 9.11 Why Was This Approach Chosen?
- Putting export validation in RGA ensures validation happens at the API level rather than relying solely on client-side checks.

## 9.12 Problems / Challenges
- *Problem:* Providing clean citation exports for non-PubMed studies (e.g. ClinicalTrials.gov registry entries).
- *Solution:* Custom BibTeX generator formatting `@misc` or `@techreport` entries with NCT numbers and trial registry links.
- *Result:* Comprehensive citation export for all scientific sources.

## 9.13 Testing & Verification
- Unit tested in `backend/tests/test_rga.py`: verified pre-PDF validation gates, evidence card formatting, BibTeX generation, and deterministic behavior.

## 9.14 Result of Phase 9
- Complete 6-agent suite finished; all agents operate with validated inputs and outputs.

## 9.15 What Was NOT Yet Implemented
- Multi-agent pipeline orchestrator, SQLite database, and Flutter UI integration.

## 9.16 Later Evolution
- Added Markdown report export metadata in Phase 15.

## 9.17 Interview Questions
- **Beginner:** What is the purpose of the Response Generation Agent? (*Key point: To assemble all agent findings, validate export safety, format evidence cards, and generate citations.*)
- **Intermediate:** What does the Pre-PDF Export Validation Gate check? (*Key point: Verifies primary molecule, target indication, evidence cards, and summary are non-empty.*)
- **Advanced:** Why are BibTeX citations generated server-side in RGA? (*Key point: Ensures consistent citation formatting across Web, Mobile, and REST API consumers.*)

## 9.18 Important Terms / Glossary
- **Pre-PDF Validation Gate:** Safety check preventing export of incomplete or invalid scientific reports.

## 9.19 Must-Know Points
1. RGA is Agent 6.
2. Formats evidence cards for Flutter UI.
3. Generates BibTeX and CSV citations.
4. Executes `validate_report_for_export`.

## 9.20 Source Confidence
- **VERIFIED FROM CODE (`backend/agents/response/agent.py` & `backend/tests/test_rga.py`).**

---

# Phase 10 — Multi-Agent Pipeline Orchestrator

## 10.1 Phase Objective
To build the central **AgentPipeline Orchestrator** in `backend/orchestrator/pipeline.py` to coordinate the sequential execution of all 6 agents, manage error boundaries, track processing latency, and deliver unified research results.

## 10.2 Overall Concept
Connects all six AI agents into a single sequential pipeline. It manages the flow of data between agents, handles failures, coordinates execution, and ensures the complete research workflow runs automatically from user query to final report.

## 10.3 Starting State
- **Existing Assets:** All 6 individual agents implemented in isolation (Phases 4–9).
- **Missing Elements:** Pipeline execution coordinator, latency instrumentation, inter-agent data piping, and end-to-end integration tests.

## 10.4 What Was Implemented
- Created `AgentPipeline` class in `backend/orchestrator/pipeline.py`.
- Implemented sequential data piping:
  1. `QUA.process(raw_query)` $\rightarrow$ `StructuredQuery`
  2. `RA.process(StructuredQuery)` $\rightarrow$ `RetrievalResult`
  3. `ERA.process(documents, StructuredQuery)` $\rightarrow$ `RankedDocument[]`
  4. `CDA.process(RankedDocument[])` $\rightarrow$ `ContradictionReport`
  5. `SA.process(RankedDocument[], ContradictionReport)` $\rightarrow$ `EvidenceSummary`
  6. `RGA.process(...)` $\rightarrow$ `QueryResponse`
- Added end-to-end timing instrumentation calculating total `processing_time_ms`.
- Added structured logging tracking step-by-step progress (`[1/6]` through `[6/6]`).

## 10.5 Technologies Introduced
- **Pipeline Orchestration Pattern:** Linear pipeline design pattern managing execution state and dependency flow.
- **Python `logging`:** Structured hierarchical logging across `pharmalyx.orchestrator`.

## 10.6 Architecture
$$\text{QueryRequest} \longrightarrow \boxed{\text{AgentPipeline: QUA} \rightarrow \text{RA} \rightarrow \text{ERA} \rightarrow \text{CDA} \rightarrow \text{SA} \rightarrow \text{RGA}} \longrightarrow \text{QueryResponse}$$

## 10.7 Data Flow
Complete sequential flow: data from each agent forms the validated input for the next agent without global mutable state.

## 10.8 Important Files
- [`backend/orchestrator/pipeline.py`](file:///d:/pharmalyx_test/backend/orchestrator/pipeline.py): Central pipeline orchestrator.

## 10.9 Important Classes / Functions
- `AgentPipeline`: Orchestrator class.
- `run(request: QueryRequest) -> QueryResponse`: Main asynchronous pipeline execution method.

## 10.10 Concepts You Must Understand
- **Simple Explanation:** The conductor of the orchestra that tells Agent 1 to start, takes its result to Agent 2, and so on until the final report is ready.
- **Technical Explanation:** Deterministic sequential workflow orchestration managing state transitions and data contracts across asynchronous agent coroutines.
- **Pharmalyx Example:** If RA retrieves 16 documents, `pipeline.py` ensures all 16 are passed to ERA for ranking, and the ranked top-20 are passed to CDA.

## 10.11 Why Was This Approach Chosen?
- Sequential orchestration provides total transparency, predictable execution, straightforward debugging, and deterministic error handling compared to non-deterministic agent meshes.

## 10.12 Problems / Challenges
- *Problem:* Preserving conversation history context across multi-turn queries.
- *Solution:* Passed `conversation_history` list to QUA for context resolution and to RGA for response continuity.
- *Result:* Coherent multi-turn research conversations.

## 10.13 Testing & Verification
- Integration tests in `backend/tests/test_api.py` and agent tests verifying end-to-end pipeline execution for standard queries.

## 10.14 Result of Phase 10
- Complete 6-agent pipeline functional as a single cohesive unit callable via Python or FastAPI endpoints.

## 10.15 What Was NOT Yet Implemented
- Live Gemini 2.5 SDK integration, SQLite session persistence, and Flutter UI integration.

## 10.16 Later Evolution
- Session persistence and response caching were connected around the pipeline in Phase 12.

## 10.17 Interview Questions
- **Beginner:** What does the pipeline orchestrator do? (*Key point: Coordinates the step-by-step execution of all 6 agents from query input to final response.*)
- **Intermediate:** How is pipeline execution latency measured? (*Key point: High-resolution timers record the total elapsed time in milliseconds and store it in `processing_time_ms`.*)
- **Advanced:** What are the trade-offs of sequential orchestration vs autonomous agent swarms? (*Key point: Sequential orchestration guarantees schema contract adherence, deterministic latency, and predictable reliability, avoiding infinite loops.*)

## 10.18 Important Terms / Glossary
- **Pipeline Orchestrator:** Software component that schedules and coordinates execution across multiple sub-services.

## 10.19 Must-Know Points
1. `backend/orchestrator/pipeline.py` contains `AgentPipeline`.
2. Coordinates all 6 agents sequentially.
3. Measures `processing_time_ms`.
4. Enforces error boundaries.

## 10.20 Source Confidence
- **VERIFIED FROM CODE (`backend/orchestrator/pipeline.py`).**

---

# Phase 11 — AI Model Integration

## 11.1 Phase Objective
To integrate the official **Google GenAI SDK (`google-genai`)** for Gemini 2.5 Flash and **Groq Cloud (Llama-3.3-70b)** into a unified service layer with prompt management, JSON parsing, citation validation, and fast fallback handling.

## 11.2 Overall Concept
Integrates Gemini Flash as the primary Large Language Model (LLM) for reasoning and structured output generation. Adds prompt management, API communication, response parsing, and model configuration for production-ready AI interactions.

## 11.3 Starting State
- **Existing Assets:** 6-agent orchestrator using rule-based and simulated reasoning from Phase 10.
- **Missing Elements:** Live Gemini SDK client, Groq API client, structured JSON prompt generation, citation validation, and rate-limit error handlers.

## 11.4 What Was Implemented
- Implemented `GeminiService` in `backend/services/gemini_service.py`.
- Integrated `google-genai` SDK:
  - `client.models.generate_content` with `gemini-2.5-flash` model.
  - `response_mime_type="application/json"` for structured JSON outputs.
  - Embeddings via `gemini-embedding-001`.
- Integrated Groq Cloud API for `llama-3.3-70b-versatile` alternative provider.
- Implemented `validate_citations()` checking that all LLM-generated citations match allowed retrieved document identifiers.
- Implemented `is_retryable_error()`:
  - Skips retries on HTTP 429 (`RESOURCE_EXHAUSTED` / Quota Exceeded), triggering instant deterministic fallback.
  - Retries transient errors at most 2 times with exponential backoff ($0.5\text{s} - 3\text{s}$).

## 11.5 Technologies Introduced
- **Google GenAI SDK (`google-genai`):** Official modern Python SDK for Gemini 2.5 models.
- **Groq Cloud API:** High-throughput LPU inference endpoint.
- **Tenacity Retry Policies:** Bounded conditional retry decorator (`retry_if_exception(is_retryable_error)`).

## 11.6 Architecture
```
Agent Request (QUA, CDA, SA) ──► GeminiService
                                     ├──► Google Gemini (gemini-2.5-flash)
                                     ├──► Groq Cloud (llama-3.3-70b)
                                     └──► Deterministic Fallback (No Key / 429)
```

## 11.7 Data Flow
1. Agent calls `gemini_service.generate_synthesis(...)`.
2. If API key available, sends structured prompt to Gemini.
3. Parses JSON response.
4. Validates citations against allowed document IDs.
5. If valid, returns `(synthesis_dict, "gemini", "gemini-2.5-flash")`.
6. If 429 error or citation validation fails, returns `(None, "deterministic_fallback", None)`.

## 11.8 Important Files
- [`backend/services/gemini_service.py`](file:///d:/pharmalyx_test/backend/services/gemini_service.py): Unified LLM API service.
- [`backend/tests/test_gemini_synthesis.py`](file:///d:/pharmalyx_test/backend/tests/test_gemini_synthesis.py): Unit tests for LLM integration and citation validation.

## 11.9 Important Classes / Functions
- `GeminiService`: Central LLM wrapper.
- `generate_json()`, `generate_text()`, `generate_synthesis()`
- `validate_citations()`
- `is_retryable_error()`

## 11.10 Concepts You Must Understand
- **Simple Explanation:** Connecting the backend to Google Gemini so it can read medical data and write reports, while having a backup plan to generate reports without crashing if the AI is busy or out of quota.
- **Technical Explanation:** Unified multi-provider LLM abstraction layer with strict JSON schema response formatting, zero-shot citation boundary checking, and fail-fast rate limit routing.
- **Pharmalyx Example:** When Google AI Studio quota is exhausted, `is_retryable_error` immediately catches 429 and completes the research query in ~2 seconds using deterministic fallback.

## 11.11 Why Was This Approach Chosen?
- Migrating to the official `google-genai` SDK ensures compatibility with Gemini 2.5 Flash and standardizes JSON schema generation.

## 11.12 Problems / Challenges
- *Problem:* LLM rate-limit retries causing 60–120 second timeouts on free-tier keys.
- *Solution:* Configured `is_retryable_error` to treat 429 as non-retryable, immediately falling back to rule-based synthesis.
- *Result:* Fast, reliable pipeline completion regardless of quota status.

## 11.13 Testing & Verification
- Tested in `backend/tests/test_gemini_synthesis.py`: verified citation validation rejects hallucinated IDs, 429 errors fail fast, and deterministic fallback operates cleanly when keys are absent.

## 11.14 Result of Phase 11
- Robust, production-grade LLM service supporting both live AI generation and resilient deterministic fallback.

## 11.15 What Was NOT Yet Implemented
- SQLite session persistence, Flutter API client, and UI screens.

## 11.16 Later Evolution
- Configurable provider flags (`USE_GEMINI`, `USE_GROQ`) were integrated into the health endpoint in Phase 16.

## 11.17 Interview Questions
- **Beginner:** Which LLM models are integrated into Pharmalyx? (*Key point: Google Gemini 2.5 Flash as primary, Groq Llama-3.3-70b as alternative.*)
- **Intermediate:** How does `validate_citations()` protect against hallucinations? (*Key point: Scans generated text for PMIDs/NCTs and verifies they exist in the retrieved evidence set; rejects response if unauthorized citations are found.*)
- **Advanced:** Explain the fail-fast strategy for HTTP 429 errors in `GeminiService`. (*Key point: Instead of wasting minutes in exponential backoffs when quota is exhausted, it fails immediately to deterministic fallback to preserve user experience.*)

## 11.18 Important Terms / Glossary
- **Deterministic Fallback:** Rule-based template generation engine ensuring reports complete even when LLMs are offline.

## 11.19 Must-Know Points
1. `GeminiService` in `backend/services/gemini_service.py`.
2. Uses official `google-genai` SDK.
3. Supports Groq Cloud failover.
4. Bypasses retries on 429 quota exhaustion.

## 11.20 Source Confidence
- **VERIFIED FROM CODE (`backend/services/gemini_service.py` & `backend/tests/test_gemini_synthesis.py`).**

---

# Phase 12 — Database & Session Management

## 12.1 Phase Objective
To implement an asynchronous **SQLite database (`aiosqlite`)** for session management, multi-turn conversation history, investigation result persistence, and response caching.

## 12.2 Overall Concept
Implements SQLite-based storage for user sessions, research history, cached responses, and generated reports. This enables persistent conversations, faster repeated queries, and organized data management.

## 12.3 Starting State
- **Existing Assets:** 6-agent pipeline with LLM integration (Phases 1–11).
- **Missing Elements:** Persistent storage, session CRUD operations, query history tables, result caching, and database repositories.

## 12.4 What Was Implemented
- Implemented asynchronous SQLite repository in `backend/database/` and services in `backend/services/`:
  - `backend/database/connection.py`: Asynchronous SQLite connection pool using `aiosqlite` with WAL (Write-Ahead Logging) mode.
  - `backend/database/repository.py`: CRUD queries with foreign key constraints and cascading deletes.
  - `backend/services/session_service.py`: Session lifecycle manager.
  - `backend/services/cache_service.py`: 24-hour response caching using SHA-256 query hash keys.
- Created 5 core relational tables in `backend/data/pharmalyx.db`:
  - `sessions`: `session_id`, `title`, `created_at`, `updated_at`, `user_preferences`.
  - `queries`: `query_id`, `session_id`, `raw_query`, `structured_query`, `status`, `created_at`.
  - `investigation_results`: `result_id`, `query_id`, `session_id`, `response_payload`, `generation_mode`, `model_name`.
  - `reports`: `report_id`, `session_id`, `query_id`, `format`, `file_path`, `created_at`.
  - `query_cache`: `cache_key`, `query_hash`, `cached_data`, `expires_at`.
- Implemented FastAPI session routes: `POST /sessions`, `GET /sessions`, `GET /sessions/{id}`, `DELETE /sessions/{id}`, `GET /sessions/{id}/investigations`.

## 12.5 Technologies Introduced
- **aiosqlite (`aiosqlite`):** Async SQLite driver allowing non-blocking database queries within the Python asyncio event loop.
- **SQLite WAL Mode (`PRAGMA journal_mode=WAL;`):** Write-Ahead Logging for high concurrency and fast read performance.

## 12.6 Architecture
$$\text{FastAPI Routes} \longleftrightarrow \text{SessionService \& CacheService} \longleftrightarrow \text{SQLiteRepository} \longleftrightarrow \text{aiosqlite (pharmalyx.db)}$$

## 12.7 Data Flow
1. Query arrives with `session_id` $\rightarrow$ 2. CacheService checks SHA-256 hash $\rightarrow$ 3. If hit, returns cached `QueryResponse` immediately $\rightarrow$ 4. If miss, pipeline executes $\rightarrow$ 5. SessionService saves query and investigation payload to SQLite $\rightarrow$ 6. CacheService stores response with 24-hour TTL.

## 12.8 Important Files
- [`backend/database/connection.py`](file:///d:/pharmalyx_test/backend/database/connection.py): Async database connection manager.
- [`backend/database/repository.py`](file:///d:/pharmalyx_test/backend/database/repository.py): SQL schema and queries.
- [`backend/services/session_service.py`](file:///d:/pharmalyx_test/backend/services/session_service.py): Session business logic.
- [`backend/services/cache_service.py`](file:///d:/pharmalyx_test/backend/services/cache_service.py): SHA-256 query caching.
- [`backend/routes/query.py`](file:///d:/pharmalyx_test/backend/routes/query.py): Session and query REST endpoints.

## 12.9 Important Classes / Functions
- `SessionService.create_session()`, `get_session_detail()`, `delete_session()`
- `CacheService.get()`, `set()`, `generate_query_cache_key()`
- `SQLiteRepository.init_db()`

## 12.10 Concepts You Must Understand
- **Simple Explanation:** Saving previous research investigations on disk so users can review earlier sessions, delete old sessions, and get instant answers for repeated queries.
- **Technical Explanation:** Relational persistence with foreign key cascading deletes and asynchronous Write-Ahead Logging (WAL) ensuring zero thread-blocking during database I/O.
- **Pharmalyx Example:** Deleting a session via `DELETE /api/v1/sessions/{id}` cascades and automatically removes all associated queries and investigation results from SQLite.

## 12.11 Why Was This Approach Chosen?
- SQLite was chosen because it requires no external server process, runs asynchronously with `aiosqlite`, and provides rock-solid ACID reliability for single-node deployments.

## 12.12 Problems / Challenges
- *Problem:* Session queries returning empty results if user provides an empty `session_id` string.
- *Solution:* Added upfront session ID sanitization generating a UUID when missing or blank.
- *Result:* Clean session management without phantom database rows.

## 12.13 Testing & Verification
- Tested in `backend/tests/test_database_sessions.py`: verified table initialization, session CRUD, cascading deletes, cache expiration, and report persistence.

## 12.14 Result of Phase 12
- Complete persistent session and caching layer operational in the backend.

## 12.15 What Was NOT Yet Implemented
- Flutter frontend API client, UI screens, and export formatters.

## 12.16 Later Evolution
- In Phase 16, test database isolation was implemented via `conftest.py` so test suites run against temporary SQLite files without touching `pharmalyx.db`.

## 12.17 Interview Questions
- **Beginner:** Where does Pharmalyx store session data? (*Key point: In a local SQLite database at `backend/data/pharmalyx.db`.*)
- **Intermediate:** What is SQLite WAL mode and why is it used? (*Key point: Write-Ahead Logging allows concurrent reads while writes occur, significantly improving concurrency.*)
- **Advanced:** How does the response caching mechanism work? (*Key point: Generates a SHA-256 hash from normalized query text and user preferences, storing the JSON payload with a 24-hour TTL.*)

## 12.18 Important Terms / Glossary
- **WAL Mode:** Write-Ahead Logging database journaling mode.
- **Cascading Delete:** Database rule where deleting a parent row automatically deletes all linked child rows.

## 12.19 Must-Know Points
1. 5 tables: `sessions`, `queries`, `investigation_results`, `reports`, `query_cache`.
2. Async access via `aiosqlite`.
3. 24-hour query cache TTL.
4. Cascading deletes on session deletion.

## 12.20 Source Confidence
- **VERIFIED FROM CODE (`backend/database/` & `backend/services/session_service.py`).**

---

# Phase 13 — Flutter–Backend Integration

## 13.1 Phase Objective
To build the Flutter API integration layer (`PharmalyxApiService`) and Dart data models (`research_models.dart`), connecting the cross-platform frontend to FastAPI REST endpoints.

## 13.2 Overall Concept
Connects the Flutter application with the FastAPI backend using REST APIs. Implements API communication, loading states, error handling, and dynamic display of AI-generated research reports.

## 13.3 Starting State
- **Existing Assets:** Complete backend API from Phases 1–12; initial Flutter scaffolding from Phase 1.
- **Missing Elements:** Dart data models, HTTP API client, deserialization mappers, and error handlers.

## 13.4 What Was Implemented
- Created `lib/models/research_models.dart`:
  - `PharmalyxQueryResponse`: Mirrors backend `QueryResponse`.
  - `PharmalyxEvidenceCard`: Formats evidence badges, EQS components, and citations.
  - `PharmalyxContradictionAlert`: Formats contradiction findings.
  - `PharmalyxSynthesisModel`: Deserializes all 17 drug repurposing sections.
- Created `lib/services/pharmalyx_api_service.dart`:
  - `submitQuery()`: Sends POST `/api/v1/query` with 180s timeout.
  - `listSessions()` & `getSession()`: Retrieves session histories.
  - `deleteSession()`: Deletes sessions.
  - `exportCsv()` & `exportBibtex()`: Fetches export strings.
  - `checkHealth()`: Checks backend status.
- Added dependency injection support (`http.Client? httpClient`) for testability.

## 13.5 Technologies Introduced
- **HTTP Package (`http`):** Dart HTTP networking library.
- **Flutter Dotenv (`flutter_dotenv`):** Reads `.env` configuration in Flutter.

## 13.6 Architecture
$$\text{Flutter Widgets} \longleftrightarrow \text{PharmalyxApiService (HTTP)} \longleftrightarrow \text{FastAPI REST Endpoints}$$

## 13.7 Data Flow
1. Flutter widget calls `apiService.submitQuery(...)`.
2. Serializes `QueryRequest` to JSON.
3. Transmits HTTP POST to `/api/v1/query`.
4. Receives JSON response.
5. `PharmalyxQueryResponse.fromJson()` deserializes payload into typed Dart models.
6. Returns typed response to UI state.

## 13.8 Important Files
- [`lib/models/research_models.dart`](file:///d:/pharmalyx_test/lib/models/research_models.dart): Frontend Dart response models.
- [`lib/services/pharmalyx_api_service.dart`](file:///d:/pharmalyx_test/lib/services/pharmalyx_api_service.dart): Backend HTTP API client.

## 13.9 Important Classes / Functions
- `PharmalyxApiService.submitQuery()`
- `PharmalyxQueryResponse.fromJson()`
- `PharmalyxEvidenceCard.formattedCitation`

## 13.10 Concepts You Must Understand
- **Simple Explanation:** Writing the Dart code that sends HTTP requests to our Python backend and converts the JSON answers into Flutter objects.
- **Technical Explanation:** Client-side REST integration with JSON deserialization, null-safe model mapping, and timeout error boundaries.
- **Pharmalyx Example:** Deserializing the backend's 17-section JSON dictionary into strongly-typed `PharmalyxSynthesisModel` fields in Flutter.

## 13.11 Why Was This Approach Chosen?
- Dedicated service class (`PharmalyxApiService`) decouples HTTP networking from UI widgets, allowing independent unit testing with `MockClient`.

## 13.12 Problems / Challenges
- *Problem:* `flutter_dotenv` throwing `NotInitializedError` when running headless unit tests without `.env`.
- *Solution:* Added safe `dotenv.isInitialized` check before reading environment variables.
- *Result:* Headless unit tests run cleanly without needing `.env` file mocks.

## 13.13 Testing & Verification
- Tested in `test/pharmalyx_api_service_test.dart` (7 unit tests) and `test/research_models_test.dart` (5 unit tests) using `MockClient`.

## 13.14 Result of Phase 13
- Seamless, type-safe API communication between Flutter frontend and FastAPI backend.

## 13.15 What Was NOT Yet Implemented
- Full multi-screen UI dashboards, export preview downloads, and production release optimization.

## 13.16 Later Evolution
- In Phase 16, base URL resolution was enhanced to support compile-time `--dart-define=API_BASE_URL=...`.

## 13.17 Interview Questions
- **Beginner:** How does Flutter communicate with the FastAPI backend? (*Key point: Via HTTP REST calls using the `http` package and JSON serialization.*)
- **Intermediate:** Why is `httpClient` passed as an optional constructor parameter in `PharmalyxApiService`? (*Key point: Enables dependency injection for unit testing with `MockClient` without real network calls.*)
- **Advanced:** How does Dart null safety protect the UI during JSON deserialization? (*Key point: Fallback default values and safe type casting prevent runtime null pointer exceptions when fields are missing.*)

## 13.18 Important Terms / Glossary
- **Deserialization:** Converting JSON text into structured object instances in memory.

## 13.19 Must-Know Points
1. `PharmalyxApiService` handles all backend HTTP calls.
2. `research_models.dart` defines Dart models.
3. Supports `MockClient` dependency injection.
4. 180s query timeout for long LLM syntheses.

## 13.20 Source Confidence
- **VERIFIED FROM CODE (`lib/services/pharmalyx_api_service.dart` & `lib/models/research_models.dart`).**

---

# Phase 14 — Flutter UI & User Experience

## 14.1 Phase Objective
To build the complete Flutter user interface, including the Command Center Dashboard, Query Input Screen, Agent Progress Animation, Investigation Results Workspace (4 tabs), Contradiction Viewer, and Insights Library.

## 14.2 Overall Concept
Develops the complete user interface, including dashboard, research chat, evidence viewer, contradiction analysis, report viewer, settings, activity log, and navigation. Focuses on delivering a polished and intuitive user experience.

## 14.3 Starting State
- **Existing Assets:** API service and data models from Phase 13.
- **Missing Elements:** Complete dashboard screens, multi-tab results views, evidence card widgets, and history library UI.

## 14.4 What Was Implemented
- Implemented modern medical design system in `lib/theme/app_theme.dart`.
- Built core application screens in `lib/screens/`:
  - `CommandCenterScreen`: Executive dashboard with recent investigations, platform stats, and quick query starters.
  - `NewInvestigationScreen`: Natural language query input with verbosity controls.
  - `AnalysisProgressScreen`: Live step indicator tracking agent progress (QUA $\rightarrow$ RA $\rightarrow$ ERA $\rightarrow$ CDA $\rightarrow$ SA $\rightarrow$ RGA).
  - `InvestigationResultsScreen`: Central analytical workspace with 4 interactive tabs:
    1. **Synthesis Tab:** 17 structured sections with collapsible cards and inline citations.
    2. **Evidence Cards Tab:** Ranked list of retrieved studies with EQS badges, publication years, study designs, and PubMed/NCT links.
    3. **Contradictions Tab:** Contradiction alert cards with side-by-side claim comparisons and NLI explanations.
    4. **Report Preview Tab:** Formatted document preview with instant export triggers.
  - `InsightsLibraryScreen`: Historical investigation archive with search filtering and re-export.
  - `SettingsScreen`: API diagnostics, LLM toggles, and connectivity tests.
- State management via `lib/providers/app_state.dart` using Provider pattern.

## 14.5 Technologies Introduced
- **Provider (`provider`):** Reactive state management for Flutter.
- **Flutter Markdown (`flutter_markdown`):** Renders Markdown formatted synthesis sections with clickable links.
- **FontAwesome Icons (`font_awesome_flutter`):** Specialized scientific iconography.

## 14.6 Architecture
$$\text{AppState (Provider)} \longleftrightarrow \text{Screens (Command Center, Results, Library)} \longleftrightarrow \text{PharmalyxApiService}$$

## 14.7 Data Flow
1. User enters query $\rightarrow$ 2. `AppState.submitQuery()` initiates API call $\rightarrow$ 3. Navigates to `AnalysisProgressScreen` $\rightarrow$ 4. When response arrives, navigates to `InvestigationResultsScreen` $\rightarrow$ 5. Renders 4 tabs reactively from `PharmalyxQueryResponse`.

## 14.8 Important Files
- [`lib/screens/command_center_screen.dart`](file:///d:/pharmalyx_test/lib/screens/command_center_screen.dart): Main dashboard.
- [`lib/screens/investigation_results_screen.dart`](file:///d:/pharmalyx_test/lib/screens/investigation_results_screen.dart): 4-tab results screen.
- [`lib/screens/insights_library_screen.dart`](file:///d:/pharmalyx_test/lib/screens/insights_library_screen.dart): Historical investigations.
- [`lib/providers/app_state.dart`](file:///d:/pharmalyx_test/lib/providers/app_state.dart): State manager.

## 14.9 Important Classes / Functions
- `InvestigationResultsScreen`: Results view.
- `InsightsLibraryScreen`: Session history view.
- `AppState`: Central state provider.

## 14.10 Concepts You Must Understand
- **Simple Explanation:** Building beautiful, easy-to-use screens where researchers can type questions, watch the AI work, explore results across 4 tabs, and view saved history.
- **Technical Explanation:** Component-driven reactive UI architecture with Provider state management, TabBar navigation, and custom painter/card styling.
- **Pharmalyx Example:** Clicking the *Evidence Cards* tab filters and renders studies sorted by their Evidence Quality Score badges.

## 14.11 Why Was This Approach Chosen?
- Tab-based workspace in `InvestigationResultsScreen` separates deep synthesis from raw evidence cards and contradiction alerts, preventing visual clutter.

## 14.12 Problems / Challenges
- *Problem:* Layout overflow when rendering lengthy 17-section synthesis on small screens.
- *Solution:* Implemented `SingleChildScrollView` and collapsible expansion tiles with lazy rendering.
- *Result:* Smooth, responsive scrolling across all display sizes.

## 14.13 Testing & Verification
- Widget tests in `test/screens_widget_test.dart` (5 tests) verifying tab navigation, evidence card rendering, and empty history states.

## 14.14 Result of Phase 14
- Complete, responsive, publication-grade Flutter UI operational across Web and Mobile.

## 14.15 What Was NOT Yet Implemented
- Multi-format file export downloads and release deployment hardening.

## 14.16 Later Evolution
- Unified export menu integrated in Phase 15.

## 14.17 Interview Questions
- **Beginner:** What are the 4 tabs on the Investigation Results Screen? (*Key point: Synthesis, Evidence Cards, Contradictions, and Report Preview.*)
- **Intermediate:** How does `AppState` manage reactive UI updates? (*Key point: Uses `ChangeNotifier` and `notifyListeners()` to trigger widget rebuilds when query responses arrive.*)
- **Advanced:** How does Pharmalyx render inline citations in Flutter? (*Key point: Parses markdown bracketed citations into interactive badges that open source URLs or scroll to corresponding evidence cards.*)

## 14.18 Important Terms / Glossary
- **Provider:** Flutter state management package based on InheritedWidgets.

## 14.19 Must-Know Points
1. Clean 4-tab results workspace.
2. Command Center dashboard.
3. Insights Library for historical sessions.
4. Reactive state via Provider.

## 14.20 Source Confidence
- **VERIFIED FROM CODE (`lib/screens/` & `test/screens_widget_test.dart`).**

---

# Phase 15 — Export & Report Generation

## 15.1 Phase Objective
To implement multi-format research report export across **PDF**, **CSV**, **BibTeX**, and **Markdown**, with interactive report preview and direct export from historical sessions.

## 15.2 Overall Concept
Implements export functionality, allowing users to download research reports in PDF, CSV, BibTeX, and Markdown formats. Adds report preview and citation management features.

## 15.3 Starting State
- **Existing Assets:** UI screens and API services from Phases 1–14.
- **Missing Elements:** Cross-platform download utilities, client-side Markdown generator, backend CSV/BibTeX endpoints, unified export menus, and historical export triggers.

## 15.4 What Was Implemented
- **PDF Export:** Publication-grade PDF generation with executive takeaway banners, 17 sections, and structured evidence tables.
- **CSV Export:** Tabular export containing all retrieved evidence records with EQS scores and metadata.
- **BibTeX Export:** Academic reference download (`.bib`) and one-click clipboard copy.
- **Markdown Export:** Implemented `MarkdownReportGenerator` in `lib/utils/markdown_report_generator.dart` creating full `.md` reports.
- **Cross-Platform Download Helpers:**
  - `pdf_download_helper.dart` & `text_download_helper.dart` supporting conditional imports for Web (`dart:html` blob download) and Native (path_provider + open_filex).
- **Unified Export Menu:** Integrated into `InvestigationResultsScreen`, `ReportPreviewScreen`, and `InsightsLibraryScreen`.
- **Historical Session Export:** Enables re-exporting reports from previously saved investigations in `InsightsLibraryScreen`.

## 15.5 Technologies Introduced
- **PDF Generation (`pdf` package):** Programmatic PDF document layout and styling.
- **Cross-Platform Blob Downloads:** Conditional imports for browser file downloads and native filesystem writing.

## 15.6 Architecture
$$\text{Investigation Result} \longrightarrow \text{Unified Export Menu} \longrightarrow \begin{cases} \text{PDF Export Engine (pdf)} \\ \text{MarkdownReportGenerator (.md)} \\ \text{Backend /export/csv (CSV)} \\ \text{Backend /export/bibtex (BibTeX)} \end{cases} \longrightarrow \text{Cross-Platform Downloader}$$

## 15.7 Data Flow
1. User clicks *Export* $\rightarrow$ 2. Selects format (PDF, CSV, BibTeX, Markdown) $\rightarrow$ 3. For Markdown/PDF, client generates formatted document; for CSV/BibTeX, calls backend endpoint $\rightarrow$ 4. Download helper triggers browser download or native file saver $\rightarrow$ 5. Shows success notification.

## 15.8 Important Files
- [`lib/utils/markdown_report_generator.dart`](file:///d:/pharmalyx_test/lib/utils/markdown_report_generator.dart): Markdown report generator.
- [`lib/utils/pdf_download_helper.dart`](file:///d:/pharmalyx_test/lib/utils/pdf_download_helper.dart): Cross-platform PDF downloader.
- [`lib/utils/text_download_helper.dart`](file:///d:/pharmalyx_test/lib/utils/text_download_helper.dart): Cross-platform text/CSV/BibTeX downloader.
- [`backend/routes/export.py`](file:///d:/pharmalyx_test/backend/routes/export.py): Backend export endpoints.

## 15.9 Important Classes / Functions
- `MarkdownReportGenerator.generate()`
- `PdfDownloadHelper.downloadPdf()`
- `TextDownloadHelper.downloadTextFile()`

## 15.10 Concepts You Must Understand
- **Simple Explanation:** Letting researchers download their findings as a PDF paper, an Excel-friendly CSV spreadsheet, a BibTeX file for referencing, or a Markdown file for notes.
- **Technical Explanation:** Client and server-side document rendering with conditional compilation handling platform-specific file I/O (browser DOM anchors vs native filesystem).
- **Pharmalyx Example:** A researcher exports the Montelukast investigation to `Montelukast_Report.md` and imports it directly into Obsidian or Notion.

## 15.11 Why Was This Approach Chosen?
- Supporting 4 standard export formats covers the complete workflow of academic researchers (BibTeX/PDF) and industry analysts (CSV/Markdown).

## 15.12 Problems / Challenges
- *Problem:* Web browser security preventing direct filesystem writing in Flutter Web.
- *Solution:* Implemented conditional compilation using `dart:html` `AnchorElement` blob URLs on Web, and `path_provider` on native mobile/desktop.
- *Result:* Seamless, single-click downloads across Web, Windows, macOS, Linux, and Mobile.

## 15.13 Testing & Verification
- Unit tested in `test/markdown_report_generator_test.dart` (5 tests) and backend `backend/tests/test_api.py`.

## 15.14 Result of Phase 15
- Complete, publication-ready multi-format export suite fully operational across active and historical investigations.

## 15.15 What Was NOT Yet Implemented
- Final test isolation, retrieval performance concurrency, security hardening, and Docker containerization (Phase 16).

## 15.16 Later Evolution
- Verified in Phase 16 audit with 100% test coverage.

## 15.17 Interview Questions
- **Beginner:** What export formats are supported in Pharmalyx? (*Key point: PDF, CSV, BibTeX, and Markdown.*)
- **Intermediate:** How does Flutter handle file downloads differently on Web vs Mobile? (*Key point: Web uses browser Blob URLs and DOM anchor elements; Mobile uses `path_provider` and native filesystem I/O.*)
- **Advanced:** Can historical investigations from previous days be exported without re-running the AI pipeline? (*Key point: Yes, `InsightsLibraryScreen` loads the stored `PharmalyxQueryResponse` payload from SQLite and passes it directly to export formatters.*)

## 15.18 Important Terms / Glossary
- **BibTeX:** Standard file format for academic bibliography reference management.
- **Conditional Import:** Dart compiler feature allowing different libraries to be imported depending on target platform (`dart.library.html`).

## 15.19 Must-Know Points
1. 4 export formats: PDF, CSV, BibTeX, Markdown.
2. Cross-platform download helpers.
3. Historical session export support.
4. Pre-validation checks before PDF export.

## 15.20 Source Confidence
- **VERIFIED FROM CODE (`lib/utils/` & `backend/routes/export.py`).**

---

# Phase 16 — Testing, Optimization & Deployment

## 16.1 Phase Objective
To perform comprehensive unit and integration testing, establish test database isolation, optimize multi-source retrieval concurrency, harden production security settings, build Docker containerization artifacts, and verify production release builds.

## 16.2 Overall Concept
Performs comprehensive unit testing, integration testing, performance optimization, bug fixing, code refactoring, documentation updates, and deployment preparation to ensure the application is stable, maintainable, and production-ready.

## 16.3 Starting State
- **Existing Assets:** Full application functionality from Phases 1–15.
- **Missing Elements:** Test database isolation, concurrent retrieval optimization, hardened CORS/DEBUG settings, compile-time API URL injection, Dockerfile, and production deployment guide.

## 16.4 What Was Implemented
- **Step 1: Production-Readiness Audit:** Identified test isolation gaps, sequential retrieval bottlenecks, and loose development files.
- **Step 2: Cleanup & Safe Refactoring:** Removed orphaned files (`app_state2.dart`, `history_screen.dart`, duplicate themes) and cleaned development artifacts.
- **Step 3: Test Isolation & Expansion:**
  - Added pytest fixture `isolate_test_database` in `backend/tests/conftest.py` creating per-session temporary SQLite databases, leaving `backend/data/pharmalyx.db` completely unmutated.
  - Removed pagination workaround `?limit=1000` from tests.
  - Added Flutter unit tests for API service and widget tests for results screens. Total test count reached 146 tests.
- **Step 4: Performance & Security Hardening:**
  - Parallelized multi-source retrieval in `RetrievalService` using `ThreadPoolExecutor(max_workers=3)` across PubMed, ClinicalTrials, and DrugBank, achieving a measured **1.34x speedup** (~1.8s vs ~2.5s).
  - Hardened `DEBUG` setting to default to `False` in production.
  - Hardened CORS configuration with robust comma-separated parsing and automatic credential disabling for wildcard origins.
  - Enhanced `PharmalyxApiService` to support compile-time `--dart-define=API_BASE_URL=...`.
- **Step 5: Deployment Artifacts & Documentation:**
  - Created `backend/Dockerfile` using `python:3.11-slim` with health check probe.
  - Created `docker-compose.yml` with persistent SQLite volume mounting (`./backend/data:/app/data`).
  - Created `DEPLOYMENT.md` and updated `README.md` with accurate measured latency benchmarks.

## 16.5 Technologies Introduced
- **Concurrent ThreadPoolExecutor:** Parallel Python worker thread execution for concurrent network I/O.
- **Pytest Fixtures (`conftest.py`):** Dynamic temporary database isolation.
- **Docker & Docker Compose:** Containerization and volume management.
- **Dart Define (`--dart-define`):** Compile-time environment injection for Flutter Web.

## 16.6 Architecture
$$\text{Production Architecture: Dockerized FastAPI Container (Port 8000)} \longleftrightarrow \text{Static Flutter Web Build (build/web/)}$$
$$\text{Persistent Storage Volume: ./backend/data:/app/data (SQLite WAL Mode)}$$

## 16.7 Data Flow
Production execution flow with verified test isolation, concurrent retrieval, and hardened CORS security.

## 16.8 Important Files
- [`backend/Dockerfile`](file:///d:/pharmalyx_test/backend/Dockerfile): Production container definition.
- [`docker-compose.yml`](file:///d:/pharmalyx_test/docker-compose.yml): Production Compose specification.
- [`DEPLOYMENT.md`](file:///d:/pharmalyx_test/DEPLOYMENT.md): Master production operations guide.
- [`backend/tests/conftest.py`](file:///d:/pharmalyx_test/backend/tests/conftest.py): Test database isolation fixture.
- [`backend/app/agents/ra/service.py`](file:///d:/pharmalyx_test/backend/app/agents/ra/service.py): Concurrent retrieval engine.

## 16.9 Important Classes / Functions
- `RetrievalService._search_pubmed_safe()`, `_search_clinical_trials_safe()`, `_search_drugbank_safe()`
- `isolate_test_database()` pytest fixture
- `Settings.cors_origins`, `Settings.cors_allow_credentials`

## 16.10 Concepts You Must Understand
- **Simple Explanation:** Making the app fast, secure, thoroughly tested, and ready to deploy in a Docker container with one command.
- **Technical Explanation:** End-to-end production hardening combining test database isolation, I/O concurrency optimization, browser-compliant CORS policies, and containerized deployment specs.
- **Pharmalyx Example:** Running `pytest` creates a temporary database, runs 121 tests, and deletes it without touching the 28MB production database.

## 16.11 Why Was This Approach Chosen?
- `ThreadPoolExecutor` enables non-blocking concurrent requests across synchronous third-party HTTP client libraries without rewriting underlying network code.

## 16.12 Problems / Challenges
- *Problem:* Accumulated test data in `pharmalyx.db` causing pagination tests to fail unpredictably.
- *Solution:* Implemented dynamic test database isolation in `conftest.py` overriding `settings.SQLITE_DB_PATH` per test session.
- *Result:* 100% deterministic, repeatable test runs with zero flakiness.

## 16.13 Testing & Verification
- Flutter analyze: **0 errors**.
- Flutter tests: **25 passed, 0 failed**.
- Backend pytest: **121 passed, 1 skipped, 0 failed**.
- Flutter Web release build: **PASS (`√ Built build\web`)**.
- Production database byte size verified unchanged before and after test runs.

## 16.14 Result of Phase 16
- Production-ready, fully tested, performance-optimized, and containerized Pharmalyx platform.

## 16.15 What Was NOT Yet Implemented
- Public cloud hosting deployment and Google Play Store publishing (documented as deployment prerequisites).

## 16.16 Later Evolution
- Final completed state of the project.

## 16.17 Interview Questions
- **Beginner:** How was the retrieval agent optimized in Phase 16? (*Key point: PubMed, ClinicalTrials.gov, and DrugBank were parallelized using a ThreadPoolExecutor, achieving a 1.34x speedup.*)
- **Intermediate:** How does test database isolation work in Pharmalyx? (*Key point: Pytest fixture creates a temporary SQLite file for tests, dynamically overriding `SQLITE_DB_PATH` so the production database is untouched.*)
- **Advanced:** Why does the CORS policy disable credentials when origins are set to wildcard `*`? (*Key point: Browser security specifications strictly forbid `Access-Control-Allow-Credentials: true` with wildcard `*` origins to prevent credential leakage.*)

## 16.18 Important Terms / Glossary
- **Test Isolation:** Ensuring test executions run in sandboxed environments without mutating production state.
- **Concurrency:** Executing multiple tasks simultaneously to reduce total wall-clock time.

## 16.19 Must-Know Points
1. 100% test pass rate across 146 automated tests.
2. Concurrent multi-source retrieval (~1.8s).
3. Test database isolation in `conftest.py`.
4. Production Dockerfile and Compose configurations.
5. Hardened CORS and DEBUG defaults.

## 16.20 Source Confidence
- **VERIFIED FROM CODE & AUTOMATED TEST RUNS.**

---

# Project Evolution — From Phase 0 to Phase 16

```
Phase 0: Conceptual Blueprint & Math Formulations (EQS, ContraScore, 17 Sections)
   │
Phase 1: Project Scaffolding & Monorepo Setup (Flutter + FastAPI)
   │
Phase 2: FastAPI Server Foundation & /health Diagnostic Probes
   │
Phase 3: Pydantic Data Contracts (MoleculeGrounding, UnifiedDocument, SynthesisModel)
   │
Phase 4: Agent 1 — Query Understanding Agent (QUA)
   │
Phase 5: Agent 2 — Multi-Source Retrieval Agent (PubMed, CT.gov, DrugBank)
   │
Phase 6: Agent 3 — Evidence Ranking Agent (5-Factor EQS Scoring)
   │
Phase 7: Agent 4 — Contradiction Detection Agent (Pairwise NLI, ContraScore ≥ 0.72)
   │
Phase 8: Agent 5 — Summarisation Agent (17 Repurposing Sections & Citations)
   │
Phase 9: Agent 6 — Response Generation Agent (Pre-PDF Validation & Citations)
   │
Phase 10: Multi-Agent Pipeline Orchestrator (Sequential Coordination)
   │
Phase 11: AI Model Integration (Gemini 2.5 Flash, Groq, Fast 429 Fallback)
   │
Phase 12: SQLite Persistence & Caching Layer (Sessions, History, SHA-256 Cache)
   │
Phase 13: Flutter–FastAPI REST Integration (PharmalyxApiService, Type-Safe Models)
   │
Phase 14: Cross-Platform Flutter UI (Dashboard, 4-Tab Results, Contradictions, Library)
   │
Phase 15: Multi-Format Export Suite (PDF, CSV, BibTeX, Markdown & Historical Export)
   │
Phase 16: Production Hardening (Test Isolation, Concurrency, Security, Docker, Web Build)
```

Each phase logically built upon the verified foundation of the preceding phase: domain schemas preceded agent development; individual agents preceded the pipeline orchestrator; backend endpoints preceded frontend integration; and core UI preceded export formatters and production deployment hardening.

---

# Complete Pharmalyx Data Flow

```
1. USER QUERY SUBMISSION
   User inputs natural-language research prompt:
   "Assess the repurposing potential of Metformin for Alzheimer's disease."
   │
   ▼
2. FLUTTER HTTP CLIENT
   PharmalyxApiService formats QueryRequest and transmits HTTP POST to /api/v1/query.
   │
   ▼
3. FASTAPI GATEWAY & CACHING
   - Sanitizes session_id and creates session in SQLite.
   - CacheService checks SHA-256 hash of query text + preferences.
   - (If cache hit: returns cached QueryResponse in <50ms).
   │
   ▼
4. AGENT 1: QUERY UNDERSTANDING AGENT (QUA)
   - Extracts: Molecule="Metformin", Indication="Alzheimer's Disease", Intent="drug_repurposing".
   - Outputs: StructuredQuery with MoleculeGrounding and PubMed query string.
   │
   ▼
5. AGENT 2: RETRIEVAL AGENT (RA)
   - Executes concurrent requests:
     * PubMed: Fetches 10 peer-reviewed abstracts via NCBI Entrez XML.
     * ClinicalTrials.gov: Fetches 5 clinical studies via v2 REST API.
     * DrugBank: Fetches monograph DB00331.
   - Deduplicates records and logs source health statuses.
   - Outputs: RetrievedEvidenceSet (16 unified documents).
   │
   ▼
6. AGENT 3: EVIDENCE RANKING AGENT (ERA)
   - Computes composite EQS for all 16 documents:
     EQS = 0.35*Sim + 0.20*IF + 0.15*Rec + 0.15*Cite + 0.15*StudyType
   - Sorts documents by EQS descending.
   - Outputs: RankedDocument[] (RCTs and systematic reviews prioritized).
   │
   ▼
7. AGENT 4: CONTRADICTION DETECTION AGENT (CDA)
   - Extracts outcome claims from top documents.
   - Groups claims by shared entities.
   - Performs pairwise NLI inference and calculates ContraScore.
   - Flags alerts exceeding threshold θ = 0.72 with clinical explanations.
   - Outputs: ContradictionReport.
   │
   ▼
8. AGENT 5: SUMMARISATION AGENT (SA)
   - Synthesizes findings into all 17 standardized drug repurposing sections.
   - Attaches inline citation tags [1], [2] referencing verified document IDs.
   - Validates citation boundaries; activates fast deterministic fallback if LLM is offline.
   - Outputs: EvidenceSummary / SynthesisModel.
   │
   ▼
9. AGENT 6: RESPONSE GENERATION AGENT (RGA)
   - Validates payload completeness (validate_report_for_export).
   - Formats evidence cards with EQS component breakdowns for Flutter rendering.
   - Generates BibTeX and CSV citation rows.
   - Generates follow-up query suggestions.
   - Outputs: QueryResponse.
   │
   ▼
10. SQLITE PERSISTENCE & CACHE STORAGE
    - Saves query turn and investigation result payload to SQLite database.
    - Caches response in query_cache with 24-hour TTL.
    │
    ▼
11. FLUTTER DASHBOARD RENDERING & EXPORT
    - Displays 4-tab interactive results workspace (Synthesis, Evidence Cards, Contradictions, Report Preview).
    - Enables one-click export to PDF, CSV, BibTeX, and Markdown.
```

---

# Pharmalyx Technology Map

| Technology | Category | Where Used | Why Used | Key Architectural Concept |
| :--- | :--- | :--- | :--- | :--- |
| **Flutter SDK** | Frontend Framework | `lib/` | Single codebase cross-platform UI for Web, Desktop, and Mobile | Component-driven reactive UI with material medical styling |
| **Dart** | Programming Language | `lib/` | Client-side reactive logic and model deserialization | Sound null safety, asynchronous Futures, compile-time constants |
| **FastAPI** | Backend Web Framework | `backend/main.py`, `backend/routes/` | High-performance Python ASGI REST API gateway | Native `async/await`, automatic OpenAPI docs, Pydantic integration |
| **Uvicorn** | ASGI Web Server | `backend/` | Production HTTP/1.1 server running FastAPI | High-throughput asynchronous event loop |
| **Pydantic v2** | Data Validation | `backend/models/schemas.py` | Strict data contracts between agents | Rust-compiled type validation, boundary constraints |
| **Google GenAI SDK** | AI / LLM Framework | `backend/services/gemini_service.py` | Official SDK for Gemini 2.5 Flash synthesis | Structured JSON schema generation, embedding vectors |
| **Groq Cloud API** | Alternative LLM | `backend/services/gemini_service.py` | High-speed Llama-3.3 inference failover | Low-latency LPU inference, provider switching |
| **HTTPX** | Async HTTP Client | `backend/agents/retrieval/connectors/` | REST and XML scientific API communication | Connection pooling, async request handling, timeout management |
| **aiosqlite** | Database Driver | `backend/database/`, `backend/services/` | Asynchronous SQLite storage | Non-blocking database I/O within asyncio event loop |
| **SQLite (WAL Mode)** | Relational Database | `backend/data/pharmalyx.db` | Session history, query logs, cache storage | Serverless, zero-configuration, ACID compliant, WAL concurrency |
| **Tenacity** | Fault Tolerance | `backend/services/`, `backend/agents/` | Bounded exponential backoff retries | Resiliency against transient network failures |
| **ThreadPoolExecutor** | Concurrency | `backend/app/agents/ra/service.py` | Parallel multi-source retrieval execution | Concurrent I/O across PubMed, ClinicalTrials, DrugBank |
| **Pytest** | Testing Framework | `backend/tests/` | Automated unit and integration testing | Fixture-based test database isolation |
| **Docker & Compose** | Containerization | `backend/Dockerfile`, `docker-compose.yml` | Reproducible production deployments | Isolated container environment with persistent storage volume |

---

# Pharmalyx — Master Technical Interview Questions

### 1. Project Overview & Architecture
- **Q: What is Pharmalyx and what core problem does it solve?**
  - *Difficulty:* Beginner
  - *What interviewer is testing:* Understanding of product value and problem domain.
  - *Key points:* Automated research intelligence platform aggregating biomedical literature, scoring evidence quality via EQS, detecting contradictions via NLI, and generating 17 structured repurposing sections with zero hallucinated citations.
- **Q: Describe the end-to-end architecture of Pharmalyx.**
  - *Difficulty:* Intermediate
  - *What interviewer is testing:* System-level architectural comprehension.
  - *Key points:* Flutter client communicating over REST to FastAPI backend; 6-agent sequential pipeline (QUA $\rightarrow$ RA $\rightarrow$ ERA $\rightarrow$ CDA $\rightarrow$ SA $\rightarrow$ RGA); SQLite session and cache storage; multi-format export suite.
- **Q: Why was a multi-agent sequential pipeline chosen over an autonomous agent swarm?**
  - *Difficulty:* Advanced
  - *What interviewer is testing:* Architectural trade-off analysis.
  - *Key points:* Sequential pipelines enforce strict Pydantic data contracts, guarantee predictable execution paths, eliminate infinite conversation loops, and provide transparent stage-by-stage debugging.

### 2. Retrieval, Ranking & Contradictions
- **Q: How does the Evidence Quality Score (EQS) work?**
  - *Difficulty:* Intermediate
  - *What interviewer is testing:* Mathematical and algorithmic understanding of evidence ranking.
  - *Key points:* Composite score combining Semantic Similarity (0.35), Journal Impact Factor (0.20), Recency Decay (0.15), Citation Count (0.15), and Study Design Hierarchy (0.15).
- **Q: How does the Contradiction Detection Agent (CDA) spot conflicting evidence?**
  - *Difficulty:* Advanced
  - *What interviewer is testing:* NLP and Natural Language Inference expertise.
  - *Key points:* Extracts outcome claims, groups them by Jaccard entity overlap, runs pairwise NLI classification, calculates $\text{ContraScore} = P(\text{Contradiction}) \times \text{TopicOverlap}$, and flags alerts when $\text{ContraScore} \ge 0.72$.
- **Q: How was the Retrieval Agent optimized for performance in Phase 16?**
  - *Difficulty:* Intermediate
  - *What interviewer is testing:* Concurrency and latency optimization skills.
  - *Key points:* Parallelized PubMed, ClinicalTrials.gov, and DrugBank queries using a `ThreadPoolExecutor`, reducing retrieval latency to ~1.8s (a 1.34x speedup).

### 3. Reliability, Database & Security
- **Q: How does Pharmalyx handle LLM rate limits and quota exhaustion (HTTP 429)?**
  - *Difficulty:* Intermediate
  - *What interviewer is testing:* Fault tolerance and resilience design.
  - *Key points:* `GeminiService.is_retryable_error` excludes 429 from retries to fail fast and immediately activates a rule-based deterministic 17-section synthesis engine.
- **Q: How is test database isolation achieved in pytest?**
  - *Difficulty:* Advanced
  - *What interviewer is testing:* Test automation and database safety practices.
  - *Key points:* A pytest autouse fixture in `conftest.py` generates temporary SQLite database files for test runs, dynamically overriding `SQLITE_DB_PATH` so `pharmalyx.db` remains untouched.
- **Q: What security practices are implemented for production deployment?**
  - *Difficulty:* Intermediate
  - *What interviewer is testing:* Production readiness and web security.
  - *Key points:* `DEBUG` defaults to `False`; CORS parses allowed domains and automatically disables credentials on wildcard origins; API keys are purely environment-variable driven; `.env` and `*.db` files are excluded from Docker contexts.

---

# 30-Second / 2-Minute / 5-Minute Explanations

### 30-Second Explanation (HR / Recruiter)
> "Pharmalyx is an AI-powered pharmaceutical research platform that automates drug repurposing investigations. A researcher enters a drug and disease in natural language, and our 6-agent AI pipeline concurrently searches scientific databases like PubMed and ClinicalTrials.gov, ranks studies based on evidence quality, detects conflicting clinical findings, and synthesizes a complete 17-section research dossier with exportable PDF, CSV, BibTeX, and Markdown reports in seconds."

### 2-Minute Explanation (Technical Interviewer)
> "Pharmalyx is a production-grade full-stack research intelligence system built with Flutter and FastAPI. The core engine is a sequential 6-agent pipeline:
> 1. **QUA** extracts structured molecule grounding and generates MeSH queries.
> 2. **RA** executes concurrent multi-source retrieval across PubMed, ClinicalTrials.gov, and DrugBank.
> 3. **ERA** re-ranks papers using a 5-factor Evidence Quality Score combining vector similarity, journal impact factor, recency, citations, and study methodology weights.
> 4. **CDA** extracts clinical claims, groups them by entity overlap, and runs Natural Language Inference to flag contradictions exceeding a 0.72 threshold.
> 5. **SA** synthesizes 17 standardized repurposing chapters with strict citation validation against retrieved document IDs, backed by a deterministic fallback engine.
> 6. **RGA** enforces pre-export safety gates and formats evidence cards.
>
> All sessions and query responses are asynchronously persisted and cached in SQLite using WAL mode. The system is containerized with Docker, verified with 146 automated tests, and supports one-click report downloads across PDF, CSV, BibTeX, and Markdown."

### 5-Minute Explanation (Deep Technical Architecture Discussion)
> "Pharmalyx was engineered to solve three major failure modes in biomedical AI: entity drift, unweighted evidence quality, and citation hallucinations.
> 
> **Architecture & State Contracts:** We implemented Clean Architecture separating a Flutter client from a Python FastAPI ASGI server. Communication between all 6 agents is governed by immutable Pydantic contracts. QUA locks the primary chemical entity into `MoleculeGrounding`, ensuring downstream agents never hallucinate or drift away from the target drug.
> 
> **Concurrent Multi-Source ETL:** RA queries NCBI Entrez (XML), ClinicalTrials.gov v2 (REST), and DrugBank in parallel using a `ThreadPoolExecutor`. Independent error boundaries ensure that if one third-party service times out, the other sources proceed seamlessly, achieving a measured retrieval latency of ~1.8 seconds.
> 
> **Algorithmic Quality Ranking:** Rather than relying purely on vector cosine similarity, ERA implements our composite Evidence Quality Score ($\text{EQS}$). It incorporates the scientific evidence pyramid by weighting study designs—from Meta-Analyses ($1.00$) down to Case Reports ($0.20$)—alongside normalized journal impact factor, log citation count, and exponential recency decay.
> 
> **NLI Contradiction Detection:** CDA addresses conflicting clinical trials by extracting outcome sentences, clustering them via Jaccard entity overlap, and executing zero-shot NLI inference. If $\text{ContraScore} \ge 0.72$, it generates a contradiction alert with side-by-side claim comparisons.
> 
> **Hallucination-Proof Synthesis & Fallbacks:** SA generates the 17 standardized drug repurposing sections using Google Gemini 2.5 Flash or Groq Cloud. Every bracketed citation is scanned against the retrieved document IDs. If an unauthorized citation is detected or an API quota (HTTP 429) occurs, our fail-fast mechanism activates a deterministic rule-based template engine instantly.
> 
> **Persistence, Testing & Deployment:** SQLite with `aiosqlite` and WAL mode manages multi-turn history, query caching, and cascading deletes. In Phase 16, we achieved 100% test pass rate across 146 tests with dynamic test database isolation, hardened CORS security, compile-time Flutter Web URL injection, and production Docker containerization."

---

# "If They Ask Me How I Built It"

> "I built Pharmalyx systematically across 16 development phases. 
> 
> I started in **Phases 0 and 1** by defining the mathematical formulations for Evidence Quality Scoring and Contradiction Detection, and scaffolding a monorepo with Flutter for the cross-platform frontend and FastAPI for the asynchronous Python backend.
> 
> In **Phases 2 and 3**, I set up the core FastAPI server with CORS and health checks, and defined our Pydantic data models to serve as strict type-safe contracts between all pipeline stages.
> 
> Next, I built the AI agents sequentially from **Phases 4 through 9**:
> - First, the **Query Understanding Agent (QUA)** for entity extraction and MeSH boolean query formulation.
> - Then the **Retrieval Agent (RA)** connecting to PubMed's Entrez XML API and ClinicalTrials.gov.
> - Then the **Evidence Ranking Agent (ERA)** calculating our 5-factor EQS formula.
> - Then the **Contradiction Detection Agent (CDA)** running pairwise Natural Language Inference across clinical claims.
> - Then the **Summarisation Agent (SA)** generating all 17 drug repurposing sections with inline citation validation.
> - And finally the **Response Generation Agent (RGA)** adding pre-PDF export validation gates and evidence card formatting.
> 
> In **Phases 10 and 11**, I connected the agents into an end-to-end `AgentPipeline` orchestrator and integrated the official Google GenAI SDK for Gemini 2.5 Flash, adding fail-fast deterministic fallbacks for API quota exhaustion.
> 
> In **Phase 12**, I implemented asynchronous SQLite persistence using `aiosqlite` with WAL mode for session tracking, cascading deletes, and 24-hour response caching.
> 
> In **Phases 13, 14, and 15**, I integrated the Flutter frontend using `PharmalyxApiService` and Provider state management, built the responsive 4-tab results workspace and Insights Library, and implemented our multi-format export suite for PDF, CSV, BibTeX, and Markdown downloads.
> 
> Finally, in **Phase 16**, I completed production hardening: implementing test database isolation in pytest, parallelizing retrieval across data sources for a 1.34x speedup, hardening CORS and DEBUG settings, configuring compile-time Flutter Web URL injection, and packaging the backend in a production Dockerfile."

---

# Current Limitations

1. **Third-Party Rate Limits:** Free-tier NCBI Entrez API keys limit request throughput to 3–10 requests per second.
2. **LLM Quota Dependencies:** Live LLM multi-agent synthesis depends on external Google AI Studio or Groq Cloud quotas; when exhausted, the system operates in deterministic fallback mode.
3. **DrugBank API Commercial Key:** DrugBank full monograph lookup requires a commercial API key; without it, the system relies on curated reference mappings and PubChem cross-referencing.
4. **Single-Node SQLite Storage:** SQLite is optimized for single-container local deployments; scaling to multi-instance cloud clusters will require migrating to an external PostgreSQL database.
5. **Android Build Local JDK Requirement:** Building Android release APKs locally requires JDK 17/21 due to Gradle 8.12 compatibility.

---

# Future Enhancements

1. **PostgreSQL Migration:** Transition database layer to PostgreSQL with pgvector for cloud-scale horizontal scaling and vector storage.
2. **User Authentication & RBAC:** Implement JWT authentication with role-based access control for institutional research teams.
3. **Distributed Redis Caching:** Replace SQLite query cache with Redis for multi-instance distributed caching.
4. **Asynchronous Background Task Queue:** Integrate Celery or ARQ with Redis for long-running batch pharmaceutical screenings.
5. **Patent Claim NLP Parser:** Deep NLP parser extracting primary claim boundaries from USPTO/EPO full-text patent XMLs.
6. **Automated CI/CD Pipeline:** GitHub Actions workflows for continuous automated testing, container image publishing, and static Web deployment.

---

*Pharmalyx Platform — Master Technical Notes & Study Guide (Phase 0 – Phase 16 Complete).*
