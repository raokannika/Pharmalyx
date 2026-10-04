# PHASE 1 — UNDERSTAND THE PROJECT

## 1. What problem is this project solving?
In pharmaceutical research and drug discovery, evaluating whether an existing approved or experimental drug can be **repurposed** for a new therapeutic indication (e.g., evaluating *Montelukast* for *pediatric asthma* or *Metformin* for *NAFLD*) is a labor-intensive, time-consuming process. 

Researchers must manually search across multiple disparate biomedical databases (PubMed for academic literature, ClinicalTrials.gov for active/completed clinical trials, DrugBank for pharmacology and drug interactions, patent registries for intellectual property), cross-reference claims, resolve conflicting evidence between studies, and synthesize findings into an executive report.

**Pharmalyx / Pharmalyx** solves this problem by automating pharmaceutical research intelligence through a **6-agent AI pipeline**. It extracts structured intent, queries external scientific databases concurrently, ranks evidence using a mathematically sound quality score, detects contradictions between published claims using Natural Language Inference (NLI), and synthesizes a 17-section drug repurposing intelligence report.

---

## 2. Who would use it?
* **Pharmacologists & Drug Discovery Scientists**: Seeking to evaluate off-label mechanisms, target pathways, and novel indications for existing molecules.
* **Clinical Research Organizations (CROs) & Medical Directors**: Assessing existing clinical trial evidence, endpoints, and trial phase distributions.
* **Biotech Business Development & IP Analysts**: Investigating patent expiry timelines, Freedom-To-Operate (FTO) barriers, and commercial market opportunity.
* **Pharmaceutical Regulatory Affairs Officers**: Checking regulatory feasibility pathways (e.g., FDA 505(b)(2) vs 505(j)).

---

## 3. What happens when a user enters a research query?
1. The user types a natural language query in the Flutter mobile/web UI (e.g., *"Evaluate the repurposing potential of Montelukast for pediatric asthma"*).
2. Flutter sends an HTTP `POST` request with the JSON payload to the FastAPI backend (`/api/v1/query`).
3. The FastAPI endpoint delegates execution to the `AgentPipeline` orchestrator.
4. The 6 AI agents run sequentially:
   - **Agent 1 (QUA)** anchors the query context (*Molecule Grounding*: `Montelukast`, Target Indication: `Pediatric Asthma`).
   - **Agent 2 (RA)** queries PubMed, ClinicalTrials.gov, and DrugBank concurrently.
   - **Agent 3 (ERA)** ranks retrieved documents by calculating a composite **Evidence Quality Score (EQS)** based on semantic similarity, journal impact factor, recency, citations, and study methodology.
   - **Agent 4 (CDA)** extracts claim sentences, groups them by shared entity, and uses Gemini NLI to calculate a **ContraScore** to detect contradictory evidence.
   - **Agent 5 (SA)** synthesizes all ranked evidence into a 17-section structured research summary.
   - **Agent 6 (RGA)** formats the final Markdown response, generates UI evidence cards, contradiction badges, follow-up suggestions, BibTeX citations, CSV rows, and performs pre-export PDF validation.
5. FastAPI returns the validated `QueryResponse` JSON payload back to Flutter, which updates `AppState` and renders interactive cards, contradiction alerts, and report previews.

---

## 4. What does the system return?
The backend returns a comprehensive `QueryResponse` object containing:
* **Molecule Grounding Anchors**: Canonical drug name (`Montelukast`), identified flag (`true`), target indication (`Pediatric Asthma`).
* **Executive & Clinical Synthesis**: Full Markdown text structured into 17 repurposing sections.
* **Evidence Cards**: Top-ranked papers with individual EQS scores, study design badges, citations, and links to PubMed / ClinicalTrials.gov.
* **Contradiction Alerts**: High-severity alerts highlighting conflicting claims between studies with NLI confidence scores and PhD-level explanations.
* **Structured Evidence Summary**: 17 distinct sections (Executive Summary, Molecule Overview, Patent/IP Landscape, Market Opportunity, Regulatory Feasibility, Final Decision GO/NO-GO).
* **Export Payload**: Formatted BibTeX text string, structured CSV rows, and PDF validation warnings.

---

## 5. What makes this different from simply calling an LLM?
Simply passing a query like *"Summarize Montelukast for asthma"* to ChatGPT or standard Gemini has severe drawbacks:
1. **Hallucination & Molecule Drift**: General LLMs lose context in long conversations or fabricate non-existent clinical trials, PMIDs, and drug mechanisms.
2. **Lack of Real-Time Scientific Provenance**: General LLMs rely on static training cutoff data and cannot query current PubMed literature or active 2025/2026 ClinicalTrials.gov entries.
3. **No Mathematical Evidence Ranking**: LLMs cannot objectively weight an RCT or Meta-Analysis higher than an in-vitro case report using a reproducible formula like EQS.
4. **No Formal Contradiction Detection**: Standard LLMs average out conflicting scientific findings instead of explicitly pairing opposing claims and measuring NLI contradiction probability ($P(\text{Contradiction})$).
5. **Unstructured Output**: Direct LLM calls return unconstrained text rather than strictly typed, pre-validated JSON matching Pydantic contracts.

---

