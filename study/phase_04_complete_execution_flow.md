# PHASE 4 — COMPLETE EXECUTION FLOW

This document traces a real query through every single line of execution across the application stack.

---

## Example Scenario Query
> **"Evaluate the repurposing potential of Montelukast for pediatric asthma."**

---

## Step 1: User Input & Action (Flutter UI)
* **File Executing**: `lib/screens/research_chat_screen.dart`
* **Class / Function**: `_ResearchChatScreenState._sendMessage()`
* **Input Received**: User text in `TextEditingController`.
* **Action**: User types the query string and clicks the Send button or presses Enter.
* **Output Produced**: Triggers `context.read<AppState>().submitResearchQuery(rawQuery)`.
* **Error Handling**: If text is empty/whitespace, execution returns immediately without triggering network calls.

---

## Step 2: State Management & Service Invocation
* **File Executing**: `lib/providers/app_state.dart`
* **Class / Function**: `AppState.submitResearchQuery(String rawQuery)`
* **Input Received**: `rawQuery = "Evaluate the repurposing potential of Montelukast for pediatric asthma."`
* **Action**:
  1. Sets `_isResearching = true` and notifies UI listeners to render loading spinner.
  2. Appends user message to `_researchChatMessages`.
  3. Formats existing chat history into JSON map array.
  4. Calls `PharmalyxApiService.submitQuery()`.
* **Output Produced**: `Future<PharmalyxQueryResponse>` invocation.
* **Error Handling**: Catches network exceptions, sets `_researchError`, appends error message to chat, sets `_isResearching = false`.

---

## Step 3: Frontend HTTP Request Serialization
* **File Executing**: `lib/services/pharmalyx_api_service.dart`
* **Class / Function**: `PharmalyxApiService.submitQuery()`
* **Input Received**: `rawQuery`, `sessionId`, `conversationHistory`, `verbosity = "standard"`.
* **Action**: Constructs JSON map payload:
  ```json
  {
    "raw_query": "Evaluate the repurposing potential of Montelukast for pediatric asthma.",
    "session_id": "7b8f9e01-...",
    "conversation_history": [],
    "user_preferences": {"verbosity": "standard", "temporal_preference": "recent", "study_type_preference": ["all"]}
  }
  ```
  Sends HTTP `POST` to `http://localhost:8000/api/v1/query` with `Content-Type: application/json` and a 90-second timeout.
* **Output Produced**: Raw HTTP POST request packet over network.
* **Error Handling**: If timeout (90s) expires or status code $\neq 200$, throws `Exception(errorData['detail'])`.

---

## Step 4: FastAPI Router & Request Validation
* **File Executing**: `backend/routes/query.py` & `backend/main.py`
* **Class / Function**: `execute_query(request: QueryRequest, services=Depends(get_services))`
* **Input Received**: HTTP Request stream payload.
* **Action**:
  1. FastAPI parses JSON payload and validates it against `QueryRequest` Pydantic model (`backend/models/schemas.py`).
  2. Resolves dependency `get_services()` returning `(AgentPipeline, SessionService)`.
  3. Fetches or creates session context via `session_service.get_session(request.session_id)`.
  4. Invokes `pipeline.run(request)`.
* **Output Produced**: Validated `request` (`QueryRequest` object).
* **Error Handling**: If `raw_query` is empty, returns HTTP `400 Bad Request`. If Pydantic parsing fails, returns HTTP `422 Unprocessable Entity`.

---

## Step 5: Orchestrator Pipeline Initiation
* **File Executing**: `backend/orchestrator/pipeline.py`
* **Class / Function**: `AgentPipeline.run(request: QueryRequest) -> QueryResponse`
* **Input Received**: `request: QueryRequest` object.
* **Action**: Starts pipeline timer (`pipeline_start = time.time()`), logs query execution, and sequentially delegates to all 6 agents.

---

