# PHASE 9 — AI & LLM CONCEPTS

This document explains the core artificial intelligence, LLM, RAG, and agentic orchestration concepts demonstrated in this project.

---

## 1. Multi-Agent Orchestration Architecture

### Theoretical Concept
Rather than using a single monolithic prompt asking an LLM to "do everything", a **Multi-Agent System** breaks a complex workflow into discrete, specialized agents. Each agent has its own prompt, system role, input data scope, and typed output schema.

### Project Connection
In `backend/orchestrator/pipeline.py`, 6 specialized agents execute sequentially:
1. **QUA (Agent 1)**: Specializes in query structuring & entity grounding.
2. **RA (Agent 2)**: Specializes in external web API database retrieval.
3. **ERA (Agent 3)**: Specializes in mathematical vector ranking & study methodology quality weighting.
4. **CDA (Agent 4)**: Specializes in pairwise NLI contradiction detection.
5. **SA (Agent 5)**: Specializes in 17-section abstractive document summarization.
6. **RGA (Agent 6)**: Specializes in formatting Markdown, UI cards, BibTeX/CSV, and pre-PDF validation.

---

## 2. Retrieval-Augmented Generation (RAG)

### Theoretical Concept
**RAG (Retrieval-Augmented Generation)** enhances LLM responses by retrieving relevant grounding documents from external databases before generating an answer. This prevents hallucinations and ensures responses are anchored in verified, up-to-date sources.

### Project Connection
Standard LLM calls answer based on static training weights. In this project:
- **Agent 2 (RA)** queries live PubMed and ClinicalTrials.gov APIs.
- **Agent 3 (ERA)** ranks and filters top documents.
- **Agent 5 (SA)** receives real abstract texts and is instructed to generate citations `[1]`, `[2]` linked to real PMIDs/DOIs.

---

## 3. Molecule Grounding & Hallucination Prevention

### Theoretical Concept
In domain-specific AI systems (such as pharmacology), LLMs tend to "drift" or generalize when processing multi-turn prompts (e.g. replacing a complex drug name with a common one or forgetting the indication). **Molecule Grounding** anchors essential domain entities throughout the pipeline.

### Project Connection
In `backend/models/schemas.py`:
```python
class MoleculeGrounding(BaseModel):
    primary_molecule: str = "Unspecified Molecule"
    molecule_identified: bool = False
    target_indication: str = "Unspecified Indication"
```
Agent 1 extracts this anchor context. Every downstream agent (SA, RGA, CDA) receives `g = sq.grounding` and injects `primary_molecule` explicitly into its LLM prompts, ensuring that 100% of generated sections remain focused on the target drug.

---

## 4. Structured JSON Generation & Robust Parsing

### Theoretical Concept
LLMs are native text generators. For programmatic pipelines, LLMs must return parseable JSON strings matching specific schemas.

### Project Connection
In `backend/services/gemini_service.py`:
1. Requests JSON mode from Gemini API:
   `generation_config=genai.GenerationConfig(response_mime_type="application/json")`
2. Implements defensive string parsing in `_parse_json_string()` to strip markdown fencing (````json ... ````) and locate outer brace pairs (`{ ... }`) using string indices if decoding fails.

---

## 5. Dual LLM Provider Fallback Architecture

### Theoretical Concept
Relying on a single third-party API provider creates a single point of failure. Dual-provider architecture routes requests to a secondary provider if the primary provider experiences rate-limiting (HTTP 429) or service outages.

### Project Connection
In `backend/services/gemini_service.py`:
If `USE_GEMINI` is primary and Gemini throws an exception, `generate_json()` catches the error, logs a warning, and immediately reroutes the system prompt and payload to **Groq** (`llama-3.3-70b-versatile`) over HTTP REST.

---

## 6. Vector Embeddings & Deterministic Fallback Vectors

### Theoretical Concept
Text embeddings map human language text to high-dimensional floating-point vectors such that semantically similar texts lie close together in vector space.

### Project Connection
Used in `backend/services/gemini_service.py` via `text-embedding-004` to embed search queries (`get_query_embedding`) and paper abstracts (`get_embedding`).

#### Deterministic Fallback Vector (`_hash_vector`):
If Gemini embedding API is unavailable or unconfigured, the system computes a normalized 768-dimensional vector using MD5 word hashing, ensuring mathematical ranking in Agent 3 never crashes.

---

## 7. Natural Language Inference (NLI) for Contradiction Detection

### Theoretical Concept
Determines whether premise claim $A$ contradicts hypothesis claim $B$ by predicting probabilities $P(\text{Entailment})$, $P(\text{Neutral})$, and $P(\text{Contradiction})$.

### Project Connection
In `backend/agents/contradiction/agent.py`, Agent 4 compares research claim sentences across different PubMed abstracts to detect contradictory findings in clinical literature.
