# PHARMALYX — AI-Powered Pharmaceutical Research Intelligence System

> **Production-Grade Multi-Agent Scientific Research Engine & Mobile Dashboard**  
> Accelerated Evidence Aggregation, Molecule Grounding, Quality Ranking (EQS), Contradiction Detection, 17 Repurposing Sections, and Citation-Backed Synthesis.

---

## 📄 TABLE OF CONTENTS

1. [Product Overview](#1-product-overview)
2. [Key Differentiators](#2-key-differentiators)
3. [System Architecture](#3-system-architecture)
4. [Molecule Grounding & Query Context](#4-molecule-grounding--query-context)
5. [The 6-Agent AI Pipeline Workflow](#5-the-6-agent-ai-pipeline-workflow)
6. [Governing Mathematical Equations](#6-governing-mathematical-equations)
7. [The 17 Drug Repurposing Research Sections](#7-the-17-drug-repurposing-research-sections)
8. [Dual LLM Engine (Gemini & Groq)](#8-dual-llm-engine-gemini--groq)
9. [External Scientific Connectors & Source Health](#9-external-scientific-connectors--source-health)
10. [PDF Pre-Export Validation & Safety](#10-pdf-pre-export-validation--safety)
11. [Complete File & Folder Structure](#11-complete-file--folder-structure)
12. [Quickstart & Deployment Guide](#12-quickstart--deployment-guide)
13. [Testing & Verification](#13-testing--verification)

---

# 1. PRODUCT OVERVIEW

**Pharmalyx** (Pharmalyx Platform) is a production-grade multi-agent research intelligence platform engineered for pharmaceutical researchers, drug discovery scientists, and clinical research analysts. It aggregates evidence from multiple scientific databases, performs semantic vector ranking using Evidence Quality Scores (EQS), detects conflicting research findings between published studies via Natural Language Inference (NLI), synthesises insights across 17 structured drug-repurposing sections, and delivers citation-backed research reports with pre-PDF export validation in seconds.

**Core Value Proposition:** Ask any complex research question in natural language $\rightarrow$ receive a structured, ranked, molecule-centric, contradiction-aware evidence report with inline citations and exportable metadata (BibTeX/CSV/PDF) in under 8 seconds.

---

# 2. KEY DIFFERENTIATORS

| Feature | Pharmalyx | PubMed | Semantic Scholar | Elsevier |
|---|:---: |:---:|:---:|:---:|
| **Molecule Grounding & Anchor Preservation** | ✅ | ❌ | ❌ | ❌ |
| Multi-Source Aggregation (PubMed + Trials + DrugBank) | ✅ | ❌ | ❌ | Partial |
| **Evidence Quality Scoring (EQS)** | ✅ | ❌ | Partial | Partial |
| **Contradiction Detection (NLI + ContraScore)** | ✅ | ❌ | ❌ | ❌ |
| **17 Structured Drug-Repurposing Sections** | ✅ | ❌ | ❌ | ❌ |
| **PDF Export Pre-Validation Safety** | ✅ | ❌ | ❌ | ❌ |
| Dual LLM Switching (Gemini & Groq) | ✅ | ❌ | ❌ | ❌ |
| Mobile & Web Dashboard (Flutter) | ✅ | ❌ | ❌ | ❌ |

---

# 3. SYSTEM ARCHITECTURE

## 3.1 High-Level Platform Architecture

```
┌───────────────────────────────────────────────────────────────────────────┐
│                          PHARMALYX PLATFORM                               │
│                                                                           │
│  ┌──────────────────────────┐          ┌────────────────────────────────┐ │
│  │     Flutter Frontend     │◄────────►│        FastAPI Gateway         │ │
│  │  (Research Chat, Cards)  │   REST   │  (POST /api/v1/query, Sessions) │ │
│  └──────────────────────────┘          └───────────────┬────────────────┘ │
│                                                        │                  │
│                                ┌───────────────────────▼──────────────┐   │
│                                │         ORCHESTRATOR PIPELINE        │   │
│                                └──┬──────┬──────┬──────┬──────┬───────┘   │
│                                   │      │      │      │      │           │
│                            ┌──────▼─┐  ┌─▼──┐ ┌─▼──┐ ┌─▼──┐ ┌─▼──┐ ┌────▼┐│
│                            │ 1. QUA │  │2.RA│ │3.ERA││4.CDA││5.SA│ │6.RGA││
│                            └────────┘  └─┬──┘ └────┘ └────┘ └────┘ └─────┘│
│                                          │                                │
│                     ┌────────────────────▼─────────────────────────────┐  │
│                     │       EXTERNAL SCIENTIFIC DATA CONNECTORS         │  │
│                     │  ┌──────────┐  ┌──────────────────┐  ┌──────────┐ │  │
│                     │  │  PubMed  │  │ClinicalTrials.gov │  │ DrugBank │ │  │
│                     │  └──────────┘  └──────────────────┘  └──────────┘ │  │
│                     └──────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────────────┘
```

## 3.2 Service Layer Architecture

- **Frontend Application Layer**: Cross-platform Flutter client (`lib/`) providing conversational research interactions, interactive evidence cards with component breakdowns, contradiction alert views, and PDF reporting.
- **Backend API & Gateway Layer**: Python FastAPI ASGI server (`backend/`) handling request routing, session persistence, response caching, and error boundaries.
- **Orchestration Layer**: Sequential agent manager (`backend/orchestrator/pipeline.py`) governing data flow and timing across the 6 specialized AI agents.
- **Data & Storage Layer**: SQLite database (`backend/data/pharmalyx.db`) managing multi-turn session histories, request logs, and cached API responses.

---

# 4. MOLECULE GROUNDING & QUERY CONTEXT

To prevent large language models from hallucinating or silently drifting into generic market analysis (e.g. converting *"Evaluate Montelukast for pediatric asthma"* into generic *"Respiratory market overview"*), Pharmalyx enforces **Strict Molecule Grounding**:

```json
{
  "grounding": {
    "primary_molecule": "Montelukast",
    "molecule_identified": true,
    "target_indication": "Pediatric Asthma",
    "patient_population": "Pediatric Patients (Ages 2-14)",
    "therapy_area": "Respiratory",
    "geography": "Global",
    "time_horizon": "5 Years",
    "user_intent": "drug_repurposing"
  }
}
```

Every downstream agent (RA, ERA, CDA, SA, RGA) receives and preserves this structured context. If a user query does not specify a molecule (e.g. *"What are current oncology trends?"*), the system explicitly sets `"molecule_identified": false` and `"primary_molecule": "Unspecified Molecule"`, stating clearly to the researcher that no specific molecule was identified rather than fabricating one.

---

# 5. THE 6-AGENT AI PIPELINE WORKFLOW

```
  User Query ("Montelukast for pediatric asthma")
                  │
                  ▼
   ┌──────────────────────────────┐
   │ 1. Query Understanding (QUA) │ ──► Extracts Molecule Grounding, Intent & MeSH terms
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │    2. Retrieval Agent (RA)   │ ──► Fetches PubMed, CT.gov & DrugBank + Source Status Map
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │  3. Evidence Ranking (ERA)   │ ──► Computes composite EQS Scores (Semantic + Journal IF + Recency + Citations + StudyType)
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │4. Contradiction Detection (CDA)► Extracts Claims, runs NLI & ContraScore
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │   5. Summarisation (SA)      │ ──► Abstractive Synthesis across 17 Repurposing Sections with inline citations [1]
   └──────────────┬───────────────┘
                  │
                  ▼
   ┌──────────────────────────────┐
   │ 6. Response Generation (RGA) │ ──► Assembles response, evidence cards & pre-PDF export validation
   └──────────────┬───────────────┘
                  │
                  ▼
  Flutter App (Renders Chat, Cards, Alerts & BibTeX)
```

### Agent Contracts & Responsibilities

1. **Agent 1: Query Understanding Agent (QUA)** (`backend/agents/qua/agent.py`)
   - Classifies intent (`drug_repurposing`, `evidence_retrieval`, `drug_interaction`, `clinical_trial`, `contradiction_check`, `drug_comparison`, `general_summary`).
   - Extracts `MoleculeGrounding` (`primary_molecule`, `target_indication`, `patient_population`, `therapy_area`, `geography`, `time_horizon`).
   - Expands MeSH terms and constructs formatted PubMed query strings.

2. **Agent 2: Retrieval Agent (RA)** (`backend/agents/retrieval/agent.py`)
   - Executes parallel multi-source document retrieval across PubMed (Entrez XML API), ClinicalTrials.gov v2 REST API, and DrugBank API.
   - Tracks source health statuses (`SourceStatus.SUCCESS`, `UNAVAILABLE`, `EMPTY`, `ERROR`).
   - Normalises documents into a unified schema and marks provenance (`is_simulated`).

3. **Agent 3: Evidence Ranking Agent (ERA)** (`backend/agents/ranking/agent.py`)
   - Re-ranks candidate documents using the composite **Evidence Quality Score (EQS)** formula.
   - Evaluates semantic vector similarity, journal impact factor, publication recency, citation count, and study design quality.

4. **Agent 4: Contradiction Detection Agent (CDA)** (`backend/agents/contradiction/agent.py`)
   - Extracts claim sentences containing pharmaceutical entities and outcome keywords.
   - Groups claims by shared entities across documents.
   - Performs Natural Language Inference (NLI) pairwise comparisons to calculate `ContraScore`. Flags contradictions exceeding threshold $\theta = 0.72$ and generates AI explanations.

5. **Agent 5: Summarisation Agent (SA)** (`backend/agents/summarisation/agent.py`)
   - Synthesises evidence across all 17 drug repurposing sections with inline citations `[1]`, `[2]`.
   - Extracts key findings and evaluates overall evidence strength.

6. **Agent 6: Response Generation Agent (RGA)** (`backend/agents/response/agent.py`)
   - Assembles final `QueryResponse` payload.
   - Executes pre-PDF export validation checks (`validate_report_for_export`).
   - Formats evidence cards for Flutter rendering, contradiction alerts, suggested follow-up queries, and BibTeX/CSV citations.

---

# 6. GOVERNING MATHEMATICAL EQUATIONS

## 6.1 Evidence Quality Score (EQS)

The Evidence Quality Score $\text{EQS}(d)$ re-ranks retrieved documents based on scientific rigor and relevance:

$$\text{EQS}(d) = \alpha \cdot \text{Sim}(q,d) + \beta \cdot \text{IF}(d) + \gamma \cdot \text{Rec}(d) + \delta \cdot \text{Cite}(d) + \varepsilon \cdot \text{StudyType}(d)$$

**Default Component Weights:**
- $\alpha = 0.35$ — Semantic Similarity $\text{Sim}(q,d) = \cos(\mathbf{e}_q, \mathbf{e}_d) \in [0,1]$
- $\beta = 0.20$ — Normalised Journal Impact Factor $\text{IF}(d) \in [0,1]$
- $\gamma = 0.15$ — Exponential Publication Recency Decay $\text{Rec}(d) = \exp(-0.1 \times (2025 - \text{year})) \in [0,1]$
- $\delta = 0.15$ — Normalised Citation Impact $\text{Cite}(d) = \frac{\log(1 + c_d)}{\log(1 + c_{\max})} \in [0,1]$
- $\varepsilon = 0.15$ — Study Methodology Type Quality Weight $\text{StudyType}(d) \in [0.15, 1.0]$

**Study Methodology Hierarchy Weights ($\text{StudyType}$):**
- Meta-Analysis: $1.0$
- Systematic Review: $0.9$
- Randomised Controlled Trial (RCT): $0.8$
- Cohort Study: $0.6$
- Case-Control Study: $0.5$
- Cross-Sectional Study: $0.4$
- Narrative Review: $0.35$
- In Vitro Laboratory: $0.3$
- Computational / AI: $0.25$
- Case Report: $0.2$

## 6.2 Contradiction Score (ContraScore)

Contradictions between research claims $c_i$ and $c_j$ from different studies are flagged using:

$$\text{ContraScore}(c_i, c_j) = P(\text{Contradiction} \mid \text{NLI}(c_i, c_j)) \times \text{TopicOverlap}(c_i, c_j)$$

$$\text{TopicOverlap}(c_i, c_j) = \frac{|E(c_i) \cap E(c_j)|}{|E(c_i) \cup E(c_j)|} \quad \text{(Jaccard Entity Similarity)}$$

**Threshold:** Flag contradiction alert if $\text{ContraScore}(c_i, c_j) \ge 0.72$.

---

# 7. THE 17 DRUG REPURPOSING RESEARCH SECTIONS

Every comprehensive drug-repurposing intelligence report generates insights across 17 structured sections:

1. **Executive Summary**: High-level overview of repurposing potential.
2. **Molecule Overview**: Mechanism of action, drug class, target pathways, and pharmacokinetics.
3. **Current Approved Uses**: Approved indications, dosage forms, and global approvals.
4. **Target Indication Analysis**: Pathophysiology, disease burden, and current standard of care.
5. **Unmet Medical Need**: Gaps in existing therapy that the molecule addresses.
6. **Clinical Evidence Synthesis**: Published studies, efficacy endpoints, and safety with citations.
7. **Ongoing / Completed Relevant Trials**: Active and completed trial summaries from ClinicalTrials.gov.
8. **Patent / IP Landscape**: Primary patent expiry dates, secondary formulation patents, exclusivity timeline.
9. **Freedom-to-Operate (FTO) Considerations**: FTO assessment and potential patent thickets/barriers.
10. **Market Opportunity**: Target market size, growth trajectory, patient population, pricing dynamics.
11. **Competitive Landscape**: Direct and indirect competitors in the target indication.
12. **Regulatory Feasibility**: Regulatory pathway (FDA 505(b)(2) vs 505(j) vs 351(a)), required studies, and timeline.
13. **Evidence Strength**: Rating (Strong / Moderate / Weak / Insufficient) with justification.
14. **Contradictions & Uncertainties**: Summary of conflicting evidence and opposing trial outcomes.
15. **Risks and Limitations**: Safety risks, off-target toxicity, recruitment risks, and evidence gaps.
16. **Repurposing Opportunity Assessment**: Technical, clinical, IP, and commercial viability synthesis.
17. **Final Decision & Recommendation**: Strategic GO / GO-WITH-CAUTION / NO-GO recommendation.

---

# 8. DUAL LLM ENGINE (GEMINI & GROQ)

Pharmalyx supports switching between **Google Gemini** and **Groq (Llama-3.3-70b-versatile)** LLM providers via environment variables or config toggles.

### Configuration (`backend/.env`)

```env
# LLM Provider Toggles (Set one or both)
USE_GEMINI=true
USE_GROQ=false

# API Keys
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key

# Models
GEMINI_MODEL=gemini-2.5-flash
GROQ_MODEL=llama-3.3-70b-versatile
```

- When `USE_GROQ=true`, all LLM generation requests route to Groq's high-speed API.
- When `USE_GEMINI=true` (default), requests route to Google Gemini API.
- Automatic fallback ensures seamless operation if one provider API is unconfigured or rate-limited.

---

# 9. EXTERNAL SCIENTIFIC CONNECTORS & SOURCE HEALTH

1. **NCBI PubMed Entrez API** (`backend/agents/retrieval/connectors/pubmed.py`):
   - Uses `esearch.fcgi` to search PMIDs and `efetch.fcgi` to fetch XML abstracts.
2. **ClinicalTrials.gov v2 REST API** (`backend/agents/retrieval/connectors/clinicaltrials.py`):
   - Queries `/studies` endpoint by condition and intervention.
3. **DrugBank API** (`backend/agents/retrieval/connectors/drugbank.py`):
   - Queries drug indications, mechanisms of action, pharmacokinetics, and drug-drug interactions.

### Multi-Source Failure Resiliency
If a data source fails, times out, or returns empty results, the system does NOT crash. The Retrieval Agent records status metrics (`source_statuses`: `{ "pubmed": "success", "clinicaltrials": "empty", "drugbank": "unavailable" }`), and downstream agents continue with available evidence.

---

# 10. PDF PRE-EXPORT VALIDATION & SAFETY

Before generating downloadable PDF research reports, the backend executes strict pre-validation (`/api/v1/export/validate`):

- Verifies `primary_molecule` is identified and non-empty.
- Verifies `target_indication` is specified.
- Verifies non-empty evidence cards exist.
- Verifies executive summary is complete.
- Checks that citations point to valid retrieved documents.

If validation fails, the UI blocks PDF export and displays a warning listing missing or incomplete sections, preventing incomplete or scientifically misleading reports.

---

# 11. COMPLETE FILE & FOLDER STRUCTURE

> 📌 **For a detailed file-by-file reference explaining every file in the project, see [PROJECT_FILE_MAP.md](PROJECT_FILE_MAP.md).**

```
Pharmalyx/ (Pharmalyx Platform)
├── README.md                           # Master product & architecture documentation
├── PROJECT_FILE_MAP.md                 # Complete file-by-file technical reference
├── pubspec.yaml                        # Flutter package dependencies
├── start_backend.sh                    # One-command backend startup script
│
├── backend/                            # Python FastAPI 6-Agent AI Pipeline
│   ├── main.py                         # FastAPI entry point & CORS
│   ├── config.py                       # Settings & provider flags
│   ├── requirements.txt                # Python backend dependencies
│   ├── models/schemas.py               # Pydantic schemas (Grounding, 17 sections, validation)
│   ├── services/
│   │   ├── gemini_service.py           # Unified LLM Service (Gemini & Groq)
│   │   ├── session_service.py          # SQLite session persistence
│   │   └── cache_service.py            # Response caching service
│   ├── agents/
│   │   ├── qua/agent.py                # Agent 1: QUA (Molecule Grounding)
│   │   ├── retrieval/agent.py          # Agent 2: RA (Multi-source + status map)
│   │   ├── retrieval/connectors/       # PubMed, ClinicalTrials, DrugBank connectors
│   │   ├── ranking/agent.py            # Agent 3: ERA (EQS Score)
│   │   ├── contradiction/agent.py      # Agent 4: CDA (NLI Contradictions)
│   │   ├── summarisation/agent.py      # Agent 5: SA (17 Repurposing Sections)
│   │   └── response/agent.py           # Agent 6: RGA (Assembly & PDF Validation)
│   ├── orchestrator/pipeline.py        # 6-Agent sequential pipeline manager
│   ├── routes/
│   │   ├── query.py                    # FastAPI research query & session routes
│   │   └── export.py                   # BibTeX, CSV & PDF pre-validation export endpoints
│   └── tests/test_api.py               # Pytest suite (6 integration tests)
│
└── lib/                                # Flutter Mobile & Web Application
    ├── main.dart                       # App entry point & routes
    ├── theme/app_theme.dart            # Medical light design system
    ├── models/research_models.dart     # Flutter Dart response models
    ├── services/pharmalyx_api_service.dart # HTTP client to FastAPI backend
    ├── providers/app_state.dart        # State manager (Pharmalyx + Legacy)
    └── screens/
        ├── command_center_screen.dart  # Main Intelligence Hub dashboard
        ├── research_chat_screen.dart   # Conversational research chat screen
        ├── evidence_results_screen.dart# Sortable Evidence Cards screen with EQS
        ├── contradiction_detail_screen.dart # Contradiction analysis screen
        ├── main_shell_screen.dart      # 5-tab main navigation shell
        └── settings_screen.dart        # API key & settings
```

---

# 12. QUICKSTART & DEPLOYMENT GUIDE

### Prerequisites
- Python 3.10+
- Flutter 3.19+

### Step 1: Clone & Configure Environment
```bash
git clone https://github.com/sohan10012/Pharmalyx.git
cd Pharmalyx

# Copy environment template
cp backend/.env.example backend/.env
```

Edit `backend/.env` with your API keys:
```env
GEMINI_API_KEY=your_actual_gemini_api_key
PUBMED_API_KEY=your_pubmed_api_key
```

### Step 2: Start the Python Backend
```bash
./start_backend.sh
```
The backend server will start on **`http://localhost:8000`**.
- OpenAPI Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/v1/health`

### Step 3: Launch Flutter Mobile / Web App
In a separate terminal:
```bash
flutter pub get
flutter run
```

---

# 13. TESTING & VERIFICATION

### Running Backend Unit & Integration Tests
```bash
source backend/venv/bin/activate
pytest backend/tests/test_api.py -v
```

### Sample Acceptance Query Test
```bash
curl -X POST "http://localhost:8000/api/v1/query" \
     -H "Content-Type: application/json" \
     -d '{
       "raw_query": "Evaluate the repurposing potential of Montelukast for pediatric asthma, including unmet medical need, clinical trials, patent feasibility, regulatory considerations, and market opportunity.",
       "user_preferences": {"verbosity": "standard"}
     }'
```

---

*Pharmalyx Platform — Production-Grade AI Pharmaceutical Research Intelligence.*