## Step 6: Agent 1 — Query Understanding Agent (QUA)
* **File Executing**: `backend/agents/qua/agent.py`
* **Class / Function**: `QueryUnderstandingAgent.process()`
* **Input Received**: `raw_query`, `conversation_history`, `user_preferences`.
* **Action**: Calls `GeminiService.generate_json()` with `QUA_SYSTEM_PROMPT`.
* **Output Produced**: `StructuredQuery` schema instance containing **Molecule Grounding**:
  - `primary_molecule`: `"Montelukast"`
  - `molecule_identified`: `true`
  - `target_indication`: `"Pediatric Asthma"`
  - `patient_population`: `"Pediatric Patients"`
  - `user_intent`: `IntentType.DRUG_REPURPOSING`
  - `pubmed_query_string`: `"\"Montelukast\"[TIAB] AND \"Pediatric Asthma\"[TIAB]"`
  - `clinicaltrials_params`: `{"condition": "Pediatric Asthma", "intervention": "Montelukast"}`
* **Error Handling**: If Gemini API fails, calls `_fallback_query()`, returning fallback grounding with `molecule_identified = false` and `primary_molecule = "Unspecified Molecule"`.

---

## Step 7: Agent 2 — Retrieval Agent (RA)
* **File Executing**: `backend/agents/retrieval/agent.py` & `backend/agents/retrieval/connectors/*.py`
* **Class / Function**: `RetrievalAgent.process(sq: StructuredQuery)`
* **Input Received**: `StructuredQuery` from QUA.
* **Action**: Fires concurrent async calls via `asyncio.gather()`:
  1. `_fetch_pubmed_safe`: Calls `PubMedConnector.search()` $\rightarrow$ gets PMIDs $\rightarrow$ calls `fetch_abstracts()` $\rightarrow$ parses XML into `UnifiedDocument` instances.
  2. `_fetch_clinical_trials_safe`: Calls `ClinicalTrialsConnector.search(condition="Pediatric Asthma", intervention="Montelukast")` $\rightarrow$ parses ClinicalTrials v2 JSON.
  3. `_fetch_drugbank_safe`: Calls `DrugBankConnector.get_drug("Montelukast")`.
  4. Calculates keyword relevance scores (`doc.molecule_relevance`, `doc.indication_relevance`).
  5. Deduplicates documents by PMID, NCT ID, or normalized title (`_deduplicate()`).
* **Output Produced**: `RetrievalResult` containing `list[UnifiedDocument]` (e.g. 25 unique documents) and `RetrievalStats`.
* **Error Handling**: Each connector is wrapped in an individual `try-except` block. If PubMed fails, it sets `pubmed_status = SourceStatus.ERROR` and returns `[]` without cancelling ClinicalTrials or DrugBank calls.

---

## Step 8: Agent 3 — Evidence Ranking Agent (ERA)
* **File Executing**: `backend/agents/ranking/agent.py`
* **Class / Function**: `EvidenceRankingAgent.process()`
* **Input Received**: `documents: list[UnifiedDocument]`, `structured_query: StructuredQuery`.
* **Action**:
  1. Gets query vector embedding via `GeminiService.get_query_embedding()`.
  2. Gets document vector embeddings via `_batch_embed_documents()`.
  3. Classifies study design types in batch via `_batch_classify_study_types()` (e.g. RCT, Meta-Analysis, Cohort).
  4. Computes composite **Evidence Quality Score (EQS)** for each document using the mathematical formula:
     $$\text{EQS}(d) = 0.35\cdot\text{Sim}(q,d) + 0.20\cdot\text{IF}(d) + 0.15\cdot\text{Rec}(d) + 0.15\cdot\text{Cite}(d) + 0.15\cdot\text{StudyType}(d)$$
  5. Sorts documents by `eqs_score` descending.
* **Output Produced**: `list[RankedDocument]` (e.g. top 25 ranked documents).
* **Error Handling**: If vector embedding API fails, falls back to `_hash_vector()`. If study type classification fails, sets `study_type = "unknown"` (quality weight $0.15$).

---

