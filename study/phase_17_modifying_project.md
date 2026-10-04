# PHASE 17 — PRACTICAL PROJECT MODIFICATION TASKS

This document provides hands-on coding exercises organized into 4 difficulty levels to test your understanding of the codebase.

---

## Level 1 — Basic Modifications

### Task 1: Change Frontend App Title & Header Banner
* **What you need to understand first**: Flutter widget trees and `MaterialApp` configuration (`lib/main.dart`).
* **Which files you will modify**: `lib/main.dart`, `lib/screens/main_shell_screen.dart`.
* **What you should attempt**:
  1. Change `title: 'Pharmalyx Intelligence'` in `lib/main.dart` to `'Pharmalyx AI Platform'`.
  2. Locate the app bar banner text in `MainShellScreen` and update it.
* **Expected Result**: Hot reload displays updated title in browser tab and top app bar.

---

### Task 2: Modify Pipeline Config Defaults
* **What you need to understand first**: Pydantic `BaseSettings` in `backend/config.py`.
* **Which files you will modify**: `backend/config.py`.
* **What you should attempt**:
  1. Change `MAX_PUBMED_RESULTS` from `50` to `30`.
  2. Change `CONTRADICTION_THRESHOLD` from `0.72` to `0.65`.
* **Expected Result**: Backend logs confirm retrieval limits capped at 30 PMIDs.

---

### Task 3: Add a New Field to `QueryResponse` Pydantic Model
* **What you need to understand first**: Pydantic model inheritance in `backend/models/schemas.py`.
* **Which files you will modify**: `backend/models/schemas.py`, `backend/agents/response/agent.py`.
* **What you should attempt**:
  1. Add `pipeline_version: str = "1.0.0-pharmalyx"` field to `QueryResponse` class in `schemas.py`.
  2. In `backend/agents/response/agent.py`, set `pipeline_version="1.0.0-pharmalyx"` during instantiation.
* **Expected Result**: API response JSON includes `"pipeline_version": "1.0.0-pharmalyx"`.

---

## Level 2 — Intermediate Feature Additions

### Task 4: Add a System Stats API Endpoint
* **What you need to understand first**: FastAPI routing and `APIRouter` in `backend/routes/query.py`.
* **Which files you will modify**: `backend/routes/query.py`.
* **What you should attempt**:
  Create a new `GET /api/v1/stats` endpoint returning total active sessions in SQLite database and current config values.
* **Expected Result**: Requesting `http://localhost:8000/api/v1/stats` in browser returns:
  `{"total_sessions": 5, "default_llm": "gemini-2.5-flash"}`.

---

### Task 5: Add Query Character Length Validation
* **What you need to understand first**: FastAPI HTTPExceptions in `backend/routes/query.py`.
* **Which files you will modify**: `backend/routes/query.py`.
* **What you should attempt**:
  If `len(request.raw_query) < 10`, raise `HTTPException(status_code=400, detail="Query must be at least 10 characters long.")`.
* **Expected Result**: Short queries like `"asthma"` get rejected with HTTP 400 error.

---

### Task 6: Adjust EQS Evidence Ranking Weights
* **What you need to understand first**: Weight dictionary configuration in `backend/agents/ranking/agent.py`.
* **Which files you will modify**: `backend/agents/ranking/agent.py`.
* **What you should attempt**:
  Modify `DEFAULT_WEIGHTS` to prioritize publication recency over impact factor:
  Set `rec = 0.30` and `if = 0.05`.
* **Expected Result**: 2024/2025 clinical papers receive higher EQS scores than older 2015 high-impact papers.

---

## Level 3 — Advanced Feature Additions

### Task 7: Add an 18th Repurposing Section to Agent 5
* **What you need to understand first**: System prompt templates and Pydantic models for Agent 5.
* **Which files you will modify**: `backend/models/schemas.py`, `backend/agents/summarisation/agent.py`.
* **What you should attempt**:
  1. Add `pediatric_safety_profile: str = ""` field to `EvidenceSummary` schema.
  2. Update `SA_REPURPOSING_PROMPT` in `backend/agents/summarisation/agent.py` to instruct Gemini to generate section 18: `"pediatric_safety_profile"`.
* **Expected Result**: Agent 5 returns structured pediatric safety evaluation text.

---

### Task 8: Add MeSH Term Similarity Scoring to Agent 3
* **What you need to understand first**: Jaccard similarity and document metadata in `backend/agents/ranking/agent.py`.
* **Which files you will modify**: `backend/agents/ranking/agent.py`.
* **What you should attempt**:
  Calculate Jaccard overlap between `sq.expanded_terms` and `doc.mesh_terms`, adding it as a 6th component component to EQS.
* **Expected Result**: Documents matching exact Medical Subject Headings (MeSH) receive an EQS boost.

---

## Level 4 — Expert Architectural Tasks

### Task 9: Integrate a 7th Agent (Patent & FTO Intelligence Agent)
* **What you need to understand first**: Agent Pipeline orchestration in `backend/orchestrator/pipeline.py`.
* **Which files you will modify**:
  - `backend/agents/patent/__init__.py` [NEW]
  - `backend/agents/patent/agent.py` [NEW]
  - `backend/models/schemas.py`
  - `backend/orchestrator/pipeline.py`
* **What you should attempt**:
  1. Create a `PatentAgent` class that accepts `RankedDocument` list and uses Gemini to analyze FTO claims.
  2. Wire `PatentAgent` into `AgentPipeline.run()`.
* **Expected Result**: Pipeline executes 7 agents in sequence, returning dedicated patent risk objects.

---

### Task 10: Replace Capitalized-Word Heuristic in Agent 4 with spaCy NER
* **What you need to understand first**: Python NLP libraries (`spacy`) and `_extract_simple_entities()` in `backend/agents/contradiction/agent.py`.
* **Which files you will modify**: `backend/agents/contradiction/agent.py`, `requirements.txt`.
* **What you should attempt**:
  Replace word-splitting loop with `spacy.load("en_core_web_sm")` or `scispacy` entity recognition.
* **Expected Result**: Agent 4 extracts accurate multi-word drug and disease entities (`pediatric asthma`, `montelukast sodium`).
