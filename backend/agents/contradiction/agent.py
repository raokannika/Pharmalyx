"""
Agent 4: Contradiction Detection Agent (CDA).

The most novel agent in Pharmalyx. Identifies pairs of research claims
from different studies that make conflicting assertions about the same
pharmaceutical entity and outcome, using Gemini-based NLI + entity overlap.

ContraScore(c_i, c_j) = P(Contradiction | NLI(c_i, c_j)) × TopicOverlap(c_i, c_j)
Threshold: θ = 0.72
"""

from __future__ import annotations

import itertools
import time
import logging
import re
from typing import Any

from models.schemas import (
    RankedDocument, ContradictionPair, ContradictionReport, Severity,
)
from services.gemini_service import GeminiService
from config import settings

logger = logging.getLogger("pharmalyx.agent.contradiction")

# Outcome keywords that indicate a claim sentence
OUTCOME_KEYWORDS = {
    "significantly", "reduced", "increased", "improved", "no effect",
    "effective", "ineffective", "associated", "correlated", "prevented",
    "caused", "inhibited", "enhanced", "p<", "p =", "p=", "or =", "rr ",
    "hr ", "confidence interval", "statistically", "attenuated",
    "diminished", "potentiated", "exacerbated", "no significant",
    "non-significant", "superior", "inferior", "non-inferior",
}

CDA_EXPLANATION_PROMPT = """You are a pharmaceutical research analyst specialising in
identifying and explaining contradictory evidence between scientific
studies for Pharmalyx, an evidence intelligence platform.

Two research claims have been flagged as contradictory by a biomedical
NLI model (ContraScore: {contra_score}, NLI confidence: {nli_confidence}).

CLAIM FROM STUDY 1: "{claim_1}"
SOURCE 1: {source_1}

CLAIM FROM STUDY 2: "{claim_2}"
SOURCE 2: {source_2}

SHARED PHARMACEUTICAL ENTITY: {entity}

Write a precise 2-3 sentence explanation for a PhD-level pharmaceutical
researcher:
1. Sentence 1: State exactly what Study 1 claims vs Study 2 claims about {entity}.
2. Sentence 2: Note contextual differences that may explain the conflict.
3. Sentence 3: Advise on how to interpret this conflict given the relative
   evidence quality of the two studies.

RULES:
- Be specific and factual. No hedging language like "it appears".
- Do not make clinical recommendations.
- Do not speculate beyond what is in the claims.
- Write at PhD researcher level.
- Maximum 80 words total.
- Return ONLY the explanation text. No preamble."""


