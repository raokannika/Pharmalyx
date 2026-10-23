"""
Agent 3: Evidence Ranking Agent (ERA).

Re-ranks candidate documents using the composite Evidence Quality Score (EQS).
Incorporates semantic relevance, journal authority, publication recency,
citation impact, and study methodology type.

EQS(d) = α·Sim(q,d) + β·IF(d) + γ·Rec(d) + δ·Cite(d) + ε·StudyType(d)
Default weights: α=0.35, β=0.20, γ=0.15, δ=0.15, ε=0.15
"""

from __future__ import annotations

import math
import time
import logging
import asyncio
from typing import Any

import numpy as np

from models.schemas import (
    StructuredQuery, UnifiedDocument, RankedDocument, EQSComponents,
)
from services.gemini_service import GeminiService

logger = logging.getLogger("pharmalyx.agent.ranking")

# Study type quality weights (evidence hierarchy)
STUDY_TYPE_WEIGHTS = {
    "meta_analysis": 1.0,
    "systematic_review": 0.9,
    "rct": 0.8,
    "cohort": 0.6,
    "case_control": 0.5,
    "cross_sectional": 0.4,
    "trial_registration": 0.35,
    "review_narrative": 0.35,
    "in_vivo": 0.32,
    "in_vitro": 0.3,
    "computational": 0.25,
    "case_report": 0.2,
    "unknown": 0.15,
}

# EQS component weights
DEFAULT_WEIGHTS = {
    "sim": 0.35,
    "if": 0.20,
    "rec": 0.15,
    "cite": 0.15,
    "stype": 0.15,
}

CURRENT_YEAR = 2025


