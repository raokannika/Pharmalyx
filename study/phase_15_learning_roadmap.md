# PHASE 15 — STUDENT LEARNING ROADMAP

This document outlines a progressive 4-level learning roadmap designed specifically around this project.

---

## Level 1 — Fundamentals (Pre-requisites)

### 1. Python 3 Async Syntax & OOP
* **What to learn**: Classes, inheritance, methods, type hints (`list[dict]`, `str | None`), `async def`, `await`, `asyncio.gather`.
* **Why you need it**: To read and write agent code in `backend/agents/`.
* **Where it appears**: `backend/orchestrator/pipeline.py`, `backend/agents/retrieval/agent.py`.
* **Learning Depth**: Intermediate — must be comfortable writing async functions and class methods.

### 2. HTTP & REST Basics
* **What to learn**: HTTP verbs (GET, POST), status codes (200, 400, 404, 500), headers (`Content-Type`, `Authorization`), JSON serialization.
* **Why you need it**: To understand how Flutter communicates with FastAPI and how FastAPI queries PubMed.
* **Where it appears**: `lib/services/pharmalyx_api_service.dart`, `backend/routes/query.py`.
* **Learning Depth**: Intermediate.

### 3. SQL & Relational Databases
* **What to learn**: `CREATE TABLE`, `PRIMARY KEY`, `INSERT OR REPLACE`, `SELECT ... WHERE`, `UPDATE`.
* **Why you need it**: To understand session storage and caching in SQLite.
* **Where it appears**: `backend/services/session_service.py`, `cache_service.py`.
* **Learning Depth**: Basic to Intermediate.

---

## Level 2 — Project Technologies

### 1. FastAPI & Pydantic v2
* **What to learn**: `FastAPI()`, `@app.post`, `APIRouter`, `BaseModel`, `Field()`, `model_dump()`, `Depends()`.
* **Why you need it**: To build API endpoints and validate data contracts between microservices.
* **Where it appears**: `backend/models/schemas.py`, `backend/routes/query.py`.
* **Learning Depth**: High — essential for backend development interviews.

### 2. Flutter & Dart State Management
* **What to learn**: Widget tree (`StatelessWidget`, `StatefulWidget`), `ChangeNotifier`, `Provider`, `context.watch()`, `context.read()`.
* **Why you need it**: To build responsive UI screens that update reactively when backend API calls return.
* **Where it appears**: `lib/main.dart`, `lib/providers/app_state.dart`, `lib/screens/research_chat_screen.dart`.
* **Learning Depth**: Intermediate.

### 3. Pytest & In-Memory API Testing
* **What to learn**: Pytest assertions, Starlette `TestClient`, mocking external services.
* **Why you need it**: To verify backend routes and agent functions without launching live servers.
* **Where it appears**: `backend/tests/test_api.py`.
* **Learning Depth**: Intermediate.

---

## Level 3 — AI & LLM Concepts

### 1. Prompt Engineering & Molecule Grounding
* **What to learn**: System prompts, negative constraints, schema injection, entity anchoring to prevent hallucination.
* **Why you need it**: Core technique for controlling LLM output format across all 6 agents.
* **Where it appears**: `backend/agents/qua/agent.py` (`QUA_SYSTEM_PROMPT`), `backend/agents/summarisation/agent.py`.
* **Learning Depth**: High.

### 2. Retrieval-Augmented Generation (RAG)
* **What to learn**: External retrieval, context injection into LLM prompts, inline scientific citations `[1]`, `[2]`.
* **Why you need it**: To ground AI responses in real PubMed/ClinicalTrials data.
* **Where it appears**: `backend/agents/retrieval/agent.py`, `backend/agents/summarisation/agent.py`.
* **Learning Depth**: High — essential modern AI application pattern.

### 3. Natural Language Inference (NLI)
* **What to learn**: Premise/Hypothesis pairs, predicting $P(\text{Contradiction})$, Jaccard topic overlap.
* **Why you need it**: To understand how Agent 4 detects conflicting scientific claims.
* **Where it appears**: `backend/agents/contradiction/agent.py`.
* **Learning Depth**: Intermediate.

---

## Level 4 — Advanced Engineering & Systems Design

### 1. Multi-Agent Orchestration
* **What to learn**: Sequential vs parallel agent pipelines, typed data contracts between agents, fault tolerance.
* **Why you need it**: To architect production-grade AI agent systems.
* **Where it appears**: `backend/orchestrator/pipeline.py`.
* **Learning Depth**: Advanced.

### 2. Mathematical Ranking & Scoring Metrics (EQS & ContraScore)
* **What to learn**: Vector cosine similarity, logarithmic normalization, exponential recency decay, composite scoring.
* **Why you need it**: To explain how the backend ranks evidence objectively in technical interviews.
* **Where it appears**: `backend/agents/ranking/agent.py`, `backend/agents/contradiction/agent.py`.
* **Learning Depth**: Advanced.

### 3. Security, Rate Limiting & Scalability
* **What to learn**: JWT authentication, CORS domain restriction, Redis rate limiting, connection pooling.
* **Why you need it**: To suggest production hardening improvements during system design interviews.
* **Where it appears**: `backend/main.py`, `study/phase_12_security.md`.
* **Learning Depth**: Advanced.