class ContradictionDetectionAgent:
    """Agent 4: Detects contradictions between research claims."""

    MAX_CLAIMS_PER_DOC = 5
    MIN_TOPIC_OVERLAP = 0.20

    def __init__(self, gemini: GeminiService):
        self.gemini = gemini
        self.threshold = settings.CONTRADICTION_THRESHOLD

    async def process(
        self,
        ranked_documents: list[RankedDocument],
        top_n: int = 20,
    ) -> ContradictionReport:
        start = time.time()
        docs = ranked_documents[:top_n]

        if len(docs) < 2:
            return ContradictionReport()

        logger.info("CDA processing %d documents", len(docs))

        # Step 1: Extract claim sentences from each document
        all_claims: list[dict] = []
        for doc in docs:
            claims = self._extract_claims(doc)
            all_claims.extend(claims)

        logger.info("CDA extracted %d total claims", len(all_claims))

        if len(all_claims) < 2:
            return ContradictionReport()

        # Step 2: Group claims by shared pharmaceutical entities
        entity_groups = self._group_by_entity(all_claims)
        logger.info("CDA found %d entity groups with cross-doc claims", len(entity_groups))

        # Step 3: Run NLI on cross-document pairs within entity groups
        contradiction_pairs: list[ContradictionPair] = []

        for entity, claims in entity_groups.items():
            # Get cross-document pairs
            cross_doc_pairs = [
                (c1, c2)
                for c1, c2 in itertools.combinations(claims, 2)
                if c1["source_id"] != c2["source_id"]
            ]

            # Limit pairs to avoid API overload
            for c1, c2 in cross_doc_pairs[:10]:
                score, pair = await self._compare_claims(c1, c2, entity)
                if score >= self.threshold:
                    contradiction_pairs.append(pair)

        # Step 4: Sort by ContraScore descending
        contradiction_pairs.sort(key=lambda p: p.contra_score, reverse=True)

        # Step 5: Generate explanations for top pairs
        for pair in contradiction_pairs[:5]:
            pair.explanation = await self._generate_explanation(pair)

        elapsed = int((time.time() - start) * 1000)
        logger.info(
            "CDA complete: %d contradictions found (%d high-confidence) in %dms",
            len(contradiction_pairs),
            sum(1 for p in contradiction_pairs if p.contra_score >= 0.85),
            elapsed,
        )

        return ContradictionReport(
            contradiction_pairs=contradiction_pairs,
            contradiction_alert=len(contradiction_pairs) > 0,
            contradiction_count=len(contradiction_pairs),
            high_confidence_count=sum(
                1 for p in contradiction_pairs if p.contra_score >= 0.85
            ),
        )

    def _extract_claims(self, doc: RankedDocument) -> list[dict]:
        """Extract sentences likely to be key claims."""
        text = doc.abstract or doc.full_text or ""
        if not text:
            return []

        sentences = self._sentence_split(text)
        claims: list[dict] = []

        for sent in sentences:
            sent_lower = sent.lower()

            # Check for outcome keywords
            has_outcome = any(kw in sent_lower for kw in OUTCOME_KEYWORDS)
            if not has_outcome:
                continue

            # Check minimum length
            word_count = len(sent.split())
            if word_count < 8 or word_count > 80:
                continue

            # Extract entity-like terms (simple heuristic for speed)
            pharma_entities = self._extract_simple_entities(sent)
            if not pharma_entities:
                continue

            # Build citation
            first_author = doc.authors[0].split()[0] if doc.authors else "Unknown"
            year = doc.publication_year or "N/A"
            citation = f"{first_author} et al. ({year})"
            if doc.pmid:
                citation += f" PMID:{doc.pmid}"

            claims.append({
                "text": sent.strip(),
                "source_id": doc.doc_id,
                "source_pmid": doc.pmid,
                "source_title": doc.title,
                "source_citation": citation,
                "entities": pharma_entities,
                "eqs_score": doc.eqs_score,
            })

        return claims[: self.MAX_CLAIMS_PER_DOC]

    def _extract_simple_entities(self, text: str) -> set[str]:
        """Quick entity extraction using patterns (no ML, for speed)."""
        entities: set[str] = set()
        # Look for capitalised multi-word terms (likely drug/disease names)
        words = text.split()
        i = 0
        while i < len(words):
            word = words[i]
            # Skip common words
            if word[0].isupper() and len(word) > 2 and word.lower() not in {
                "the", "this", "these", "those", "however", "moreover",
                "furthermore", "results", "study", "studies", "patients",
                "treatment", "group", "figure", "table", "conclusion",
            }:
                entities.add(word.lower().rstrip(".,;:"))
            i += 1
        return entities

    def _group_by_entity(self, claims: list[dict]) -> dict[str, list]:
        """Group claims by shared pharmaceutical entity."""
        groups: dict[str, list] = {}
        for claim in claims:
            for entity in claim["entities"]:
                if entity not in groups:
                    groups[entity] = []
                groups[entity].append(claim)

        # Only keep groups with ≥2 claims from different documents
        return {
            e: c
            for e, c in groups.items()
            if len(set(cl["source_id"] for cl in c)) >= 2
        }

    async def _compare_claims(
        self, c1: dict, c2: dict, shared_entity: str
    ) -> tuple[float, ContradictionPair]:
        """Compare two claims using NLI and topic overlap."""
        # Topic overlap (Jaccard on entity sets)
        e1, e2 = c1["entities"], c2["entities"]
        union = e1 | e2
        intersection = e1 & e2
        topic_overlap = len(intersection) / len(union) if union else 0

        if topic_overlap < self.MIN_TOPIC_OVERLAP:
            return 0.0, ContradictionPair()

        # NLI inference via Gemini
        nli_result = await self.gemini.nli_inference(c1["text"], c2["text"])
        contra_prob = nli_result.get("contradiction", 0.0)

        # ContraScore
        contra_score = contra_prob * topic_overlap

        pair = ContradictionPair(
            claim_1_text=c1["text"],
            claim_1_source=c1["source_citation"],
            claim_1_pmid=c1.get("source_pmid"),
            claim_2_text=c2["text"],
            claim_2_source=c2["source_citation"],
            claim_2_pmid=c2.get("source_pmid"),
            shared_entity=shared_entity,
            contra_score=round(contra_score, 4),
            nli_label="contradiction" if contra_prob > 0.5 else "neutral",
            nli_confidence=round(contra_prob, 4),
            topic_overlap=round(topic_overlap, 4),
        )
        return contra_score, pair

    async def _generate_explanation(self, pair: ContradictionPair) -> str:
        """Generate a human-readable explanation for a contradiction."""
        try:
            prompt = CDA_EXPLANATION_PROMPT.format(
                claim_1=pair.claim_1_text[:300],
                source_1=pair.claim_1_source,
                claim_2=pair.claim_2_text[:300],
                source_2=pair.claim_2_source,
                entity=pair.shared_entity,
                nli_confidence=pair.nli_confidence,
                contra_score=pair.contra_score,
            )
            return await self.gemini.generate_text(
                system_prompt=prompt,
                user_prompt="Generate the explanation.",
                temperature=0.3,
            )
        except Exception as e:
            logger.warning("Failed to generate contradiction explanation: %s", e)
            return "Contradiction detected between the two studies regarding the shared entity."

    @staticmethod
    def _sentence_split(text: str) -> list[str]:
        """Split text into sentences."""
        # Simple regex-based sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        return [s.strip() for s in sentences if len(s.strip()) > 20]
