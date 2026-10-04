# Pharmalyx — Complete Project File Map & Technical Architecture

This document provides a comprehensive directory listing and file-by-file specification for every source file in the **Pharmalyx** platform.

---

## 📁 Repository Directory Structure

```
Pharmalyx/ (Pharmalyx Platform)
├── README.md                           # Master product & architecture documentation
├── PROJECT_FILE_MAP.md                 # Complete file-by-file technical reference
├── pubspec.yaml                        # Flutter package dependencies & assets
├── analysis_options.yaml               # Dart lint rules and static analysis config
├── .env.example                        # Template environment variables
├── .gitignore                          # Git exclude patterns
├── start_backend.sh                    # One-command backend startup script
│
├── backend/                            # Python FastAPI 6-Agent AI Pipeline
│   ├── main.py                         # FastAPI ASGI entry point, CORS & lifecycle
│   ├── config.py                       # Pydantic Settings, env loader & provider flags
│   ├── requirements.txt                # Python backend dependencies
│   ├── .env.example                    # Backend environment template
│   │
│   ├── models/
│   │   ├── __init__.py                 # Python package init
│   │   └── schemas.py                  # Strict Pydantic contracts (MoleculeGrounding, 17 sections, validation)
│   │
│   ├── services/
│   │   ├── __init__.py                 # Python package init
│   │   ├── gemini_service.py           # Unified LLM Service (Gemini & Groq switching & fallback)
│   │   ├── session_service.py          # SQLite session persistence & history memory
│   │   └── cache_service.py            # SQLite response caching & TTL manager
│   │
│   ├── agents/
│   │   ├── __init__.py                 # Python package init
│   │   ├── qua/
│   │   │   ├── __init__.py             # Python package init
│   │   │   └── agent.py                # Agent 1: Query Understanding Agent (Molecule Grounding)
│   │   ├── retrieval/
│   │   │   ├── __init__.py             # Python package init
│   │   │   ├── agent.py                # Agent 2: Retrieval Agent (Multi-source + status map)
│   │   │   └── connectors/
│   │   │       ├── __init__.py         # Python package init
│   │   │       ├── pubmed.py           # NCBI Entrez PubMed XML API connector
│   │   │       ├── clinicaltrials.py   # ClinicalTrials.gov v2 REST API connector
│   │   │       └── drugbank.py         # DrugBank API connector & fallback
│   │   ├── ranking/
│   │   │   ├── __init__.py             # Python package init
│   │   │   └── agent.py                # Agent 3: Evidence Ranking Agent (EQS formula)
│   │   ├── contradiction/
│   │   │   ├── __init__.py             # Python package init
│   │   │   └── agent.py                # Agent 4: Contradiction Detection Agent (NLI & ContraScore)
│   │   ├── summarisation/
│   │   │   ├── __init__.py             # Python package init
│   │   │   └── agent.py                # Agent 5: Summarisation Agent (17 Repurposing Sections)
│   │   └── response/
│   │       ├── __init__.py             # Python package init
│   │       └── agent.py                # Agent 6: Response Generation Agent (Assembly & Pre-PDF Validation)
│   │
│   ├── orchestrator/
│   │   ├── __init__.py                 # Python package init
│   │   └── pipeline.py                 # 6-Agent sequential pipeline execution manager
│   │
│   ├── routes/
│   │   ├── __init__.py                 # Python package init
│   │   ├── query.py                    # FastAPI research query & session endpoints
│   │   └── export.py                   # FastAPI BibTeX, CSV & PDF pre-validation endpoints
│   │
│   ├── tests/
│   │   ├── __init__.py                 # Python package init
│   │   └── test_api.py                 # Pytest suite for FastAPI backend (6 integration tests)
│   │
│   └── data/
│       └── pharmalyx.db                # SQLite database (sessions & API cache)
│
└── lib/                                # Flutter Mobile & Web Client
    ├── main.dart                       # Flutter entry point & route definitions
    │
    ├── theme/
    │   └── app_theme.dart              # Global medical light design system & theme
    │
    ├── models/
    │   ├── agent_config.dart           # Legacy agent configuration model
    │   └── research_models.dart        # Flutter Dart models for Pharmalyx response
    │
    ├── services/
    │   ├── gemini_service.dart         # Direct Flutter Gemini API client (legacy)
    │   └── pharmalyx_api_service.dart  # HTTP API client to Python backend
    │
    ├── providers/
    │   ├── app_state.dart              # Main Provider state manager (Pharmalyx + Legacy)
    │   └── app_state2.dart             # Secondary state implementation reference
    │
    ├── config/
    │   └── agents.dart                 # Pre-configured agent definitions
    │
    └── screens/
        ├── onboarding_screen.dart      # Welcome & getting started onboarding
        ├── login_screen.dart           # Glassmorphic user session login
        ├── main_shell_screen.dart      # 5-tab main navigation shell
        ├── command_center_screen.dart  # Main Intelligence Hub dashboard
        ├── research_chat_screen.dart   # Conversational research screen (Pharmalyx)
        ├── evidence_results_screen.dart# Sortable Evidence Cards screen with EQS
        ├── contradiction_detail_screen.dart # Contradictions analysis screen
        ├── new_investigation_screen.dart # Custom agent selection & query form
        ├── analysis_progress_screen.dart# Visual step-by-step progress timeline
        ├── investigation_results_screen.dart # Tabbed multi-domain results
        ├── insights_library_screen.dart # Saved research reports library
        ├── activity_screen.dart        # Real-time system activity log
        ├── report_preview_screen.dart  # Executive report preview & PDF exporter
        └── settings_screen.dart        # API key & model settings
```

