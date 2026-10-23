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

# Known clinical outcome/endpoint patterns
ENDPOINT_PATTERNS = [
    (r"neuropsychiatric|depression|suicid|anxiety|behavioral|mood", "neuropsychiatric adverse events / behavioral symptoms"),
    (r"fev1|pulmonary function|asthma exacerbation|bronchospasm|peak flow", "FEV1 / pulmonary function & asthma exacerbations"),
    (r"hba1c|glycemic control|blood glucose|insulin sensitivity", "glycemic control / HbA1c levels"),
    (r"adas-cog|cognitive function|memory loss|dementia progression|amyloid", "cognitive function / neurodegeneration"),
    (r"mortality|overall survival|death rate|survival rate", "patient mortality / overall survival"),
    (r"cardiovascular event|myocardial infarction|stroke|mace", "major adverse cardiovascular events (MACE)"),
    (r"adverse event|tolerability|safety profile|toxicity|side effect", "general safety & adverse event incidence"),
    (r"pain score|analgesi|inflammation|crp level", "pain reduction & inflammatory markers"),
]

CDA_EXPLANATION_PROMPT = """You are a pharmaceutical research analyst specialising in
identifying and explaining contradictory evidence between scientific
studies for Pharmalyx, an evidence intelligence platform.

Two research claims have been flagged as contradictory by biomedical analysis
(ContraScore: {contra_score}, NLI confidence: {nli_confidence}).

CLAIM FROM STUDY 1: "{claim_1}"
SOURCE 1: {source_1}

CLAIM FROM STUDY 2: "{claim_2}"
SOURCE 2: {source_2}

SHARED PHARMACEUTICAL ENTITY: {entity}
COMPARED ENDPOINT / OUTCOME: {endpoint}
CONTEXTUAL DIFFERENCES: {difference_summary}
CONFLICT ASSESSMENT: {conflict_nature}

Write a precise 2-3 sentence explanation for a PhD-level pharmaceutical researcher:
1. Sentence 1: State the specific endpoint compared and how Study 1 ({source_1}) disagrees with Study 2 ({source_2}).
2. Sentence 2: Mention relevant differences in population, study design, or dosage, or note if cohorts are comparable.
3. Sentence 3: Assess whether this is a genuine empirical contradiction or divergence due to differing study contexts.

RULES:
- Ground every statement strictly in the provided claims and sources.
- NEVER invent opposing findings, study characteristics, or citations.
- Return ONLY the explanation text."""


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
            return ContradictionReport(
                contradiction_pairs=[],
                contradiction_alert=False,
                contradiction_count=0,
                high_confidence_count=0,
                analysis_performed=False,
                insufficient_evidence=True,
                status_message="Available evidence is insufficient to establish a contradiction: fewer than two evidence records were retrieved for comparative analysis.",
            )

        logger.info("CDA processing %d documents", len(docs))

        # Step 1: Extract claim sentences from each document
        all_claims: list[dict] = []
        for doc in docs:
            claims = self._extract_claims(doc)
            all_claims.extend(claims)

        logger.info("CDA extracted %d total claims", len(all_claims))

        if len(all_claims) < 2:
            return ContradictionReport(
                contradiction_pairs=[],
                contradiction_alert=False,
                contradiction_count=0,
                high_confidence_count=0,
                analysis_performed=False,
                insufficient_evidence=True,
                status_message="Available evidence is insufficient to establish a contradiction: fewer than two outcome claims were extracted from retrieved abstracts.",
            )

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
        has_alerts = len(contradiction_pairs) > 0
        if has_alerts:
            status_msg = f"Contradiction analysis identified {len(contradiction_pairs)} conflicting evidence pair(s) across {len(docs)} retrieved records."
        else:
            status_msg = f"Contradiction analysis completed across {len(docs)} retrieved evidence records ({len(all_claims)} extracted claims): no conflicting findings detected; evidence demonstrates directional consistency across evaluated endpoints."

        logger.info(
            "CDA complete: %d contradictions found (%d high-confidence) in %dms",
            len(contradiction_pairs),
            sum(1 for p in contradiction_pairs if p.contra_score >= 0.85),
            elapsed,
        )

        return ContradictionReport(
            contradiction_pairs=contradiction_pairs,
            contradiction_alert=has_alerts,
            contradiction_count=len(contradiction_pairs),
            high_confidence_count=sum(
                1 for p in contradiction_pairs if p.contra_score >= 0.85
            ),
            analysis_performed=True,
            insufficient_evidence=False,
            status_message=status_msg,
        )

    def _extract_claims(self, doc: RankedDocument) -> list[dict]:
        """Extract sentences likely to be key claims with study context."""
        text = doc.abstract or doc.full_text or ""
        if not text:
            return []

        sentences = self._sentence_split(text)
        claims: list[dict] = []

        doc_pop = self._extract_population(text)
        doc_dose = self._extract_dosage(text)
        doc_dur = self._extract_duration(text)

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

            sent_pop = self._extract_population(sent) or doc_pop
            sent_dose = self._extract_dosage(sent) or doc_dose
            sent_dur = self._extract_duration(sent) or doc_dur
            endpoint = self._extract_endpoint(sent, text)

            claims.append({
                "text": sent.strip(),
                "source_id": doc.doc_id,
                "source_pmid": doc.pmid,
                "source_title": doc.title,
                "source_citation": citation,
                "entities": pharma_entities,
                "eqs_score": doc.eqs_score,
                "study_type": doc.study_type or "clinical study",
                "population": sent_pop,
                "dosage": sent_dose,
                "duration": sent_dur,
                "endpoint": endpoint,
            })

        return claims[: self.MAX_CLAIMS_PER_DOC]

    @staticmethod
    def _extract_population(text: str) -> str | None:
        """Extract study cohort/population clues from text without inventing data."""
        if not text:
            return None
        t_low = text.lower()
        if any(w in t_low for w in ["pediatric", "children", "childhood", "adolescent", "infant"]):
            return "pediatric cohort (children/adolescents)"
        if any(w in t_low for w in ["elderly", "geriatric", "older adult"]):
            return "elderly / geriatric population"
        if any(w in t_low for w in ["healthy volunteer", "healthy subject"]):
            return "healthy adult volunteers"
        if any(w in t_low for w in ["in vitro", "murine", "mouse model", "rat model", "cell culture"]):
            return "preclinical model (in vitro / animal)"
        if "adult" in t_low:
            return "adult patient cohort"
        return None

    @staticmethod
    def _extract_dosage(text: str) -> str | None:
        """Extract reported dosage from text without inventing data."""
        if not text:
            return None
        m = re.search(r'\b(\d+(?:\.\d+)?\s*(?:mg(?:\/day|\/kg)?|mcg|µg|g(?:\/day)?|IU))\b', text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        if "low-dose" in text.lower() or "low dose" in text.lower():
            return "low-dose regimen"
        if "high-dose" in text.lower() or "high dose" in text.lower():
            return "high-dose regimen"
        return None

    @staticmethod
    def _extract_duration(text: str) -> str | None:
        """Extract study follow-up duration from text without inventing data."""
        if not text:
            return None
        m = re.search(r'\b(\d+\s*(?:weeks?|months?|years?|days?))\b', text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return None

    @staticmethod
    def _extract_endpoint(sentence: str, full_text: str = "") -> str:
        """Identify specific clinical outcome or endpoint without hallucinating."""
        combined = (sentence + " " + full_text).lower()
        for pattern, label in ENDPOINT_PATTERNS:
            if re.search(pattern, combined):
                return label
        # Generic heuristic: search for words following outcome verbs
        m = re.search(r'(?:reduced|increased|improved|inhibited|prevented|exacerbated)\s+([a-zA-Z0-9\s\-]{3,30}?)(?:\s+(?:in|by|with|among|\.|,|$))', sentence.lower())
        if m:
            return m.group(1).strip()
        return "clinical efficacy and outcome measures"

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

        # Determine shared or specific endpoint
        ep1 = c1.get("endpoint") or "clinical outcomes"
        ep2 = c2.get("endpoint") or "clinical outcomes"
        if ep1 == ep2:
            endpoint = ep1
        else:
            endpoint = f"{ep1} vs {ep2}"

        # Analyze contextual differences truthfully from extracted metadata
        diff_items = []
        p1, p2 = c1.get("population"), c2.get("population")
        st1, st2 = c1.get("study_type"), c2.get("study_type")
        d1, d2 = c1.get("dosage"), c2.get("dosage")
        dur1, dur2 = c1.get("duration"), c2.get("duration")

        if p1 and p2 and p1 != p2:
            diff_items.append(f"population (Study 1: {p1} vs Study 2: {p2})")
        elif p1 and not p2:
            diff_items.append(f"population (Study 1 evaluated {p1}; Study 2 cohort unspecified in abstract)")
        elif p2 and not p1:
            diff_items.append(f"population (Study 1 cohort unspecified; Study 2 evaluated {p2})")

        if st1 and st2 and st1 != st2:
            diff_items.append(f"study design (Study 1: {st1} vs Study 2: {st2})")

        if d1 and d2 and d1 != d2:
            diff_items.append(f"dosage (Study 1: {d1} vs Study 2: {d2})")

        if dur1 and dur2 and dur1 != dur2:
            diff_items.append(f"duration (Study 1: {dur1} vs Study 2: {dur2})")

        if diff_items:
            difference_summary = f"Identified differences: {'; '.join(diff_items)}."
        else:
            difference_summary = "Both studies evaluated comparable cohorts; no differing population, dosage, or study design parameters were documented in retrieved abstracts."

        # Assess conflict nature: genuine empirical conflict vs differing cohorts / questions
        has_major_context_divergence = bool(
            (p1 and p2 and p1 != p2) or
            ("preclinical" in (p1 or "") or "preclinical" in (p2 or "")) or
            (st1 and st2 and ("in_vitro" in f"{st1}_{st2}" or "animal" in f"{st1}_{st2}"))
        )

        if has_major_context_divergence:
            conflict_nature = (
                f"Apparent divergence likely attributable to differing study populations or designs "
                f"({'; '.join(diff_items) if diff_items else 'different cohorts'}) rather than a direct empirical conflict on the identical patient population."
            )
        else:
            conflict_nature = (
                f"Genuine empirical conflict: Opposing clinical findings reported on comparable evaluation criteria for {shared_entity}."
            )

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
            endpoint=endpoint,
            difference_summary=difference_summary,
            conflict_nature=conflict_nature,
        )
        return contra_score, pair

    def _build_deterministic_explanation(self, pair: ContradictionPair) -> str:
        """Construct a PhD-level truthful explanation from retrieved evidence without hallucination."""
        ep = pair.endpoint or f"therapeutic outcomes for {pair.shared_entity}"
        finding1 = pair.claim_1_text.strip()
        finding2 = pair.claim_2_text.strip()
        src1 = pair.claim_1_source
        src2 = pair.claim_2_source

        s1 = f"Regarding {ep}: {src1} reported: \"{finding1}\", whereas {src2} reported: \"{finding2}\"."
        s2 = f"Study contextual factors: {pair.difference_summary}" if pair.difference_summary else "Contextual parameters: Both studies evaluated the shared entity without reported dosage or cohort discrepancies."
        s3 = f"Conflict assessment: {pair.conflict_nature}" if pair.conflict_nature else "Conflict assessment: Further prospective validation is required to resolve this divergence."
        return f"{s1} {s2} {s3}"

    async def _generate_explanation(self, pair: ContradictionPair) -> str:
        """Generate a human-readable explanation for a contradiction."""
        try:
            prompt = CDA_EXPLANATION_PROMPT.format(
                claim_1=pair.claim_1_text[:300],
                source_1=pair.claim_1_source,
                claim_2=pair.claim_2_text[:300],
                source_2=pair.claim_2_source,
                entity=pair.shared_entity,
                endpoint=pair.endpoint or f"outcomes for {pair.shared_entity}",
                difference_summary=pair.difference_summary or "None documented",
                conflict_nature=pair.conflict_nature or "Empirical evaluation",
                nli_confidence=pair.nli_confidence,
                contra_score=pair.contra_score,
            )
            text = await self.gemini.generate_text(
                system_prompt=prompt,
                user_prompt="Generate the precise contradiction explanation.",
                temperature=0.3,
            )
            if text and len(text.strip()) > 30:
                return text.strip()
            return self._build_deterministic_explanation(pair)
        except Exception as e:
            logger.warning("Failed to generate contradiction explanation via Gemini: %s", e)
            return self._build_deterministic_explanation(pair)

    @staticmethod
    def _sentence_split(text: str) -> list[str]:
        """Split text into sentences."""
        # Simple regex-based sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        return [s.strip() for s in sentences if len(s.strip()) > 20]
