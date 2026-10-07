# PHARMALYX
## Multi-Agent Pharmaceutical Research Intelligence Platform

---

### 1. PROJECT OBJECTIVE

**Pharmalyx** is an implemented and tested multi-agent pharmaceutical research intelligence platform designed for clinical researchers, pharmacologists, healthcare professionals, and life-sciences students. The platform automates the complex, labor-intensive workflow of biomedical literature exploration by retrieving live evidence from primary biomedical repositories, scoring and ranking clinical study findings, identifying scientific contradictions, and generating fully cited, structured research syntheses. Its primary goal is to accelerate evidence-based decision-making while maintaining scientific rigor and transparent traceability.

---

### 2. PROBLEM STATEMENT

Biomedical and pharmaceutical researchers face critical information bottlenecks:
* **Information Overload**: Thousands of peer-reviewed articles and clinical trials are published weekly across disparate biomedical registries.
* **Heterogeneous Data Formats**: Evidence is fragmented across disparate databases (e.g., PubMed bibliographic records vs. ClinicalTrials.gov registry protocols).
* **Conflicting Clinical Findings**: Differing methodologies, sample sizes, and trial phases frequently produce contradictory outcomes that are difficult to identify manually.
* **Time-Consuming Manual Synthesis**: Manually cross-referencing publications, extracting study parameters, and compiling citation-backed reports requires hours of specialized effort per inquiry.

---

### 3. PROPOSED SOLUTION

Pharmalyx solves these challenges through a specialized **Six-Agent Sequential Pipeline** that coordinates discrete natural language understanding, asynchronous information retrieval, analytical ranking, contradiction detection, and generative synthesis tasks:
1. **Understands the Query**: Deconstructs clinical questions into standardized biomedical entities (drugs, conditions, targets, study types).
2. **Retrieves Multi-Source Evidence**: Queries primary biomedical databases concurrently for peer-reviewed literature and ongoing/completed clinical trials.
3. **Ranks & Evaluates Evidence**: Applies an objective 4-factor scoring rubric to prioritize high-quality, methodologically sound studies.
4. **Detects Contradictions**: Identifies conflicting clinical findings, efficacy disparities, and conflicting safety signals across retrieved studies.
5. **Summarizes Key Findings**: Condenses extensive clinical evidence into structured, thematic research summaries.
6. **Generates Final Synthesis**: Assembles a structured, fully referenced clinical report complete with transparent evidence audit trails.

---

### 4. SYSTEM WORKFLOW

```
User Query ➔ [QUA] ➔ [RA] ➔ [ERA] ➔ [CDA] ➔ [SA] ➔ [RGA] ➔ Research Report
```

1. **User Query**: Researcher inputs a natural-language clinical or pharmacological question in the Flutter interface.
2. **Query Understanding Agent (QUA)**: Identifies domain entities, therapeutic intents, and constructs targeted search parameters.
3. **Retrieval Agent (RA)**: Concurrently queries PubMed and ClinicalTrials.gov, aggregating standardized study records.
4. **Evidence Ranking Agent (ERA)**: Evaluates each evidence item using a weighted scoring model (Relevance, Methodology, Recency, Sample Size).
5. **Contradiction Detection Agent (CDA)**: Cross-examines top studies for conflicting conclusions and safety signals.
6. **Summarisation Agent (SA)**: Distills core findings into structured study briefs categorized by clinical themes.
7. **Response Generation Agent (RGA)**: Composes an evidence-grounded final narrative with direct bibliographic citations.
8. **Research Result**: Transmitted via asynchronous REST API and displayed in the interactive Flutter research workspace.

---

### 5. SIX-AGENT ARCHITECTURE

| Agent | Acronym | Primary Responsibility |
| :--- | :--- | :--- |
| **Query Understanding Agent** | **QUA** | Deconstructs clinical queries into PICO entities (population, intervention, comparison, outcome) and builds optimized search strings. |
| **Retrieval Agent** | **RA** | Executes concurrent asynchronous retrieval across PubMed and ClinicalTrials.gov APIs; normalizes heterogeneous records into unified models. |
| **Evidence Ranking Agent** | **ERA** | Computes a composite evidence score (0.00–1.00) based on relevance, study design hierarchy, publication recency, and sample size. |
| **Contradiction Detection Agent** | **CDA** | Identifies conflicting findings, efficacy discrepancies, and consensus tensions across high-ranked evidence items. |
| **Summarisation Agent** | **SA** | Synthesizes complex clinical trial and literature evidence into coherent, thematic summaries while preserving quantitative details. |
| **Response Generation Agent** | **RGA** | Assembles the comprehensive research synthesis, executive overview, methodological caveats, and citation links. |

