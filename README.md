# PHARMALYX — AI-Powered Pharmaceutical Research Intelligence System

> **Production-Grade Multi-Agent Scientific Research Engine & Cross-Platform Dashboard**  
> Accelerated Biomedical Retrieval, Molecule Grounding, Quality Ranking (EQS), Contradiction Detection (NLI), 17 Repurposing Sections, and Citation-Backed Synthesis.

---

## 📄 Table of Contents

1. [Overview](#1-overview)
2. [Problem Statement](#2-problem-statement)
3. [Project Objective](#3-project-objective)
4. [Key Features](#4-key-features)
5. [System Architecture](#5-system-architecture)
6. [Six-Agent Research Pipeline](#6-six-agent-research-pipeline)
7. [Scientific Data Sources](#7-scientific-data-sources)
8. [Retrieval, Ranking & Contradiction Mathematics](#8-retrieval-ranking--contradiction-mathematics)
9. [The 17 Drug Repurposing Research Sections](#9-the-17-drug-repurposing-research-sections)
10. [Technology Stack](#10-technology-stack)
11. [Application Screens & User Experience](#11-application-screens--user-experience)
12. [Project Structure](#12-project-structure)
13. [End-to-End Query Lifecycle](#13-end-to-end-query-lifecycle)
14. [Installation & Local Setup](#14-installation--local-setup)
15. [Production Deployment & Docker](#15-production-deployment--docker)
16. [Automated Testing & Verification](#16-automated-testing--verification)
17. [Performance & Latency Profile](#17-performance--latency-profile)

---

# 1. OVERVIEW

**Pharmalyx** is a specialized pharmaceutical research intelligence platform engineered for pharmacologists, drug discovery scientists, and clinical research analysts. It transforms complex, natural-language pharmaceutical research queries into comprehensive, citation-backed intelligence dossiers. 

By orchestrating six specialized AI agents, Pharmalyx concurrently searches real scientific databases (NCBI PubMed, ClinicalTrials.gov, and DrugBank), ranks retrieved studies using a multi-factor **Evidence Quality Score (EQS)**, detects conflicting medical claims using **Natural Language Inference (NLI)**, synthesizes findings across **17 standardized drug repurposing sections**, and enables instant report export across **PDF, CSV, BibTeX, and Markdown** formats.

---

# 2. PROBLEM STATEMENT

Biomedical literature is growing exponentially, with over 1.5 million life science papers published annually. Pharmaceutical researchers face significant challenges:
1. **Siloed Databases:** Critical evidence is fragmented across PubMed, clinical trial registries, and pharmacological monographs, requiring tedious manual aggregation.
2. **Variable Evidence Quality:** Published studies range from high-level meta-analyses and double-blind RCTs to observational case reports and in-vitro assays without unified quality scoring.
3. **Hidden Contradictions:** Conflicting clinical trial outcomes, efficacy discrepancies, and opposing safety findings are difficult to identify across hundreds of abstracts.
4. **LLM Hallucinations:** Generic AI models frequently hallucinate fake citations (PMIDs/NCTs), invent non-existent drug indications, or drift away from the target molecule.
5. **Slow Time-to-Insight:** Synthesizing an evidence-based drug repurposing dossier traditionally takes scientific teams weeks of manual reading and formatting.

---

# 3. PROJECT OBJECTIVE

The primary objective of Pharmalyx is to provide a reliable, hallucination-resistant, and mathematically grounded research intelligence system that:
- Enforces strict **Molecule Grounding** across all pipeline agents.
- Queries scientific repositories **concurrently** to minimize latency.
- Ranks evidence objectively based on study design, impact factor, citation count, and recency.
- Automatically flags opposing clinical findings with clear natural-language explanations.
- Generates structured, citation-annotated reports with pre-export validation gates.
- Persists research investigations in a local SQLite database for multi-turn historical review and re-export.

---

# 4. KEY FEATURES

- **Strict Molecule Grounding:** Extracts primary molecule, target indication, patient population, and time horizon upfront, preventing AI entity drift.
- **Concurrent Multi-Source Retrieval:** Queries NCBI PubMed, ClinicalTrials.gov v2, and DrugBank in parallel with independent error boundaries.
- **Evidence Quality Scoring (EQS):** Computes composite quality scores ($0.0 - 1.0$) evaluating semantic relevance, journal impact, exponential recency decay, citation count, and study design hierarchy.
- **Automated Contradiction Detection:** Pairs claims across studies and uses Natural Language Inference (NLI) to flag contradictory evidence when $\text{ContraScore} \ge 0.72$.
- **17 Structured Repurposing Sections:** Standardized dossier covering Executive Summary, Mechanism of Action, Clinical Trials, Patent/IP Landscape, Freedom-to-Operate (FTO), Market Opportunity, and Final Recommendation.
- **Dual LLM Switching:** Seamlessly toggles between Google Gemini 2.5 Flash and Groq Cloud (Llama-3.3-70b) with fast deterministic fallback if quotas are exceeded.
- **Multi-Format Export Suite:** Download research dossiers as publication-grade PDF reports, tabular CSV data, academic BibTeX references, or structured Markdown files.
- **Historical Session Persistence:** Local SQLite database tracks session queries, investigation results, and response caches with cascading delete management.
- **Cross-Platform Flutter UI:** Modern medical design system responsive across Web, Desktop, and Mobile.

---

# 5. SYSTEM ARCHITECTURE

```
┌───────────────────────────────────────────────────────────────────────────────┐
│                              PHARMALYX PLATFORM                               │
│                                                                               │
│  ┌─────────────────────────────┐           ┌────────────────────────────────┐ │
│  │   Flutter Frontend Client   │◄─────────►│     FastAPI Gateway API        │ │
│  │ (Dashboard, Results, Cards) │   REST    │ (POST /api/v1/query, Sessions) │ │
│  └─────────────────────────────┘           └───────────────┬────────────────┘ │
│                                                            │                  │
│                                    ┌───────────────────────▼──────────────┐   │
│                                    │        6-AGENT PIPELINE MANAGER      │   │
│                                    └──┬──────┬──────┬──────┬──────┬───────┘   │
│                                       │      │      │      │      │           │
│                                ┌──────▼─┐  ┌─▼──┐ ┌─▼──┐ ┌─▼──┐ ┌─▼──┐ ┌────▼┐│
│                                │ 1. QUA │  │2.RA│ │3.ERA││4.CDA││5.SA│ │6.RGA││
│                                └────────┘  └─┬──┘ └────┘ └────┘ └────┘ └─────┘│
│                                              │                                │
│                         ┌────────────────────▼─────────────────────────────┐  │
│                         │        CONCURRENT SCIENTIFIC CONNECTORS          │  │
│                         │  ┌──────────┐  ┌──────────────────┐  ┌──────────┐ │  │
│                         │  │  PubMed  │  │ClinicalTrials.gov │  │ DrugBank │ │  │
│                         │  └──────────┘  └──────────────────┘  └──────────┘ │  │
│                         └──────────────────────────────────────────────────┘  │
│                                                            │                  │
│                                    ┌───────────────────────▼──────────────┐   │
│                                    │   SQLite SESSION & CACHE PERSISTENCE │   │
│                                    │         (backend/data/pharmalyx.db)  │   │
│                                    └──────────────────────────────────────┘   │
└───────────────────────────────────────────────────────────────────────────────┘
```

---

# 6. SIX-AGENT RESEARCH PIPELINE

Pharmalyx executes research investigations through six sequential agents, each governed by strict data contracts:

```
  User Query ("Evaluate Montelukast for pediatric asthma")
                  │
                  ▼
   ┌──────────────────────────────┐
   │ 1. Query Understanding (QUA) │ ──► Extracts Molecule Grounding & PubMed Query String
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │    2. Retrieval Agent (RA)   │ ──► Concurrently queries PubMed, CT.gov & DrugBank
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │  3. Evidence Ranking (ERA)   │ ──► Computes composite EQS scores & re-ranks documents
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │4. Contradiction Detection(CDA)──► Extracts claims & performs NLI pairwise verification
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │   5. Summarisation (SA)      │ ──► Synthesizes 17 sections with inline citations [1]
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │ 6. Response Generation (RGA) │ ──► Validates payload & formats evidence cards for UI
   └──────────────┬───────────────┘
                  │
                  ▼
   Flutter UI (Renders Synthesis, Evidence Cards, Contradictions, PDF/CSV/BibTeX/MD Export)
```

### Agent Specifications

| Agent | Module | Input Contract | Core Processing | Output Contract |
| :--- | :--- | :--- | :--- | :--- |
| **1. QUA** (Query Understanding) | `backend/agents/qua/agent.py` | `raw_query`, `user_preferences` | Intent classification, entity extraction, MeSH expansion, PubMed query string construction | `StructuredQuery` with `MoleculeGrounding` |
| **2. RA** (Retrieval Agent) | `backend/agents/retrieval/agent.py` | `StructuredQuery` | Concurrent API calls (PubMed, ClinicalTrials.gov, DrugBank), error handling, deduplication | `RetrievedEvidenceSet` / `RetrievalResult` |
| **3. ERA** (Evidence Ranking) | `backend/agents/ranking/agent.py` | `UnifiedDocument[]`, `StructuredQuery` | Multi-factor EQS scoring, vector similarity, impact factor normalization, study design weighting | `RankedDocument[]` sorted by EQS |
| **4. CDA** (Contradiction Detection) | `backend/agents/contradiction/agent.py` | `RankedDocument[]` | Biomedical entity grouping, claim extraction, NLI pairwise inference, ContraScore calculation | `ContradictionReport` with flagged alerts |
| **5. SA** (Summarisation Agent) | `backend/agents/summarisation/agent.py` | `RankedDocument[]`, `ContradictionReport` | Abstractive 17-section synthesis, citation validation against allowed IDs, evidence strength grading | `EvidenceSummary` / `SynthesisModel` |
| **6. RGA** (Response Generation) | `backend/agents/response/agent.py` | All upstream agent outputs | Pre-export validation check, evidence card formatting, BibTeX citation generation, follow-up query suggestions | `QueryResponse` (complete payload) |

---

# 7. SCIENTIFIC DATA SOURCES

1. **NCBI Entrez PubMed REST API:**
   - Real-time biomedical literature retrieval via `esearch.fcgi` (relevance-sorted PMIDs) and `efetch.fcgi` (structured XML abstracts).
   - Extracts title, abstract, authors, journal, publication year, MeSH terms, and DOI.
   - Recommended: Configure `PUBMED_API_KEY` for higher rate limits (10 requests/second).

2. **ClinicalTrials.gov v2 REST API:**
   - Live clinical trial registry search querying intervention and condition parameters.
   - Extracts NCT ID, study title, trial phase, enrollment count, overall status, primary outcome measures, and lead sponsor.

3. **DrugBank API (Configurable):**
   - Pharmacological drug monograph lookup for approved indications, mechanism of action, pharmacokinetics, and contraindications.
   - Optional: Activated when `DRUGBANK_API_KEY` is provided; falls back gracefully to PubChem cross-referencing and curated reference mappings when unconfigured.

---

# 8. RETRIEVAL, RANKING & CONTRADICTION MATHEMATICS

## 8.1 Evidence Quality Score (EQS)

Retrieved evidence documents are objectively re-ranked using the composite EQS formulation:

$$\text{EQS}(d) = \alpha \cdot \text{Sim}(q,d) + \beta \cdot \text{IF}(d) + \gamma \cdot \text{Rec}(d) + \delta \cdot \text{Cite}(d) + \varepsilon \cdot \text{StudyType}(d)$$

### Component Weights & Normalization:
- $\alpha = 0.35$ — **Semantic Similarity:** Cosine similarity $\text{Sim}(q,d) = \cos(\mathbf{e}_q, \mathbf{e}_d) \in [0, 1]$ between query and document vectors.
- $\beta = 0.20$ — **Journal Impact Factor:** Normalized impact score $\text{IF}(d) \in [0, 1]$ mapped from biomedical journal databases.
- $\gamma = 0.15$ — **Publication Recency Decay:** Exponential decay $\text{Rec}(d) = \exp(-0.1 \times (2026 - \text{year})) \in [0, 1]$.
- $\delta = 0.15$ — **Citation Count:** Log-normalized citation impact $\text{Cite}(d) = \frac{\log(1 + c_d)}{\log(1 + c_{\max})} \in [0, 1]$.
- $\varepsilon = 0.15$ — **Study Methodology Weight:** Evaluates scientific rigor based on the evidence pyramid hierarchy.

### Study Methodology Hierarchy Weights ($\text{StudyType}$):
- **Meta-Analysis:** $1.00$
- **Systematic Review:** $0.90$
- **Randomized Controlled Trial (RCT):** $0.80$
- **Cohort Study:** $0.60$
- **Case-Control Study:** $0.50$
- **Cross-Sectional Study:** $0.40$
- **Narrative Review:** $0.35$
- **In Vitro / Laboratory Study:** $0.30$
- **Computational / AI Study:** $0.25$
- **Case Report:** $0.20$

## 8.2 Contradiction Score (ContraScore)

Contradictions between research claims $c_i$ and $c_j$ from different publications are calculated using:

$$\text{ContraScore}(c_i, c_j) = P(\text{Contradiction} \mid \text{NLI}(c_i, c_j)) \times \text{TopicOverlap}(c_i, c_j)$$

$$\text{TopicOverlap}(c_i, c_j) = \frac{|E(c_i) \cap E(c_j)|}{|E(c_i) \cup E(c_j)|} \quad \text{(Jaccard Entity Similarity)}$$

- **Threshold:** If $\text{ContraScore}(c_i, c_j) \ge 0.72$, a high-risk contradiction alert is generated and highlighted in the dashboard.

---

# 9. THE 17 DRUG REPURPOSING RESEARCH SECTIONS

Every comprehensive intelligence report generates standardized insights across 17 structured sections:

1. **Executive Summary:** High-level strategic overview and repurposing viability summary.
2. **Molecule Overview:** Chemical classification, primary targets, mechanism of action, and pharmacokinetics.
3. **Current Approved Uses:** Regulatory indications, dosage forms, and historical approvals.
4. **Target Indication Analysis:** Disease pathophysiology, unmet burden, and standard of care.
5. **Unmet Medical Need:** Clinical gaps addressed by the repurposed candidate.
6. **Clinical Evidence Synthesis:** Analysis of efficacy and safety findings from peer-reviewed publications with inline citations.
7. **Ongoing / Completed Relevant Trials:** Active and completed studies from ClinicalTrials.gov with phase and NCT identifiers.
8. **Patent / IP Landscape:** Core molecule expiry dates, secondary formulation patents, and exclusivity horizons.
9. **Freedom-to-Operate (FTO) Considerations:** Potential patent thickets, litigation risks, and freedom-to-operate analysis.
10. **Market Opportunity:** Target patient population size, market growth, pricing dynamics, and revenue potential.
11. **Competitive Landscape:** Direct and indirect competitors in the target therapeutic indication.
12. **Regulatory Feasibility:** Optimized approval pathways (e.g. FDA 505(b)(2) vs 505(j) vs 351(a)), required bridging trials, and expected timelines.
13. **Evidence Strength:** Categorical confidence grade (Strong, Moderate, Weak, Insufficient) with justification.
14. **Contradictions & Uncertainties:** Conflicting clinical trial endpoints or safety discrepancies identified by the CDA agent.
15. **Risks and Limitations:** Off-target toxicity, drug-drug interactions, clinical recruitment challenges, and evidence gaps.
16. **Repurposing Opportunity Assessment:** Multi-dimensional matrix combining clinical, commercial, regulatory, and IP viability.
17. **Final Decision & Recommendation:** Strategic `GO`, `GO-WITH-CAUTION`, or `NO-GO` recommendation.

---

# 10. TECHNOLOGY STACK

| Category | Technology | Version | Purpose in Pharmalyx |
| :--- | :--- | :---: | :--- |
| **Frontend UI** | Flutter SDK | `3.19+` | Cross-platform UI framework for Web, Desktop, and Mobile |
| **Language** | Dart | `3.3+` | Client-side reactive state management and rendering |
| **Backend API** | FastAPI | `0.115.0` | High-performance Python ASGI web framework |
| **ASGI Server** | Uvicorn | `0.30.6` | Production HTTP server with async concurrency |
| **LLM Orchestration** | Google GenAI SDK | `1.40.0+` | Official Gemini SDK for live multi-agent synthesis |
| **Alternative LLM** | Groq Cloud | `Llama-3.3` | High-speed alternative LLM provider for rapid inference |
| **Data Retrieval** | HTTPX | `0.27.2` | Async HTTP client for PubMed and ClinicalTrials.gov APIs |
| **Reliability** | Tenacity | `9.0.0` | Bounded retries and exponential backoff error handling |
| **Database** | SQLite + aiosqlite | `0.20.0` | Async relational database for sessions and caching |
| **Validation** | Pydantic | `2.9.2` | Strict data validation and schema serialization |
| **Testing** | Pytest & Flutter Test | `8.4+` | Automated backend and widget test suites |
| **Deployment** | Docker & Compose | `24.0+` | Containerization with persistent SQLite volume mounting |

---

# 11. APPLICATION SCREENS & USER EXPERIENCE

The Flutter frontend provides a modern, intuitive research environment:

- **Command Center Dashboard:** Quick-launch intelligence hub with recent investigations, quick queries, and platform metrics.
- **New Investigation / Query Input:** Natural language research prompt interface with configurable verbosity and preferences.
- **Analysis Progress Screen:** Visual step-by-step indicator tracking live agent progression (QUA $\rightarrow$ RA $\rightarrow$ ERA $\rightarrow$ CDA $\rightarrow$ SA $\rightarrow$ RGA).
- **Investigation Results Screen:** Multi-tab analytical workspace:
  - *Synthesis Tab:* 17-section structured dossier with collapsible categories and inline citation tags.
  - *Evidence Cards Tab:* Ranked list of retrieved studies displaying EQS score badges, publication years, study designs, and PubMed/NCT IDs.
  - *Contradictions Tab:* Highlighted contradiction alerts with side-by-side claim comparisons and NLI explanations.
  - *Report Preview Tab:* Formatted preview of the final research report with download actions.
- **Unified Export Menu:** Direct export to **PDF**, **CSV**, **BibTeX**, and **Markdown** formats.
- **Insights Library:** Historical archive of previous research sessions with search filtering, detail inspection, and re-export capability.
- **Settings Screen:** LLM provider toggles, API key status indicators, and backend connectivity diagnostics.

---

# 12. PROJECT STRUCTURE

```
Pharmalyx/
├── README.md                           # Master project documentation
├── DEPLOYMENT.md                       # Complete production deployment guide
├── docker-compose.yml                  # Docker container specification
├── pubspec.yaml                        # Flutter package configuration
├── .env.example                        # Frontend environment template
│
├── backend/                            # Python FastAPI 6-Agent AI Pipeline
│   ├── Dockerfile                      # Production backend container definition
│   ├── .dockerignore                   # Container build exclusions
│   ├── .env.example                    # Backend environment template
│   ├── main.py                         # FastAPI ASGI entry point & CORS configuration
│   ├── config.py                       # Application settings & security defaults
│   ├── requirements.txt                # Python dependencies
│   │
│   ├── data/                           # Persistent storage
│   │   └── pharmalyx.db                # SQLite database (sessions, queries, cache)
│   │
│   ├── models/                         # Data contracts & Pydantic schemas
│   │   └── schemas.py                  # Grounding, 17 sections, and validation schemas
│   │
│   ├── database/                       # Database access layer
│   │   ├── connection.py               # Async SQLite connection pool
│   │   └── repository.py               # Session & query persistence queries
│   │
│   ├── services/                       # Business logic services
│   │   ├── gemini_service.py           # Unified LLM provider (Gemini & Groq)
│   │   ├── session_service.py          # Session lifecycle manager
│   │   └── cache_service.py            # Response caching & key generation
│   │
│   ├── agents/                         # The 6 specialized AI agents
│   │   ├── qua/agent.py                # Agent 1: Query Understanding Agent
│   │   ├── retrieval/agent.py          # Agent 2: Retrieval Agent (Multi-source)
│   │   ├── retrieval/connectors/       # PubMed, ClinicalTrials, DrugBank connectors
│   │   ├── ranking/agent.py            # Agent 3: Evidence Ranking Agent (EQS)
│   │   ├── contradiction/agent.py      # Agent 4: Contradiction Detection Agent (NLI)
│   │   ├── summarisation/agent.py      # Agent 5: Summarisation Agent (17 sections)
│   │   └── response/agent.py           # Agent 6: Response Generation Agent
│   │
│   ├── orchestrator/                   # Pipeline management
│   │   └── pipeline.py                 # End-to-end agent workflow coordinator
│   │
│   ├── routes/                         # REST API endpoints
│   │   ├── query.py                    # Query execution & session endpoints
│   │   └── export.py                   # PDF validation, CSV, and BibTeX endpoints
│   │
│   └── tests/                          # Automated backend test suite
│       ├── conftest.py                 # Isolated test database fixture
│       ├── test_api.py                 # Integration API tests
│       ├── test_config_security.py     # CORS and DEBUG configuration tests
│       ├── test_database_sessions.py   # SQLite persistence & session CRUD tests
│       ├── test_era.py                 # EQS ranking formula tests
│       ├── test_cda.py                 # Contradiction detection tests
│       ├── test_qua.py                 # Intent & entity extraction tests
│       ├── test_ra.py                  # Concurrent retrieval & resilience tests
│       ├── test_sa.py                  # 17-section synthesis tests
│       └── test_rga.py                 # Response formatting & validation tests
│
└── lib/                                # Flutter Mobile & Web Application
    ├── main.dart                       # Flutter entry point & route definitions
    │
    ├── models/                         # Client-side data models
    │   └── research_models.dart        # Query response, evidence card, and alert models
    │
    ├── services/                       # API integration
    │   └── pharmalyx_api_service.dart  # Configurable HTTP client with fallback priority
    │
    ├── providers/                      # State management
    │   └── app_state.dart              # Application state and investigation store
    │
    ├── screens/                        # UI screens
    │   ├── command_center_screen.dart  # Main dashboard
    │   ├── new_investigation_screen.dart # Query input screen
    │   ├── analysis_progress_screen.dart# Agent progress screen
    │   ├── investigation_results_screen.dart # 4-tab results screen
    │   ├── report_preview_screen.dart  # Report preview & export screen
    │   ├── insights_library_screen.dart# Historical investigations screen
    │   └── settings_screen.dart        # Configuration & diagnostics screen
    │
    └── utils/                          # Cross-platform helper utilities
        ├── markdown_report_generator.dart # Client-side 17-section Markdown generator
        ├── pdf_download_helper.dart    # Cross-platform PDF downloader
        └── text_download_helper.dart   # Cross-platform CSV/BibTeX/MD downloader
```

---

# 13. END-TO-END QUERY LIFECYCLE

```
1. USER QUERY SUBMISSION
   User submits natural-language query:
   "Assess the repurposing potential of Metformin for Alzheimer's disease."

2. FLUTTER CLIENT DISPATCH
   Flutter client sends HTTP POST request to /api/v1/query.

3. CACHE & SESSION REGISTRATION
   FastAPI creates a session entry in SQLite and checks the 24-hour response cache.

4. STEP 1: QUERY UNDERSTANDING (QUA)
   Extracts: Molecule="Metformin", Indication="Alzheimer's Disease", Intent="drug_repurposing".
   Generates MeSH-expanded query: '"Metformin"[TIAB] AND "Alzheimer"[TIAB]'.

5. STEP 2: CONCURRENT RETRIEVAL (RA)
   Concurrently dispatches parallel requests:
   - PubMed: Fetches 10 peer-reviewed abstracts via NCBI Entrez.
   - ClinicalTrials.gov: Fetches 5 active/completed clinical studies.
   - DrugBank: Retrieves standard monograph DB00331.
   Aggregates and deduplicates into 16 unique candidate evidence records.

6. STEP 3: EVIDENCE RANKING (ERA)
   Computes composite EQS for all 16 records.
   Ranks RCTs and high-impact meta-analyses to the top of the evidence set.

7. STEP 4: CONTRADICTION DETECTION (CDA)
   Extracts claims across documents, runs NLI pairwise comparison, and flags any opposing outcome claims.

8. STEP 5: 17-SECTION SUMMARISATION (SA)
   Synthesizes findings into 17 standardized sections with inline citations mapped to verified document IDs.

9. STEP 6: RESPONSE GENERATION (RGA)
   Runs pre-export safety validation and formats evidence cards with EQS breakdowns.

10. PERSISTENCE & CLIENT DISPLAY
    Saves complete investigation to SQLite database.
    Flutter dashboard displays interactive tabs and enables instant PDF, CSV, BibTeX, and Markdown exports.
```

---

# 14. INSTALLATION & LOCAL SETUP

### Prerequisites
- Python 3.10, 3.11, or 3.12
- Flutter SDK 3.19+ (Dart 3.3+)
- Git

### 1. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create and activate Python virtual environment
python -m venv venv

# Linux / macOS
source venv/bin/activate
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Create local environment configuration
cp .env.example .env
```

Edit `backend/.env` with your API keys:
```env
USE_GEMINI=true
GEMINI_API_KEY=your_gemini_api_key_here
PUBMED_API_KEY=your_pubmed_api_key_here
DEBUG=true
```

Start the backend development server:
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
- Interactive OpenAPI Swagger Docs: `http://localhost:8000/docs`
- Health Check Endpoint: `http://localhost:8000/api/v1/health`

### 2. Frontend Setup

In a new terminal:
```bash
# Return to repository root
cd ..

# Install Flutter dependencies
flutter pub get

# Launch Flutter Web application in Chrome
flutter run -d chrome
```

---

# 15. PRODUCTION DEPLOYMENT & DOCKER

> 📌 **For detailed production procedures, security checklists, and Android release preparation, see [DEPLOYMENT.md](DEPLOYMENT.md).**

### 1. Docker Compose Backend Deployment

```bash
# Launch containerized backend with persistent SQLite storage
docker compose up -d

# View real-time container logs
docker compose logs -f

# Stop container
docker compose down
```

### 2. Flutter Web Production Build

Build the static web client with compile-time backend URL configuration:
```bash
flutter build web --release --dart-define=API_BASE_URL=https://api.pharmalyx.example.com
```
- Output files are generated in `build/web/` for deployment to any static hosting provider (Nginx, AWS S3/CloudFront, Cloudflare Pages, Firebase Hosting).

---

# 16. AUTOMATED TESTING & VERIFICATION

Pharmalyx includes a complete automated testing suite with **100% test pass rate**:

### Frontend Test Verification
```bash
# Analyze code for errors and linting issues
flutter analyze

# Execute Flutter unit and widget tests
flutter test
```

### Backend Test Verification
```bash
cd backend

# Run full pytest suite with isolated test databases
pytest tests -v
```

*Note: The backend pytest suite dynamically spins up per-session isolated temporary databases via `conftest.py`, ensuring `backend/data/pharmalyx.db` is never modified during test execution.*

---

# 17. PERFORMANCE & LATENCY PROFILE

Empirical benchmarks measured across test investigations:

| Pipeline Stage / Mode | Execution Time | Description |
| :--- | :---: | :--- |
| **Concurrent Multi-Source Retrieval** | **~1.8 seconds** | Parallelized PubMed + ClinicalTrials.gov + DrugBank queries |
| **Deterministic Fallback / Cache Mode** | **~1–4 seconds** | Complete 17-section analysis with rule-based synthesis |
| **Live LLM Multi-Agent Synthesis** | **~15–30 seconds** | Full Gemini 2.5 Flash / Groq LLM reasoning, NLI inference, and generation |

---

*Pharmalyx Platform — AI-Powered Pharmaceutical Research Intelligence.*