## Step 9: Agent 4 — Contradiction Detection Agent (CDA)
* **File Executing**: `backend/agents/contradiction/agent.py`
* **Class / Function**: `ContradictionDetectionAgent.process()`
* **Input Received**: `ranked_documents` (top 20), `top_n = 20`.
* **Action**:
  1. Extracts claim sentences matching outcome keywords (`_extract_claims()`).
  2. Groups claims by shared pharmaceutical entities (`_group_by_entity()`).
  3. Forms cross-document claim pairs.
  4. Computes Jaccard Topic Overlap $\text{TopicOverlap}(c_i, c_j)$. If $< 0.20$, skips NLI.
  5. Calls `GeminiService.nli_inference()` to obtain $P(\text{Contradiction})$.
  6. Calculates $\text{ContraScore}(c_i, c_j) = P(\text{Contradiction}) \times \text{TopicOverlap}$.
  7. If $\text{ContraScore} \ge 0.72$, flags pair as a contradiction.
  8. Generates PhD-level explanation via `_generate_explanation()`.
* **Output Produced**: `ContradictionReport` containing `list[ContradictionPair]` and alert flags.
* **Error Handling**: If no claims exist or $<2$ documents are present, returns empty `ContradictionReport()`. If NLI call fails, returns neutral probabilities.

---

## Step 10: Agent 5 — Summarisation Agent (SA)
* **File Executing**: `backend/agents/summarisation/agent.py`
* **Class / Function**: `SummarisationAgent.process()`
* **Input Received**: `ranked_documents`, `contradiction_report`, `sq: StructuredQuery`.
* **Action**:
  1. Serializes top 10 ranked documents and top contradiction alerts into JSON context.
  2. Calls `GeminiService.generate_json()` with `SA_REPURPOSING_PROMPT`.
  3. Generates synthesis across **17 Drug Repurposing Sections** (Executive Summary, Molecule Overview, Target Indication Analysis, Clinical Synthesis, Patent/IP Landscape, FTO, Market Opportunity, Regulatory Feasibility, Final Decision GO/NO-GO).
* **Output Produced**: `EvidenceSummary` object containing text for all 17 sections.
* **Error Handling**: If Gemini generation fails, calls `_fallback_summary()` returning fallback text with `evidence_strength = EvidenceStrength.INSUFFICIENT`.

---

## Step 11: Agent 6 — Response Generation Agent (RGA)
* **File Executing**: `backend/agents/response/agent.py`
* **Class / Function**: `ResponseGenerationAgent.process()`
* **Input Received**: All prior agent outputs (`sq`, `ranked_documents`, `contradiction_report`, `evidence_summary`).
* **Action**:
  1. Constructs `list[EvidenceCard]` for top 20 ranked documents (attaching contradiction badges).
  2. Constructs `list[ContradictionAlert]` for flagged contradiction pairs.
  3. Assembles Markdown executive response text via `GeminiService.generate_json()`.
  4. Generates BibTeX citation string (`_generate_bibtex()`) and CSV rows (`_generate_csv_rows()`).
  5. Performs **Pre-Export PDF Validation** (`validate_report_for_export()`) checking molecule grounding, indication, card count, and summary presence.
* **Output Produced**: Final validated `QueryResponse` Pydantic object.

---

## Step 12: FastAPI Response Serialization & Session Update
* **File Executing**: `backend/routes/query.py`
* **Class / Function**: `execute_query()` completion.
* **Action**:
  1. Receives `final_response: QueryResponse` from orchestrator.
  2. Asynchronously updates session database:
     `await sessions.add_message(session_id, "user", raw_query)`
     `await sessions.add_message(session_id, "assistant", response.response_text)`
  3. Serializes `QueryResponse` to JSON and returns HTTP 200 OK header.
* **Output Produced**: HTTP 200 Response Packet.

---

## Step 13: Frontend Deserialization & UI Render
* **File Executing**: `lib/services/pharmalyx_api_service.dart` & `lib/providers/app_state.dart`
* **Class / Function**: `PharmalyxQueryResponse.fromJson()`, `AppState.submitResearchQuery()` completion.
* **Action**:
  1. `PharmalyxApiService` parses HTTP response JSON into `PharmalyxQueryResponse` Dart object.
  2. `AppState` assigns `_latestResearchResponse = response` and appends assistant message to `_researchChatMessages`.
  3. `AppState` adds summary to `_history`.
  4. Calls `notifyListeners()`.
  5. Flutter UI widgets (`ResearchChatScreen`, `EvidenceResultsScreen`, `ReportPreviewScreen`) rebuild automatically, rendering Markdown summary text, evidence cards with EQS scores, contradiction badges, and recommendation tags.
