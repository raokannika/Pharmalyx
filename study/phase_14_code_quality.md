# PHASE 14 — CODE QUALITY & ARCHITECTURAL REVIEW

This document provides a critical technical code review of the repository, identifying architectural flaws, anti-patterns, and technical debt.

---

## 1. Major Architectural Weaknesses

### 1. Brand Naming & Repository Schism
* **Finding**: The repository root folder is named `Pharmalyx-main`, the README calls the app **Pharmalyx**, and Flutter widgets use `PharmalyxApp`. However, the entire Python backend logger (`pharmalyx.main`), API docs (`Pharmalyx API`), database (`pharmalyx.db`), and Dart service (`PharmalyxApiService`) are branded as **Pharmalyx**.
* **Impact**: Creates confusion for developers and interviewers examining the repository.
* **Recommendation**: Standardize the codebase on a single brand name across both frontend and backend directories.

---

### 2. Dual Agent System Redundancy
* **Finding**: The codebase contains two completely separate agent execution pipelines:
  - **FastAPI 6-Agent Pipeline** (`backend/orchestrator/pipeline.py`): The production 6-agent backend.
  - **Legacy Flutter-side Gemini Pipeline** (`lib/providers/app_state.dart` method `startInvestigation`): Direct client-side calls from Dart to Google AI Studio API for 7 legacy agents (`iqvia_insights`, `exim_trends`, `patent_landscape`, etc.).
* **Impact**: Duplicate code pathways, confusing control flow, and maintenance overhead.
* **Recommendation**: Deprecate client-side Gemini calls in Dart and route 100% of UI investigations through the FastAPI backend.

---

### 3. Claim vs. Reality Gap in Data Sources
* **Finding**: The README advertises live integration with commercial databases like **IQVIA** (market sizing), **EXIM** (import/export trade trends), and **Patent registries**.
* **Reality**: Inspection of `backend/agents/retrieval/agent.py` reveals connectors exist ONLY for PubMed and ClinicalTrials.gov. IQVIA and EXIM are completely simulated by LLM prompts.
* **Recommendation**: Clearly label simulated intelligence outputs in the README and UI to maintain scientific transparency.

---

## 2. Code Quality & Anti-Patterns Audit

### 1. Fragile Regex Entity Extraction in Agent 4
In `backend/agents/contradiction/agent.py`:
```python
def _extract_simple_entities(self, text: str) -> set[str]:
    # Look for capitalised words (simple heuristic for speed)
    for word in text.split():
        if word[0].isupper() and word.lower() not in {"the", "study", ...}:
            entities.add(word.lower())
```
* **Critique**: Matching capitalized words fails to detect lower-case drug names (e.g. `montelukast`), misidentifies regular English capitalized words at sentence beginnings, and misses multi-word disease concepts (e.g. `non-alcoholic fatty liver disease`).
* **Fix**: Upgrade to spaCy or SciSpacy biomedical NER.

---

### 2. Database Connection Overhead
In `backend/services/session_service.py` and `cache_service.py`:
```python
async with aiosqlite.connect(self._db_path) as db:
    # SQL query executed...
```
* **Critique**: Every single SQL operation opens, initializes, and closes a fresh SQLite disk file handle. Under high concurrent web traffic, file lock contention will cause latency spikes.
* **Fix**: Instantiate a long-lived database connection or connection pool at app startup during `lifespan`.

---

### 3. Hardcoded System Prompts in Python Code Files
* **Critique**: Multi-page system prompts (`QUA_SYSTEM_PROMPT`, `SA_REPURPOSING_PROMPT`, `RGA_SYSTEM_PROMPT`) are defined as long multiline python strings inside agent Python files.
* **Fix**: Move prompts into a dedicated `prompts/` folder using Jinja2 text templates.

---

### 4. Silent Fallback Vector Masking
In `backend/services/gemini_service.py`:
```python
except Exception as e:
    logger.warning("Gemini embedding failed: %s", e)
return self._hash_vector(text, 768)
```
* **Critique**: If the Gemini embedding API fails due to an invalid key or rate limit, the system silently falls back to MD5 hash vectors (`_hash_vector`). Semantic similarity scores degrade silently to zero without warning the user or administrator.
* **Fix**: Expose a `is_fallback_embedding` flag in `RankedDocument` metadata so the frontend can alert the user that fallback vector ranking was used.
