# PHASE 19 — INTERVIEW PROJECT EXPLANATIONS

This document prepares you to explain this project naturally in technical job interviews at different time lengths.

---

## 1. The 30-Second Elevator Pitch

> "I built an AI-powered pharmaceutical research intelligence system called Pharmalyx/Pharmalyx. It automates drug repurposing evaluations using a 6-agent Python backend built with FastAPI and a Flutter frontend. When a researcher enters a query like 'Evaluate Montelukast for pediatric asthma', the backend anchors the molecule, queries PubMed and ClinicalTrials.gov concurrently, ranks papers using a composite Evidence Quality Score math formula, detects conflicting claims using Natural Language Inference, and generates a 17-section structured intelligence report."

### Expected Interviewer Follow-up Question:
* *"How does the Evidence Quality Score (EQS) work?"*

---

## 2. The 1-Minute Technical Explanation

> "Pharmalyx/Pharmalyx is a full-stack AI research platform designed to automate pharmaceutical drug repurposing analysis.
>
> On the frontend, I used Flutter with Provider state management to build a reactive UI rendering interactive evidence cards, contradiction meters, and report previews.
>
> On the backend, I built an asynchronous FastAPI service orchestrating 6 specialized AI agents:
> 1. Agent 1 handles Query Understanding and Molecule Grounding to prevent context drift.
> 2. Agent 2 executes parallel async HTTP requests across PubMed Entrez and ClinicalTrials.gov v2 APIs.
> 3. Agent 3 calculates a mathematical Evidence Quality Score balancing semantic vector similarity, journal impact factor, exponential recency decay, and study methodology.
> 4. Agent 4 performs pairwise Natural Language Inference (NLI) to flag contradictory scientific claims.
> 5. Agents 5 and 6 synthesize findings into a 17-section report with pre-export PDF validation.
>
> Session history and API response caching are handled asynchronously in SQLite."

### Expected Interviewer Follow-up Question:
* *"Why did you use 6 separate agents instead of a single prompt?"*

---

## 3. The 2-Minute Architecture Explanation

> "I'd love to walk you through the architecture of Pharmalyx/Pharmalyx.
>
> The problem we're solving is that evaluating a drug for a new indication requires manual searching across literature, clinical trial registries, and pharmacology databases, which is slow and prone to human error or LLM hallucination.
>
> To solve this, I designed a multi-agent microservice architecture:
>
> When the Flutter app sends an HTTP POST request to FastAPI, the request is validated using Pydantic models and passed to our pipeline orchestrator.
>
> First, Agent 1 anchors the canonical drug molecule name and target indication.
> Second, Agent 2 fires concurrent async HTTP requests using `httpx` and `asyncio.gather` to fetch XML abstracts from PubMed and JSON study protocols from ClinicalTrials.gov.
> Third, Agent 3 converts paper abstracts into 768-dimensional vector embeddings using Google's `text-embedding-004` and computes cosine similarity against the query embedding. It combines similarity with journal impact factor, logarithmic citation counts, and study design weights into a composite Evidence Quality Score.
> Fourth, Agent 4 extracts claim sentences, computes Jaccard topic overlap, and uses Gemini NLI inference to flag opposing scientific conclusions with a threshold of 0.72.
> Finally, Agents 5 and 6 synthesize the evidence into 17 repurposing sections, generate BibTeX citations, CSV exports, and perform pre-export report validation.
>
> Session contexts and API responses are persisted asynchronously using `aiosqlite`."

### Expected Interviewer Follow-up Question:
* *"How did you handle external API failures or rate limits?"*

---

## 4. The 5-Minute Deep-Dive Technical Explanation

> "Let me walk you through the end-to-end design, algorithms, and engineering decisions behind Pharmalyx/Pharmalyx.
>
> ### Problem & Architecture
> Evaluating drug repurposing candidates requires cross-referencing scientific literature, trial phases, and conflicting clinical evidence. Generic LLM calls hallucinate PMIDs and drift away from the target drug over multi-turn conversations. To fix this, I engineered a 6-agent pipeline where each stage enforces strict Pydantic schemas.
>
> ### Pipeline Flow & Algorithms
> 1. **Molecule Grounding (Agent 1 QUA)**: Extracts the canonical drug name, target indication, and intent into a `StructuredQuery` schema. This context is injected into every downstream prompt to guarantee 100% molecule anchoring.
> 2. **Async Concurrent Retrieval (Agent 2 RA)**: Calls PubMed Entrez XML endpoints and ClinicalTrials.gov v2 REST APIs concurrently using `asyncio.gather` and `httpx.AsyncClient(timeout=30)`. Transient network errors are retried using `tenacity` exponential backoff.
> 3. **Composite Evidence Quality Score (Agent 3 ERA)**: Documents are ranked using the formula:
>    $$\text{EQS} = 0.35\text{Sim}(q,d) + 0.20\text{IF}(d) + 0.15\text{Rec}(d) + 0.15\text{Cite}(d) + 0.15\text{StudyType}(d)$$
>    We use logarithmic citation scaling $\frac{\ln(1+\text{Cite})}{\ln(1+\text{Max})}$ to compress outliers, exponential recency decay $\exp(-0.1\Delta t)$, and evidence hierarchy weights (Meta-Analysis=1.0, RCT=0.8).
> 4. **Contradiction Detection via NLI (Agent 4 CDA)**: Extracts claim sentences matching outcome keywords, pairs claims across documents sharing pharmaceutical entities, and computes $\text{ContraScore} = P(\text{Contradiction}) \times \text{JaccardTopicOverlap}$. Pairs exceeding $\theta=0.72$ receive high-priority warning badges.
> 5. **Synthesis & Validation (Agents 5 & 6)**: Synthesizes evidence into 17 repurposing sections with inline citations. Agent 6 formats UI cards, BibTeX files, CSV streams, and runs `validate_report_for_export()` to verify report completeness before PDF export.
>
> ### Database & Resiliency
> We use SQLite with `aiosqlite` for non-blocking I/O. Multi-turn chat sessions maintain a 10-message sliding window history in the `sessions` table. A secondary LLM provider (Groq running `llama-3.3-70b-versatile`) acts as an automated failover if Gemini API calls fail.
>
> ### Future System Design Improvements
> If scaling to high production traffic, I would replace single-file SQLite with PostgreSQL and Redis caching, add JWT authentication headers, restrict CORS wildcard origins, and integrate spaCy BioNER for entity extraction."

### Expected Interviewer Follow-up Questions:
1. *"Why logarithmic scaling for citations instead of simple linear min-max normalization?"*
2. *"What happens if Gemini embedding API fails?"* (Answer: System falls back to `_hash_vector` 768-dim MD5 word hash arrays).
3. *"How would you prevent prompt injection?"*
