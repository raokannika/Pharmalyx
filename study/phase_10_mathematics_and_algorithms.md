# PHASE 10 — MATHEMATICS AND ALGORITHMS

This document provides a mathematical breakdown of every algorithm, formula, and scoring metric in the application codebase.

---

## 1. Cosine Similarity Formula

### Mathematical Definition
Given two $D$-dimensional vectors $\mathbf{a}, \mathbf{b} \in \mathbb{R}^D$ (where $D=768$), the cosine similarity is the cosine of the angle between them:

$$\text{Sim}(\mathbf{a}, \mathbf{b}) = \cos(\theta) = \frac{\mathbf{a} \cdot \mathbf{b}}{\|\mathbf{a}\|_2 \|\mathbf{b}\|_2} = \frac{\sum_{i=1}^{D} a_i b_i}{\sqrt{\sum_{i=1}^{D} a_i^2} \sqrt{\sum_{i=1}^{D} b_i^2}}$$

### Numerical Example
Suppose $\mathbf{a} = [0.6, 0.8]$ and $\mathbf{b} = [0.8, 0.6]$:
* Dot product $\mathbf{a} \cdot \mathbf{b} = (0.6 \times 0.8) + (0.8 \times 0.6) = 0.48 + 0.48 = 0.96$.
* Norm $\|\mathbf{a}\|_2 = \sqrt{0.36 + 0.64} = 1.0$.
* Norm $\|\mathbf{b}\|_2 = \sqrt{0.64 + 0.36} = 1.0$.
* $\text{Sim}(\mathbf{a}, \mathbf{b}) = 0.96 / (1.0 \times 1.0) = \mathbf{0.96}$.

### Implementation in Project
`backend/agents/ranking/agent.py` (`_cosine_similarity`):
```python
a_arr = np.array(a, dtype=np.float32)
b_arr = np.array(b, dtype=np.float32)
dot = np.dot(a_arr, b_arr)
norm_a = np.linalg.norm(a_arr)
norm_b = np.linalg.norm(b_arr)
return float(dot / (norm_a * norm_b))
```

### Time & Space Complexity
* **Time Complexity**: $\mathcal{O}(D)$ per pair, where $D$ is embedding dimension (768). For $N$ documents, total embedding matching is $\mathcal{O}(N \cdot D)$.
* **Space Complexity**: $\mathcal{O}(N \cdot D)$ to store document vector arrays in RAM.

---

## 2. Evidence Quality Score (EQS) Weighted Composite Scoring

### Mathematical Formula
$$\text{EQS}(d) = w_1 \cdot S(d) + w_2 \cdot I(d) + w_3 \cdot R(d) + w_4 \cdot C(d) + w_5 \cdot M(d)$$

Where $\sum_{i=1}^5 w_i = 1.0$ (Weights: $w_1=0.35, w_2=0.20, w_3=0.15, w_4=0.15, w_5=0.15$).

#### Sub-equations:
1. **Impact Factor Normalization**: $I(d) = \min\left(\frac{\text{IF}(d)}{\max(\text{MaxIF}, 1)}, 1.0\right)$
2. **Exponential Recency Decay**: $R(d) = \exp\left(-0.1 \times (2025 - Y_{\text{pub}})\right)$
3. **Logarithmic Citation Normalization**: $C(d) = \frac{\ln(1 + \text{Cite}(d))}{\ln(1 + \text{MaxCite})}$
4. **Study Quality Weight**: $M(d) \in [0.15, 1.0]$ based on evidence hierarchy.

### Why Logarithmic Citation & Exponential Recency?
* **Logarithmic Citation**: Citation counts follow a long-tailed power law distribution (a few papers have 10,000 citations, while most have 5). $\ln(1+x)$ compresses extreme outliers, preventing a single highly-cited old paper from dominating the ranking score.
* **Exponential Recency**: Medical knowledge degrades exponentially over time. $\exp(-0.1 \cdot \Delta t)$ penalizes older papers smoothly (1 year old = 0.90, 5 years old = 0.60, 10 years old = 0.36).

---

## 3. Jaccard Topic Overlap Similarity

### Mathematical Definition
Given two sets of entity keywords extracted from claims $c_1$ and $c_2$, $E(c_1)$ and $E(c_2)$:

$$\text{Jaccard}(c_1, c_2) = \frac{|E(c_1) \cap E(c_2)|}{|E(c_1) \cup E(c_2)|}$$

### Numerical Example
* Claim 1 entities: $E(c_1) = \{\text{montelukast}, \text{asthma}, \text{pediatric}\}$
* Claim 2 entities: $E(c_2) = \{\text{montelukast}, \text{asthma}, \text{dosage}\}$
* Intersection: $E(c_1) \cap E(c_2) = \{\text{montelukast}, \text{asthma}\} \rightarrow \text{size } 2$.
* Union: $E(c_1) \cup E(c_2) = \{\text{montelukast}, \text{asthma}, \text{pediatric}, \text{dosage}\} \rightarrow \text{size } 4$.
* $\text{Jaccard}(c_1, c_2) = 2 / 4 = \mathbf{0.50}$.

---

## 4. ContraScore & Thresholding Algorithm

### Mathematical Formulation
$$\text{ContraScore}(c_1, c_2) = P(\text{Contradiction} \mid \text{NLI}(c_1, c_2)) \times \text{Jaccard}(c_1, c_2)$$

### Numerical Example
* NLI Model returns $P(\text{Contradiction}) = 0.90$.
* Topic Overlap $\text{Jaccard} = 0.85$.
* $\text{ContraScore} = 0.90 \times 0.85 = \mathbf{0.765}$.
* Since $0.765 \ge \theta = 0.72$, the claim pair is flagged as a **potential contradiction**.

### Time Complexity Analysis
* Extracting claims per document: $\mathcal{O}(S)$ where $S$ is sentence count.
* Grouping by entity: $\mathcal{O}(K)$ where $K$ is total claims.
* Pairwise NLI comparisons: For $M$ claims sharing an entity, total pairs $\binom{M}{2} = \frac{M(M-1)}{2}$. Limited to top 10 pairs per entity group in code, giving $\mathcal{O}(1)$ bound per group.

---

## 5. Critical Evaluation of Mathematical Design

> [!TIP]
> **Strengths of Current Mathematical Design:**
> * Multi-factorial ranking via EQS is vastly superior to naive vector cosine ranking because it balances scientific authority (Impact Factor + Citations) with fresh recency.
> * Logarithmic scaling prevents high-citation legacy papers from drowning out 2024/2025 clinical trials.
> * Multiplying NLI probability by Jaccard topic overlap prevents false-positive contradiction alerts between claims talking about completely unrelated topics.

> [!CAUTION]
> **Weaknesses & Areas for Improvement:**
> * Entity extraction in Agent 4 currently relies on a simple capital-letter regex heuristic (`_extract_simple_entities`). It should be upgraded to a formal spaCy/SciSpacy biomedical Named Entity Recognition (NER) model.
> * Cosine similarity computation uses CPU NumPy; for scaling to thousands of documents, a vector database like FAISS or Qdrant should be integrated.
