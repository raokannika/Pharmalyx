# Pharmalyx

**AI-Powered Pharmaceutical Research Intelligence System**

Pharmalyx is a specialized pharmaceutical research intelligence platform designed to retrieve, synthesize, rank, and analyze biomedical literature, drug interaction data, and clinical trial evidence with high precision.

---

## Architecture Overview

Pharmalyx uses a multi-tier, agentic architecture comprising a Flutter frontend and a Python FastAPI microservice backend.

```
Flutter Frontend
       ↓
FastAPI Backend
       ↓
Master Orchestrator
       ↓
Six AI Agents (QUA → RA → ERA → CDA → SA → RGA)
```

### 1. Flutter Frontend
- Clean Architecture with feature-first modularity.
- Key feature domains: `chat`, `evidence`, `reports`, `contradictions`, and `sessions`.

### 2. FastAPI Backend
- Lightweight Python microservice hosting the API layer, models, services, and agent pipeline.

### 3. Six-Agent AI Pipeline (Planned Architecture)
1. **QUA — Query Understanding Agent**: Parses biomedical queries, extracts entities (drugs, targets, conditions), and expands clinical terms.
2. **RA — Retrieval Agent**: Queries scientific databases for literature and clinical trials.
3. **ERA — Evidence Ranking Agent**: Ranks evidence based on scientific confidence, study design, and publication freshness.
4. **CDA — Contradiction Detection Agent**: Identifies conflicting findings, dosages, or drug interaction results across studies.
5. **SA — Summarisation Agent**: Synthesizes key evidence into structured medical insights.
6. **RGA — Response Generation Agent**: Formulates final peer-reviewed research responses with explicit citations.

---

## Future Capabilities (Planned)

- **Future Scientific Data Sources**: Integration with PubMed, ClinicalTrials.gov, DrugBank, and structured evidence repositories.
- **Future Dual-LLM Architecture**: Orchestrated integration of Google Gemini and Groq/Llama models for reasoning and synthesis.

---

## Current Status: Phase 1 — Project Scaffolding

> **Note:** This repository is currently at **Phase 1 (Project Scaffolding)**. The folder structures for Flutter and FastAPI have been created along with placeholder agent modules. No live AI, LLM connections, or scientific database integrations have been implemented yet.
