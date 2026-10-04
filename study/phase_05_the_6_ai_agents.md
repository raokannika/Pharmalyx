# PHASE 5 — THE 6 AI AGENTS IN-DEPTH

This document provides a technical deep-dive into each of the 6 agents forming the AI research intelligence pipeline.

---

## Agent 1 — Query Understanding Agent (QUA)

### Overview & Responsibilities
The Query Understanding Agent (QUA) is the entry point of the pipeline. Its job is to parse raw natural language user queries, perform **Molecule Grounding**, classify research intent, extract named entities, and format search queries for downstream connectors.

### Key Internal Processes
1. **Molecule Grounding**: Evaluates whether the user query names a specific active pharmaceutical molecule (e.g. *Montelukast*, *Metformin*, *Propranolol*). If identified, it sets `molecule_identified = true` and canonicalizes `primary_molecule`. If no drug is named, it sets `primary_molecule = "Unspecified Molecule"` and `molecule_identified = false`.
2. **Intent Classification**: Classifies intent into one of 7 enum values (`drug_repurposing`, `evidence_retrieval`, `drug_interaction`, `clinical_trial`, `contradiction_check`, `drug_comparison`, `general_summary`).
3. **Target Indication & Population Extraction**: Extracts target disease/condition (`pediatric asthma`), patient cohort (`pediatric patients`), and therapy area (`Respiratory`).
4. **Search String Generation**: Constructs PubMed search string (`"Montelukast"[TIAB] AND "pediatric asthma"[TIAB]`) and ClinicalTrials.gov parameters (`{"condition": "pediatric asthma", "intervention": "Montelukast"}`).

### Prompts & Schema Contracts
* **LLM Used**: Gemini 2.5 Flash (`temperature=0.1`).
* **Output Schema**: `StructuredQuery` Pydantic model (`backend/models/schemas.py`).
* **System Prompt**: `QUA_SYSTEM_PROMPT` in `backend/agents/qua/agent.py`.

---

## Agent 2 — Retrieval Agent (RA)

### Overview & Responsibilities
The Retrieval Agent (RA) executes multi-source document retrieval across external biomedical APIs, normalizes raw payloads into a unified schema, and tracks source health statuses.

### Key Internal Processes
1. **Parallel Execution**: Uses `asyncio.gather()` to query PubMed, ClinicalTrials.gov, and DrugBank concurrently.
2. **Source Status Tracking**: Records independent status flags (`success`, `empty`, `unavailable`, `timeout`, `error`) for each source in `RetrievalStats`.
3. **Data Normalization**: Translates raw NCBI XML and ClinicalTrials v2 JSON into `UnifiedDocument` instances.
4. **Relevance Scoring**: Computes keyword relevance flags for molecule (`doc.molecule_relevance`) and indication (`doc.indication_relevance`).
5. **Deduplication**: Filters out duplicate documents matching PMID, NCT ID, or normalized title strings (`_deduplicate()`).

### Real vs. Prototype Connectors
* **PubMed**: Real live Entrez API (`esearch.fcgi` and `efetch.fcgi`).
* **ClinicalTrials.gov**: Real live v2 API (`/api/v2/studies`).
* **DrugBank**: Real REST connector code present, but defaults to disabled/empty if no paid API key is present in `.env`.

---

## Agent 3 — Evidence Ranking Agent (ERA)

### Overview & Responsibilities
The Evidence Ranking Agent (ERA) re-ranks all retrieved documents using a composite mathematical formula called the **Evidence Quality Score (EQS)**.

### Mathematical Breakdown of EQS Score
$$\text{EQS}(d) = \alpha \cdot \text{Sim}(q,d) + \beta \cdot \text{IF}(d) + \gamma \cdot \text{Rec}(d) + \delta \cdot \text{Cite}(d) + \varepsilon \cdot \text{StudyType}(d)$$

Default Weights: $\alpha=0.35, \beta=0.20, \gamma=0.15, \delta=0.15, \varepsilon=0.15$

#### Component Definitions:
1. **Semantic Similarity ($\text{Sim}(q,d)$)**: Cosine similarity between 768-dim query vector $\mathbf{v}_q$ and document abstract vector $\mathbf{v}_d$:
   $$\text{Sim}(q,d) = \frac{\mathbf{v}_q \cdot \mathbf{v}_d}{\|\mathbf{v}_q\|_2 \|\mathbf{v}_d\|_2}$$
2. **Journal Impact Factor ($\text{IF}(d)$)**: Normalised impact factor capped at 1.0:
   $$\text{IF}(d) = \min\left(\frac{\text{ImpactFactor}(d)}{\max(\text{MaxIF}, 1)}, 1.0\right)$$
3. **Publication Recency ($\text{Rec}(d)$)**: Exponential decay function based on current year $Y_{\text{curr}} = 2025$:
   $$\text{Rec}(d) = \exp\left(-0.1 \times (2025 - Y_{\text{pub}})\right)$$
4. **Citation Impact ($\text{Cite}(d)$)**: Log-normalized citation score:
   $$\text{Cite}(d) = \frac{\ln(1 + \text{Citations}(d))}{\ln(1 + \text{MaxCitations})}$$
5. **Study Methodology Quality ($\text{StudyType}(d)$)**: Evidence hierarchy weight:
   - Meta-Analysis / Systematic Review: $1.0 - 0.9$
   - Randomized Controlled Trial (RCT): $0.8$
   - Cohort Study: $0.6$
   - Case-Control / Cross-Sectional: $0.5 - 0.4$
   - In-Vitro / Computational: $0.3 - 0.25$
   - Case Report / Unknown: $0.2 - 0.15$