## 6. Major Components
* **Frontend (Flutter / Dart)**: Mobile/Web application (`lib/`) featuring a Command Center, Research Chat UI, Evidence Card views, Contradiction Details, and Report Preview screen. Uses `provider` for state management (`AppState`).
* **Backend API (FastAPI / Python)**: Production ASGI web service (`backend/main.py`) handling routing, request validation via Pydantic schemas, lifespan management, and CORS middleware.
* **Orchestrator (`backend/orchestrator/pipeline.py`)**: Central pipeline driver managing sequential data flow between all 6 agents.
* **6 Specialized AI Agents (`backend/agents/`)**:
  - `qua`: Query Understanding Agent
  - `retrieval`: Retrieval Agent & API Connectors
  - `ranking`: Evidence Ranking Agent
  - `contradiction`: Contradiction Detection Agent
  - `summarisation`: Summarisation Agent
  - `response`: Response Generation Agent
* **LLM & Embedding Service (`backend/services/gemini_service.py`)**: Unified wrapper supporting Google Gemini (`gemini-2.5-flash`, `text-embedding-004`) and Groq (`llama-3.3-70b-versatile`) with exponential backoff retries via `tenacity`.
* **Database & Persistence (`backend/services/session_service.py` & `cache_service.py`)**: SQLite database (`pharmalyx.db`) storing multi-turn chat history (`sessions` table) and external API responses (`api_cache` table).

---

## 7. Technologies Used and Rationale

| Technology | Category | Why Chosen / Rationale in Code |
| :--- | :--- | :--- |
| **Python 3.10+** | Backend Language | Dominant ecosystem for AI/LLM integrations, data science libraries (`numpy`), and async web frameworks. |
| **FastAPI** | Web Framework | High-performance async ASGI framework with built-in OpenAPI docs (`/docs`), Pydantic validation, and dependency injection. |
| **Flutter / Dart** | Frontend Framework | Cross-platform framework providing a single codebase for Android, iOS, Web, and Desktop UI rendering. |
| **SQLite (`aiosqlite`)** | Database | Embedded zero-configuration SQL database ideal for lightweight local caching and session storage without external DB servers. |
| **Pydantic v2** | Data Validation | Enforces strict schema contracts across all agent inputs/outputs, preventing bad LLM JSON from crashing downstream code. |
| **Google Gemini API** | Primary LLM Provider | Fast inference (`gemini-2.5-flash`), native JSON mode, and high-quality vector embeddings (`text-embedding-004`). |
| **Groq API** | Secondary LLM Provider | Ultra-low latency LPU inference serving `llama-3.3-70b-versatile` as an optional fallback provider. |
| **httpx** | Async HTTP Client | Non-blocking HTTP client supporting async request pooling, timeouts, and headers for NCBI and ClinicalTrials APIs. |
| **Tenacity** | Resiliency Library | Declarative retry decorator handling exponential backoff when external APIs rate-limit or timeout. |
| **NumPy** | Mathematics | High-speed vector calculations for cosine similarity in vector embedding matching. |

---

## Architecture Diagram (Actual Implementation)

```
[ User Input in Flutter App ]
             │
             ▼
┌───────────────────────────────────────────────────────────┐
│                      FLUTTER FRONTEND                     │
│  lib/screens/research_chat_screen.dart                     │
│  lib/providers/app_state.dart                             │
│  lib/services/pharmalyx_api_service.dart                 │
└────────────────────────────┬──────────────────────────────┘
                             │ HTTP POST /api/v1/query (JSON)
                             ▼
┌───────────────────────────────────────────────────────────┐
│                     FASTAPI BACKEND                       │
│  backend/main.py (CORS Middleware, Lifespan)              │
│  backend/routes/query.py (Pydantic QueryRequest check)   │
└────────────────────────────┬──────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────┐
│                 AGENT PIPELINE ORCHESTRATOR               │
│  backend/orchestrator/pipeline.py                         │
└────────────────────────────┬──────────────────────────────┘
                             │
     ┌───────────────────────┼───────────────────────┐
     ▼                       ▼                       ▼
┌──────────────┐     ┌──────────────┐     ┌─────────────────────┐
│ AGENT 1: QUA │     │ AGENT 2: RA  │     │  AGENT 3: ERA       │
│ Molecule     │────►│ External API │────►│ Evidence Ranking    │
│ Grounding    │     │ Connectors   │     │ (EQS Score Math)    │
└──────────────┘     └──────────────┘     └──────────┬──────────┘
                             │                       │
           ┌─────────────────┴───────────────────────┘
           ▼
┌─────────────────────┐     ┌─────────────────────┐     ┌─────────────────────┐
│ AGENT 4: CDA        │     │ AGENT 5: SA         │     │ AGENT 6: RGA        │
│ Contradiction       │────►│ 17-Section Synthesis│────►│ Markdown, Cards,    │
│ Detection (NLI)     │     │ Report              │     │ PDF Pre-Validation  │
└─────────────────────┘     └─────────────────────┘     └──────────┬──────────┘
                                                                   │
                                                                   ▼
                                                       [ QueryResponse Payload ]
                                                                   │
                                     HTTP 200 OK ◄─────────────────┘
                                     (Rendered in Flutter UI)
```