---

## 📑 Detailed File-by-File Reference

### 1. Root Workspace Configuration & Scripts

- [README.md](file:///home/Sohan/PROJECTS/Pharmalyx/README.md): Primary product reference manual detailing capabilities, architecture diagrams, mathematical equations, setup instructions, and workflows.
- [PROJECT_FILE_MAP.md](file:///home/Sohan/PROJECTS/Pharmalyx/PROJECT_FILE_MAP.md): Detailed technical reference listing every file and its exact responsibility across backend and frontend.
- [pubspec.yaml](file:///home/Sohan/PROJECTS/Pharmalyx/pubspec.yaml): Flutter package manifest defining project dependencies (`provider`, `http`, `flutter_markdown`, `font_awesome_flutter`, `url_launcher`, `pdf`), assets, and environment files.
- [start_backend.sh](file:///home/Sohan/PROJECTS/Pharmalyx/start_backend.sh): Executable shell script that creates/activates Python `venv`, verifies `.env`, and launches the FastAPI Uvicorn server on port 8000.
- [.env.example](file:///home/Sohan/PROJECTS/Pharmalyx/.env.example): Environment variable template containing `GEMINI_API_KEY`, `GROQ_API_KEY`, `PUBMED_API_KEY`, `DRUGBANK_API_KEY`, and LLM toggles (`USE_GEMINI`, `USE_GROQ`).

---

### 2. Python FastAPI Backend (`backend/`)

#### Core Application & Configuration
- [backend/main.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/main.py): ASGI entry point for FastAPI. Configures CORS middleware for cross-origin Flutter requests, manages SQLite database lifecycle events, and mounts query and export API routers.
- [backend/config.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/config.py): Central settings container using `pydantic-settings`. Loads environment variables for API keys, model choices (`gemini-2.5-flash`, `llama-3.3-70b-versatile`), and provider switches (`USE_GEMINI`, `USE_GROQ`).
- [backend/requirements.txt](file:///home/Sohan/PROJECTS/Pharmalyx/backend/requirements.txt): Python dependencies including `fastapi`, `uvicorn`, `httpx`, `google-generativeai`, `pydantic`, `tenacity`, `numpy`, and `aiosqlite`.

#### Data Models (`backend/models/`)
- [backend/models/schemas.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/models/schemas.py): Strict Pydantic contracts enforcing `MoleculeGrounding`, source provenance (`is_simulated`), 17 Repurposing sections (`EvidenceSummary`), `SourceStatus` health metrics, and PDF pre-validation (`ReportValidationResult`).

#### Core Services (`backend/services/`)
- [backend/services/gemini_service.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/services/gemini_service.py): Unified LLM wrapper supporting both **Google Gemini** and **Groq** APIs. Routes requests dynamically based on `USE_GEMINI` and `USE_GROQ` flags, with fallback mechanisms, retry exponential backoff, JSON parsing repair, and embedding generation.
- [backend/services/session_service.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/services/session_service.py): Async SQLite service managing multi-turn research sessions, storing last 10 messages of conversation history per session.
- [backend/services/cache_service.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/services/cache_service.py): Async SQLite response caching service with TTL support to prevent unnecessary external API hits.

#### 6-Agent AI Pipeline (`backend/agents/`)
- [backend/agents/qua/agent.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/qua/agent.py): **Agent 1 (Query Understanding Agent)**. Extracts `MoleculeGrounding` (`primary_molecule`, `target_indication`, `patient_population`, `therapy_area`, `geography`, `time_horizon`), classifies intent (7 classes), expands MeSH terms, and constructs formatted PubMed query strings.
- [backend/agents/retrieval/agent.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/retrieval/agent.py): **Agent 2 (Retrieval Agent)**. Orchestrates parallel document retrieval across PubMed, ClinicalTrials.gov, and DrugBank, tracks source status (`SourceStatus.SUCCESS`, `UNAVAILABLE`, `EMPTY`, `ERROR`), computes molecule relevance, and deduplicates.
- [backend/agents/retrieval/connectors/pubmed.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/retrieval/connectors/pubmed.py): Connector for NCBI Entrez API using `esearch.fcgi` and `efetch.fcgi` with XML parsing.
- [backend/agents/retrieval/connectors/clinicaltrials.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/retrieval/connectors/clinicaltrials.py): Connector for ClinicalTrials.gov v2 REST API.
- [backend/agents/retrieval/connectors/drugbank.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/retrieval/connectors/drugbank.py): Connector for DrugBank API with graceful fallback when key is unconfigured.
- [backend/agents/ranking/agent.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/ranking/agent.py): **Agent 3 (Evidence Ranking Agent)**. Computes composite Evidence Quality Scores (EQS) integrating cosine semantic similarity, journal impact factor, publication recency, citation count, and study design hierarchy.
- [backend/agents/contradiction/agent.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/contradiction/agent.py): **Agent 4 (Contradiction Detection Agent)**. Extracts claim sentences, groups claims by shared entities, performs NLI pairwise inference, calculates `ContraScore`, and generates conflict explanations.
- [backend/agents/summarisation/agent.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/summarisation/agent.py): **Agent 5 (Summarisation Agent)**. Synthesises evidence across all 17 drug repurposing sections with inline citations `[1]`, key findings, and evidence strength assessment.
- [backend/agents/response/agent.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/agents/response/agent.py): **Agent 6 (Response Generation Agent)**. Assembles final research payload, evidence cards, contradiction alerts, follow-up suggestions, BibTeX citations, and executes pre-PDF export validation.

#### Orchestrator & API Routes (`backend/orchestrator/` & `backend/routes/`)
- [backend/orchestrator/pipeline.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/orchestrator/pipeline.py): Pipeline execution manager coordinating sequential agent execution QUA -> RA -> ERA -> CDA -> SA -> RGA with precise timing metrics and source health indicators.
- [backend/routes/query.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/routes/query.py): FastAPI router for `/api/v1/query`, `/api/v1/sessions`, and `/api/v1/health`.
- [backend/routes/export.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/routes/export.py): FastAPI router for pre-PDF export validation (`/api/v1/export/validate`) and downloading citations in CSV and BibTeX formats.
- [backend/tests/test_api.py](file:///home/Sohan/PROJECTS/Pharmalyx/backend/tests/test_api.py): Pytest integration test suite validating backend endpoints, health checks, session lifecycles, PDF validation, CSV/BibTeX export, and pipeline execution.

---

### 3. Flutter Frontend (`lib/`)

#### Entry & Theme
- [lib/main.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/main.dart): Flutter application entry point, Provider initialization, `.env` loader, and named route table.
- [lib/theme/app_theme.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/theme/app_theme.dart): Medical light design system defining brand colors (Teal `#00C4B4`, Royal Blue `#0056D2`), Typography (Outfit), custom cards, inputs, and gradients.

#### State & Services (`lib/providers/` & `lib/services/`)
- [lib/providers/app_state.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/providers/app_state.dart): Primary `ChangeNotifier` state manager handling user configuration, Pharmalyx backend API requests, conversational message history, and legacy agent fallback.
- [lib/services/pharmalyx_api_service.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/services/pharmalyx_api_service.dart): HTTP client calling FastAPI backend endpoints (`/api/v1/query`, `/api/v1/health`).
- [lib/models/research_models.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/models/research_models.dart): Dart models matching backend JSON schemas (`PharmalyxQueryResponse`, `PharmalyxEvidenceCard`, `PharmalyxContradictionAlert`, `EQSComponents`).

#### User Interface Screens (`lib/screens/`)
- [lib/screens/main_shell_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/main_shell_screen.dart): Bottom navigation shell containing Home, Research, Library, Activity, and Settings tabs.
- [lib/screens/command_center_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/command_center_screen.dart): Intelligence Hub dashboard with Market Pulse metrics, Live Feed updates, and Pharmalyx launch card.
- [lib/screens/research_chat_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/research_chat_screen.dart): Primary conversational research interface with live step-by-step 6-agent progress cards, Markdown synthesis, evidence strength pills, and suggested follow-ups.
- [lib/screens/evidence_results_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/evidence_results_screen.dart): Ranked Evidence Cards view with EQS breakdown modal, source filtering (PubMed, ClinicalTrials, DrugBank), and external links.
- [lib/screens/contradiction_detail_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/contradiction_detail_screen.dart): Contradiction analysis view displaying side-by-side claim comparison, `ContraScore` gauges, and AI Analyst explanations.
- [lib/screens/new_investigation_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/new_investigation_screen.dart): Form for creating custom agent investigations.
- [lib/screens/analysis_progress_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/analysis_progress_screen.dart): Visual agent execution timeline.
- [lib/screens/investigation_results_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/investigation_results_screen.dart): Tabbed investigation results viewer.
- [lib/screens/insights_library_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/insights_library_screen.dart): Library of saved research reports.
- [lib/screens/report_preview_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/report_preview_screen.dart): Executive report viewer with PDF export capabilities.
- [lib/screens/settings_screen.dart](file:///home/Sohan/PROJECTS/Pharmalyx/lib/screens/settings_screen.dart): Settings screen for API keys and model selection.
