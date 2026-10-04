# AIML DEEP DIVE: THE 6 AI AGENTS & CODE EXPLANATION

This document is specifically tailored for **AI/ML students and interviewers**. It breaks down the AI algorithms, LLM prompt engineering, Natural Language Inference (NLI), Vector Embeddings, RAG (Retrieval-Augmented Generation), Information Extraction (NER), and mathematical ranking formulas powering the 6 agents.

---

## 1. AI/ML Architecture Overview

```
                        ┌─────────────────────────────────────┐
                        │      USER NATURAL LANGUAGE QUERY    │
                        └──────────────────┬──────────────────┘
                                           │
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 1: QUERY UNDERSTANDING AGENT (QUA)                                                 │
│ • Task: Intent Classification, Entity Extraction & Molecule Grounding                   │
│ • Model: Gemini 2.5 Flash (temperature=0.1, response_mime_type="application/json")      │
│ • Concept: Zero-shot Information Extraction & Constraint-based Grounding              │
└──────────────────────────────────────────┬──────────────────────────────────────────────┘
                                           │ StructuredQuery (Molecule Anchors)
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 2: RETRIEVAL AGENT (RA)                                                           │
│ • Task: Multi-source RAG Retrieval (PubMed, ClinicalTrials.gov, DrugBank)                │
│ • Technique: Concurrent API fetching, keyword relevance scoring & deduplication          │
└──────────────────────────────────────────┬──────────────────────────────────────────────┘
                                           │ Raw Unified Documents
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 3: EVIDENCE RANKING AGENT (ERA)                                                   │
│ • Task: Mathematical Vector Ranking via Evidence Quality Score (EQS)                   │
│ • Models: text-embedding-004 (768-dim dense vectors) + Gemini Study Classifier           │
│ • Math: EQS = α·Sim(q,d) + β·IF(d) + γ·Rec(d) + δ·Cite(d) + ε·StudyType(d)              │
└──────────────────────────────────────────┬──────────────────────────────────────────────┘
                                           │ Ranked Documents (Sorted by EQS)
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 4: CONTRADICTION DETECTION AGENT (CDA)                                            │
│ • Task: Pairwise Scientific Contradiction Detection                                     │
│ • Technique: Outcome Keyword Sentence Splitting + Jaccard Topic Overlap                  │
│ • Model: Gemini NLI Inference (Premise vs Hypothesis -> P(Contradiction))               │
│ • Math: ContraScore = P(Contradiction) × JaccardTopicOverlap >= 0.72                     │
└──────────────────────────────────────────┬──────────────────────────────────────────────┘
                                           │ Contradiction Report & Flagged Pairs
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 5: SUMMARISATION AGENT (SA)                                                       │
│ • Task: Multi-document Abstractive Synthesis across 17 Drug Repurposing Sections        │
│ • Model: Gemini 2.5 Flash (temperature=0.3)                                             │
│ • Technique: Grounded RAG Summarization with inline citations [1], [2]                  │
└──────────────────────────────────────────┬──────────────────────────────────────────────┘
                                           │ 17-Section Evidence Summary
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 6: RESPONSE GENERATION AGENT (RGA)                                                │
│ • Task: Final Response Formatting, UI Cards, BibTeX/CSV Export & Pre-PDF Validation     │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Agent 1: Query Understanding Agent (QUA) — `backend/agents/qua/agent.py`

### AIML Role
Natural Language Understanding (NLU), Intent Classification, Named Entity Recognition (NER) framing, and **Molecule Grounding**.

### Code Breakdown
```python
# System prompt instructs Gemini to act as a pharmaceutical query analyst
result = await self.gemini.generate_json(
    system_prompt=prompt,
    user_prompt=raw_query,
    temperature=0.1, # Low temperature for deterministic classification
)
```

### AIML Concepts Applied:
1. **Low Temperature Inference ($T=0.1$)**: Lowering temperature reduces sampling randomness in the LLM softmax layer ($P(w_i) = \frac{\exp(z_i/T)}{\sum_j \exp(z_j/T)}$), forcing the model to select highest-probability tokens for classification.
2. **Molecule Grounding**: Prevents "context drift" in downstream LLM calls. If the user query contains *"Montelukast"*, it extracts `primary_molecule="Montelukast"` and `molecule_identified=True`. If no molecule is found, it explicitly sets `primary_molecule="Unspecified Molecule"` and `molecule_identified=False`.
3. **Intent Classification**: Maps query to 1 of 7 discrete intent classes (`drug_repurposing`, `evidence_retrieval`, `drug_interaction`, `clinical_trial`, `contradiction_check`, `drug_comparison`, `general_summary`).

---

## 3. Agent 2: Retrieval Agent (RA) — `backend/agents/retrieval/agent.py`

### AIML Role
The **Retrieval Phase** of a RAG (Retrieval-Augmented Generation) pipeline.

### Code Breakdown
```python
results = await asyncio.gather(
    self._fetch_pubmed_safe(sq, stats),
    self._fetch_clinical_trials_safe(sq, stats),
    self._fetch_drugbank_safe(sq, stats),
    return_exceptions=True,
)
```

### AIML Concepts Applied:
1. **Multi-Source RAG Retrieval**: Fetches unstructured text (abstracts) and structured trial protocols from external domain-specific knowledge bases.
2. **Relevance Keyword Scoring**:
   ```python
   if sq.grounding.molecule_identified and sq.grounding.primary_molecule.lower() in text:
       doc.molecule_relevance = 1.0
   ```
3. **Deduplication**: Uses identifier hash tables (`pmid`, `nct_id`) and string normalization to remove duplicate documents before vector embedding.

---

## 4. Agent 3: Evidence Ranking Agent (ERA) — `backend/agents/ranking/agent.py`

### AIML Role
Vector Representation, Semantic Similarity, Feature Engineering, and Composite Mathematical Ranking.

### Code Breakdown & Math Equations
ERA converts text into 768-dimensional continuous vector embeddings using Google's `text-embedding-004` model.

#### Equation 1: Cosine Similarity
$$\text{Sim}(\mathbf{q}, \mathbf{d}) = \frac{\mathbf{q} \cdot \mathbf{d}}{\|\mathbf{q}\|_2 \|\mathbf{d}\|_2} = \frac{\sum_{i=1}^{768} q_i d_i}{\sqrt{\sum_{i=1}^{768} q_i^2} \sqrt{\sum_{i=1}^{768} d_i^2}}$$

In Python:
```python
a_arr = np.array(a, dtype=np.float32)
b_arr = np.array(b, dtype=np.float32)
dot = np.dot(a_arr, b_arr)
norm_a = np.linalg.norm(a_arr)
norm_b = np.linalg.norm(b_arr)
return float(dot / (norm_a * norm_b))
```

#### Equation 2: Composite Evidence Quality Score (EQS)
$$\text{EQS}(d) = \alpha \cdot \text{Sim}(q,d) + \beta \cdot \text{IF}(d) + \gamma \cdot \text{Rec}(d) + \delta \cdot \text{Cite}(d) + \varepsilon \cdot \text{StudyType}(d)$$

Where default weights are $\alpha=0.35, \beta=0.20, \gamma=0.15, \delta=0.15, \varepsilon=0.15$.

* **Impact Factor Normalization**: $\text{IF}_{\text{norm}}(d) = \min\left(\frac{\text{IF}(d)}{\max(\text{MaxIF}, 1)}, 1.0\right)$
* **Exponential Recency Decay**: $\text{Rec}(d) = \exp\left(-0.1 \times (2025 - Y_{\text{pub}})\right)$
* **Logarithmic Citation Normalization**: $\text{Cite}(d) = \frac{\ln(1 + \text{Citations}(d))}{\ln(1 + \text{MaxCitations})}$
* **Study Type Quality Weight**: Meta-Analysis = $1.0$, RCT = $0.8$, Cohort = $0.6$, Case Report = $0.2$.

---

## 5. Agent 4: Contradiction Detection Agent (CDA) — `backend/agents/contradiction/agent.py`

### AIML Role
Natural Language Inference (NLI), Claim Extraction, Topic Overlap Computation, and Pairwise Contradiction Scoring.

### Code Breakdown & Math Equations

#### Step 1: Claim Extraction & Sentence Splitting
Sentences are extracted if they contain outcome keywords (`significantly reduced`, `improved`, `p<0.05`, `ineffective`).

#### Step 2: Jaccard Topic Overlap
$$\text{Jaccard}(c_1, c_2) = \frac{|E(c_1) \cap E(c_2)|}{|E(c_1) \cup E(c_2)|}$$
Where $E(c_k)$ is the set of entity words in claim sentence $c_k$. If $\text{Jaccard} < 0.20$, the pair is skipped to avoid comparing unrelated topics.

#### Step 3: NLI Inference via Gemini
Gemini is passed two claim sentences (Premise vs. Hypothesis) and predicts a categorical probability distribution:
$$P(\text{Entailment}) + P(\text{Neutral}) + P(\text{Contradiction}) = 1.0$$

#### Step 4: ContraScore Calculation
$$\text{ContraScore}(c_1, c_2) = P(\text{Contradiction}) \times \text{Jaccard}(c_1, c_2)$$

If $\text{ContraScore} \ge 0.72$, the pair is flagged as a contradictory scientific finding.

---

## 6. Agent 5: Summarisation Agent (SA) — `backend/agents/summarisation/agent.py`

### AIML Role
Abstractive Multi-Document Summarization, Grounded Synthesis, and Hallucination Control.

### AIML Concepts Applied:
1. **Multi-Document Synthesis**: Accepts top 10 ranked documents sorted by EQS score and synthesizes them across **17 drug repurposing research sections** (Executive Summary, Target Indication Analysis, Clinical Evidence Synthesis, Patent/IP Landscape, Market Opportunity, Regulatory Feasibility, GO/NO-GO Recommendation).
2. **Citation Anchoring**: Prompts mandate inline citations `[1]`, `[2]` linked to real PMIDs, forcing the LLM to ground assertions in retrieved evidence.
3. **Controlled Fallback**: If LLM output fails JSON validation, `_fallback_summary()` returns an explicit default object with `evidence_strength = "Insufficient"`, preventing system crashes.

---

## 7. Agent 6: Response Generation Agent (RGA) — `backend/agents/response/agent.py`

### AIML Role
Post-processing, Response Assembly, Export Payload Formatting, and Validation.

### AIML Concepts Applied:
1. **UI Card Construction**: Maps `RankedDocument` objects into `EvidenceCard` models, attaching contradiction warning badges if PMIDs match flagged contradiction pairs from Agent 4.
2. **Pre-Export Validation (`validate_report_for_export`)**: Evaluates whether the generated report contains valid molecule grounding, target indication, non-empty cards, and summary text before allowing PDF export.