---

### 6. KEY TECHNOLOGIES

* **Frontend**: Flutter (3.x, Web & Desktop support), Dart, Provider (state management), `http` (asynchronous REST client), `pdf` & `printing` (document generation).
* **Backend**: Python 3.11+, FastAPI (asynchronous REST API), Uvicorn (ASGI server), Pydantic v2 (data modeling & validation).
* **AI & Language Models**: Google Gemini API (`gemini-2.5-flash` primary model via `google-genai` SDK), Groq API (`llama-3.3-70b-versatile` alternative provider), structured JSON schema validation, and rule-based deterministic fallback.
* **Data Sources & Persistence**: PubMed (NCBI Entrez E-Utilities API), ClinicalTrials.gov (REST API v2), DrugBank connector (supported with reference ID resolution; commercial API is credential-dependent), SQLite 3 (session and investigation history via repository pattern).
* **Testing & Deployment**: Pytest (121 backend unit & integration tests with isolated temporary databases), Flutter Test (25 unit & widget tests), Docker (containerization), Nginx (static web serving).

---

### 7. MAJOR FEATURES

* **Natural Language Clinical Inquiries**: Accepts unstructured research questions and automatically extracts clinical intent.
* **Asynchronous Multi-Agent Processing**: Coordinates sequential agent execution through an asynchronous FastAPI pipeline.
* **Multi-Source Concurrent Retrieval**: Concurrently queries and merges records from PubMed and ClinicalTrials.gov to reduce latency.
* **Explainable Evidence Scoring**: Visualizes multi-factor evidence quality tiers (High, Moderate, Low, Very Low) with detailed score breakdowns.
* **Automated Contradiction Surfacing**: Highlights conflicting clinical trial outcomes and differing consensus points.
* **Persistent Investigation Library**: Automatically persists search sessions, structured results, and metadata in SQLite for future review.
* **Multi-Format Export Engine**: Downloads complete research dossiers in **PDF** (publication layout), **CSV** (tabular data), **BibTeX** (reference managers), and **Markdown** (plain-text notes).

---

### 8. ACHIEVED OUTCOME

Pharmalyx is an **implemented and tested multi-agent research intelligence platform** verified through comprehensive automated testing:
* **Functional Pipeline**: Validated 6-agent execution delivering structured research responses with live citations.
* **Verified Test Coverage**: 121 backend test suites (100% pass rate with isolated SQLite test fixtures) and 25 Flutter test suites.
* **Optimized Architecture**: Concurrent asynchronous evidence retrieval reducing pipeline latency.
* **Production & Packaging Assets**: Standalone Docker container configuration, Nginx web hosting setup, and verified Web release builds.

*(Note: The platform is currently configured and validated for local, containerized, and on-premises deployment; it is not hosted as a public cloud SaaS.)*

---

### 9. CURRENT LIMITATIONS

* **External API Dependency**: Retrieval speed and availability depend on NCBI, ClinicalTrials.gov, and upstream LLM API rate limits.
* **Evidence Retrieval Scope**: Pipeline operates on top-ranked retrieved abstracts and study protocol summaries rather than full-text paywalled PDFs.
* **Credential-Dependent Data Sources**: DrugBank integration is supported by the retrieval layer but requires commercial API credentials; evaluation was conducted using reference molecule mappings.
* **Single-Tenant Local Storage**: Session persistence uses local SQLite without multi-tenant user authentication or team roles.
* **Keyword & Semantic Hybrid**: Retrieval relies on API query generation rather than an internal dense vector embeddings database.

---

### 10. FUTURE SCOPE

* **Expanded Biomedical Connectors**: Commercial DrugBank live API, FDA Orange/Purple Books, Europe PMC, and PubChem bioassays.
* **Vector Database & RAG Storage**: Embedding-based indexing (e.g., Milvus / Qdrant) for high-scale local document retrieval.
* **Local / Open-Source LLMs**: On-premise execution with domain-adapted open models (e.g., BioGPT, Med-Llama) for HIPAA-compliant environments.
* **Multi-User Collaboration**: Role-based access control (RBAC), team workspaces, and shared investigation notebooks.
* **Real-Time Streaming & Interactive Steering**: Server-Sent Events (SSE) or WebSocket-based bidirectional human-in-the-loop parameter adjustments during pipeline execution.

---

### 11. CONCLUSION

**Pharmalyx** demonstrates the practical application of specialized multi-agent AI architecture to biomedical information discovery. By dividing complex clinical research tasks across dedicated, cooperating software agents, the platform transforms manual, multi-hour literature searches into transparent, reproducible, and verifiable evidence syntheses—providing a strong technological foundation for evidence-based pharmaceutical intelligence.