class EvidenceRankingAgent:
    """Agent 3: Ranks documents by Evidence Quality Score."""

    def __init__(self, gemini: GeminiService):
        self.gemini = gemini

    async def process(
        self,
        documents: list[UnifiedDocument],
        structured_query: StructuredQuery,
        weights: dict[str, float] | None = None,
    ) -> list[RankedDocument]:
        start = time.time()
        w = weights or DEFAULT_WEIGHTS

        if not documents:
            return []

        logger.info("ERA ranking %d documents", len(documents))

        # Step 1: Get query embedding for semantic similarity
        query_text = structured_query.pubmed_query_string or " ".join(
            e.canonical_name or e.entity_text for e in structured_query.entities
        )
        query_embedding = await self.gemini.get_query_embedding(query_text)

        # Step 2: Get document embeddings and compute similarity
        doc_embeddings = await self._batch_embed_documents(documents)

        # Step 3: Classify study types (batch via Gemini)
        study_types = await self._batch_classify_study_types(documents)

        # Step 4: Determine availability of bibliometric components
        has_any_if = any(getattr(d, "impact_factor", 0.0) > 0 for d in documents)
        has_any_cite = any(getattr(d, "citation_count", 0) > 0 for d in documents)

        # Build active weights and re-normalize if metrics are missing
        active_weights: dict[str, float] = {
            "sim": w.get("sim", 0.35),
            "rec": w.get("rec", 0.15),
            "stype": w.get("stype", 0.15),
        }
        if has_any_if:
            active_weights["if"] = w.get("if", 0.20)
        if has_any_cite:
            active_weights["cite"] = w.get("cite", 0.15)

        total_weight = sum(active_weights.values()) or 1.0
        norm_w = {k: v / total_weight for k, v in active_weights.items()}
        renormalized = not (has_any_if and has_any_cite)
        calc_basis = (
            f"Renormalized over {len(active_weights)} available components (weights: {', '.join(f'{k}={v:.2f}' for k, v in norm_w.items())})"
            if renormalized
            else "Standard 5-component EQS"
        )

        max_cite = max((d.citation_count for d in documents if d.citation_count > 0), default=1) or 1
        max_if = max((d.impact_factor for d in documents if d.impact_factor > 0), default=1) or 1

        ranked: list[RankedDocument] = []
        for i, doc in enumerate(documents):
            # Semantic similarity
            sim = 0.0
            if query_embedding and i < len(doc_embeddings) and doc_embeddings[i]:
                sim = self._cosine_similarity(query_embedding, doc_embeddings[i])

            # Impact factor (normalised, only when metrics exist in dataset)
            if_norm = min(doc.impact_factor / max(max_if, 1), 1.0) if has_any_if else 0.0

            # Recency
            year = doc.publication_year or CURRENT_YEAR
            rec = math.exp(-0.1 * (CURRENT_YEAR - year))

            # Citation impact (log-normalised, only when metrics exist in dataset)
            cite = (math.log1p(doc.citation_count) / math.log1p(max_cite)) if (has_any_cite and max_cite > 0) else 0.0

            # Study type quality
            stype_label = study_types.get(i, "unknown")
            stype = STUDY_TYPE_WEIGHTS.get(stype_label, 0.15)

            # Composite EQS (Evidence Quality Score) computed with renormalized weights
            eqs = (
                norm_w["sim"] * sim
                + norm_w["rec"] * rec
                + norm_w["stype"] * stype
                + (norm_w.get("if", 0.0) * if_norm if has_any_if else 0.0)
                + (norm_w.get("cite", 0.0) * cite if has_any_cite else 0.0)
            )

            # Query-specific Final Rank Score: combines objective EQS with Molecule/Indication directness
            q_rel = getattr(doc, "query_relevance_score", 1.0)
            if structured_query.grounding.molecule_identified:
                final_rank = eqs * (0.35 + 0.65 * q_rel)
            else:
                final_rank = eqs

            tier = getattr(doc, "relevance_tier", 1)
            label = getattr(doc, "relevance_label", "Direct Primary Evidence")
            explanation = f"Tier {tier}: {label} (Query Relevance={q_rel:.2f}, EQS={eqs:.3f}; {calc_basis})"

            ranked.append(RankedDocument(
                **doc.model_dump(),
                eqs_score=round(eqs, 4),
                final_rank_score=round(final_rank, 4),
                eqs_components=EQSComponents(
                    semantic_similarity=round(sim, 4),
                    journal_impact=round(if_norm, 4),
                    recency=round(float(rec), 4),
                    citation_impact=round(float(cite), 4),
                    study_quality=round(stype, 4),
                    journal_impact_available=has_any_if,
                    citation_impact_available=has_any_cite,
                    renormalized=renormalized,
                    calculation_basis=calc_basis,
                ),
                study_type=stype_label,
                relevance_explanation=explanation,
            ))

        # Sort by Final Rank Score descending (with EQS as secondary tiebreaker)
        ranked.sort(key=lambda d: (d.final_rank_score, d.eqs_score), reverse=True)

        elapsed = int((time.time() - start) * 1000)
        logger.info(
            "ERA complete: ranked %d docs in %dms, top FinalRank=%.4f (top EQS=%.4f)",
            len(ranked), elapsed, ranked[0].final_rank_score if ranked else 0,
            ranked[0].eqs_score if ranked else 0,
        )
        return ranked

    async def _batch_embed_documents(
        self, documents: list[UnifiedDocument]
    ) -> list[list[float]]:
        """Get embeddings for all documents (batched)."""
        embeddings: list[list[float]] = []
        # Process in batches to avoid rate limits
        batch_size = 5
        for i in range(0, len(documents), batch_size):
            batch = documents[i : i + batch_size]
            tasks = [
                self.gemini.get_embedding(
                    f"{d.title} {d.abstract[:500]}" if d.abstract else d.title
                )
                for d in batch
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for r in results:
                if isinstance(r, Exception):
                    embeddings.append([])
                else:
                    embeddings.append(r)
        return embeddings

    @staticmethod
    def _heuristic_classify_study_type(doc: UnifiedDocument) -> str:
        """Deterministically classify study type from metadata, title, and abstract."""
        raw = (doc.study_type_raw or "").lower()
        title = (doc.title or "").lower()
        abstract = (doc.abstract or "").lower()
        full_text = f"{title} {abstract}"

        # ClinicalTrials.gov registrations: protocol entries without published results must NOT be labeled RCTs
        is_ct_gov = bool(doc.nct_id or "clinicaltrial" in (doc.source.value if hasattr(doc.source, "value") else str(doc.source)))
        if is_ct_gov:
            # Check if this registry entry has explicitly indexed results
            has_results_flag = getattr(doc, "has_results", False) or "has_results=true" in raw
            has_explicit_results = has_results_flag or ("results:" in abstract and any(kw in abstract for kw in ["hazard ratio", "median progression-free", "overall response rate"]))
            if not has_explicit_results:
                return "trial_registration"
            # If results are explicitly present in registry:
            if "randomized" in full_text or "rct" in full_text:
                return "rct"
            return "trial_registration"

        # Explicit Reviews (Meta-analysis prioritized over Systematic Review)
        if "meta-analysis" in raw or "meta-analysis" in title or "meta analysis" in title or "meta-analysis" in abstract:
            return "meta_analysis"
        if "systematic review" in raw or "systematic review" in title or "systematic review" in abstract:
            return "systematic_review"
        if "review" in raw or "review" in title or "review in" in title or "therapeutic landscape" in title:
            return "review_narrative"

        # Peer-reviewed journal publications: verify genuine RCT criteria
        mesh_terms = [m.lower() for m in doc.mesh_terms] if doc.mesh_terms else []
        is_rct_mesh = any("randomized controlled trial" in m for m in mesh_terms)
        is_rct_title = any(p in title for p in [
            "randomized controlled trial", "randomised controlled trial",
            "randomized, double-blind", "randomised, double-blind",
            "double-blind, placebo-controlled", "placebo-controlled",
            "randomized, open-label, phase 3", "randomised, open-label, phase 3",
            "randomised phase 3", "randomized phase 3",
            "randomised, open-label, phase 2", "randomized, open-label, phase 2",
            "randomised clinical trial", "randomized clinical trial",
            "randomised trial", "randomized trial",
        ])
        is_single_arm = "single-arm" in title or "single arm" in title or "single-arm" in abstract
        
        # Abstract outcomes or explicit random assignment
        has_random_assignment = any(p in abstract for p in [
            "randomly assigned", "randomly allocated", "randomized to receive", "randomised to receive",
            "double-blind, randomized", "randomised, open-label", "randomized controlled trial", "randomised controlled trial"
        ])
        has_empirical_outcomes = any(p in abstract for p in [
            "hazard ratio", "p <", "p=", "p < 0", "median progression-free", "overall survival", "response rate", "confidence interval", "safety profile"
        ])

        if (is_rct_mesh or is_rct_title or has_random_assignment) and not is_single_arm:
            return "rct"

        # Cohort / Single-arm trials / Observational
        if is_single_arm or "cohort" in raw or "cohort study" in title or "prospective cohort" in full_text or "phase 2 trial" in title or "phase 1/2" in title:
            return "cohort"
        if "case-control" in raw or "case-control" in title:
            return "case_control"
        if "cross-sectional" in raw or "cross-sectional" in title:
            return "cross_sectional"
        if "case report" in raw or "case report" in title or "case series" in title:
            return "case_report"

        # Laboratory / Preclinical
        if "in vitro" in title or "in vitro" in abstract or "cell culture" in abstract:
            return "in_vitro"
        if "in vivo" in title or "mice" in title or "murine" in title or "rat " in title or "rats" in title or "animal model" in abstract:
            return "in_vivo"
        if "docking" in title or "molecular dynamics" in title or "in silico" in title or "computational" in title:
            return "computational"

        # Check in abstract for systematic review or meta-analysis
        if "systematic review" in abstract:
            return "systematic_review"
        if "meta-analysis" in abstract:
            return "meta_analysis"

        # Mark uncertain classifications as unknown rather than inventing certainty
        return "unknown"

    async def _batch_classify_study_types(
        self, documents: list[UnifiedDocument]
    ) -> dict[int, str]:
        """Classify study types for all documents combining heuristics and Gemini."""
        study_types: dict[int, str] = {}

        # First evaluate deterministic rule-based classifications
        for i, doc in enumerate(documents):
            h_type = self._heuristic_classify_study_type(doc)
            if h_type != "unknown":
                study_types[i] = h_type

        # Use Gemini for remaining ambiguous records
        unclassified = [i for i in range(len(documents)) if i not in study_types]
        if unclassified:
            batch_size = 5
            for batch_start in range(0, len(unclassified), batch_size):
                batch_indices = unclassified[batch_start : batch_start + batch_size]
                tasks = [
                    self.gemini.classify_study_type(
                        documents[i].title,
                        documents[i].abstract[:500],
                    )
                    for i in batch_indices
                ]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for idx, result in zip(batch_indices, results):
                    if isinstance(result, Exception) or not result or result == "unknown":
                        study_types[idx] = self._heuristic_classify_study_type(documents[idx])
                    else:
                        study_types[idx] = result

        return study_types

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if not a or not b or len(a) != len(b):
            return 0.0
        a_arr = np.array(a, dtype=np.float32)
        b_arr = np.array(b, dtype=np.float32)
        dot = np.dot(a_arr, b_arr)
        norm_a = np.linalg.norm(a_arr)
        norm_b = np.linalg.norm(b_arr)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(dot / (norm_a * norm_b))