### Trace Calculation Example
For a 2024 RCT paper with 50 citations, Impact Factor 10, Cosine Similarity 0.82 (Max Citations=500, Max IF=30):
* $\text{Sim} = 0.82 \rightarrow 0.35 \times 0.82 = 0.2870$
* $\text{IF} = 10 / 30 = 0.3333 \rightarrow 0.20 \times 0.3333 = 0.0667$
* $\text{Rec} = e^{-0.1(2025-2024)} = e^{-0.1} = 0.9048 \rightarrow 0.15 \times 0.9048 = 0.1357$
* $\text{Cite} = \ln(51) / \ln(501) = 3.9318 / 6.2166 = 0.6325 \rightarrow 0.15 \times 0.6325 = 0.0949$
* $\text{StudyType} = 0.80 (\text{RCT}) \rightarrow 0.15 \times 0.80 = 0.1200$
* **Composite EQS Score** $= 0.2870 + 0.0667 + 0.1357 + 0.0949 + 0.1200 = \mathbf{0.7043}$

### Time Complexity
* Vector embeddings: $\mathcal{O}(N \cdot D)$ where $N$ is document count and $D=768$.
* Pairwise Cosine Similarity: $\mathcal{O}(N \cdot D)$.
* Sorting: $\mathcal{O}(N \log N)$.
* Total Time Complexity: $\mathcal{O}(N \cdot D + N \log N)$. Highly efficient for $N \le 50$.

---

## Agent 4 — Contradiction Detection Agent (CDA)

### Overview & Responsibilities
The Contradiction Detection Agent (CDA) is the novel core of Pharmalyx. It extracts research claim sentences across different papers, groups them by shared entity, and uses Gemini NLI inference to flag opposing scientific conclusions.

### Mathematical Formulation
$$\text{ContraScore}(c_i, c_j) = P(\text{Contradiction} \mid \text{NLI}(c_i, c_j)) \times \text{TopicOverlap}(c_i, c_j)$$

#### Jaccard Topic Overlap:
$$\text{TopicOverlap}(c_i, c_j) = \frac{|E(c_i) \cap E(c_j)|}{|E(c_i) \cup E(c_j)|}$$
Where $E(c_k)$ is the set of extracted pharmaceutical entities in claim sentence $c_k$.

#### Contradiction Threshold:
$$\theta = 0.72$$
If $\text{ContraScore}(c_i, c_j) \ge 0.72$, the pair is flagged as a potential contradiction. Pairs with $\text{ContraScore} \ge 0.85$ receive a `Severity.HIGH` rating.

### Implementation Reality
* **Claim Sentence Splitting**: Uses regex rule-based sentence splitting looking for outcome keywords (`significantly reduced`, `improved`, `p<`, `ineffective`).
* **Entity Extraction**: Uses capitalized word heuristic matching (`_extract_simple_entities`).
* **NLI Inference**: Calls Gemini LLM with a specialized prompt requesting $P(\text{Entailment}), P(\text{Neutral}), P(\text{Contradiction})$.
* **Explanation Generation**: For top flagged pairs, Gemini generates a 3-sentence PhD-level reconciliation explanation.

---

## Agent 5 — Summarisation Agent (SA)

### Overview & Responsibilities
The Summarisation Agent (SA) synthesizes evidence across **17 drug repurposing research sections**, maintaining strict molecule anchoring to prevent context drift.

### The 17 Drug Repurposing Report Sections
1. `executive_summary`
2. `molecule_overview`
3. `current_approved_uses`
4. `target_indication_analysis`
5. `unmet_medical_need`
6. `clinical_evidence_synthesis`
7. `ongoing_completed_trials`
8. `patent_ip_landscape`
9. `fto_considerations`
10. `market_opportunity`
11. `competitive_landscape`
12. `regulatory_feasibility`
13. `evidence_strength`
14. `evidence_strength_rationale`
15. `contradictions_uncertainties`
16. `risks_limitations`
17. `repurposing_opportunity_assessment` / `final_decision_recommendation`

### Hallucination Control Strategies
* **Molecule Anchoring**: Prompt template explicitly passes `primary_molecule` and `target_indication` anchors into system instructions.
* **Inline Citation Requirement**: Instructs LLM to cite ranked document indices `[1]`, `[2]` directly from provided document context.
* **Controlled Fallback**: If Gemini fails to output valid JSON, `_fallback_summary()` returns a safe default summary object rated as `EvidenceStrength.INSUFFICIENT`.

---

## Agent 6 — Response Generation Agent (RGA)

### Overview & Responsibilities
The Response Generation Agent (RGA) is the final agent in the pipeline. It compiles outputs from all 5 preceding agents into the final `QueryResponse` payload, builds UI evidence cards and contradiction alerts, formats export files, and validates report completeness.

### Key Internal Functions
1. `_build_evidence_cards()`: Converts `RankedDocument` models into UI `EvidenceCard` models, attaching contradiction warning badges if PMIDs match flagged pairs.
2. `_build_contradiction_alerts()`: Constructs high-priority `ContradictionAlert` UI components.
3. `_generate_bibtex()`: Formats top 10 documents into standard `@article{key, title=..., author=..., journal=..., year=..., pmid=...}` BibTeX blocks.
4. `_generate_csv_rows()`: Converts document fields into tabular dictionary rows for CSV download.
5. `validate_report_for_export()`: Performs pre-PDF export validation. Checks if `molecule_identified` is true, `target_indication` is set, evidence cards exist, and executive summary is non-empty.
