"""
Utility functions for Contradiction Detection Agent (CDA).
Provides deterministic topic overlap calculation and NLI relationship classification.
"""

import logging
import re
from typing import Set, Tuple

from app.models.common import NLIRelationship

logger = logging.getLogger(__name__)

# Polarity term sets for heuristic scientific claim alignment
POSITIVE_TERMS: Set[str] = {
    "efficacy", "effective", "improves", "reduces", "reduction", "benefit",
    "neuroprotective", "positive", "success", "promising", "treatment", "therapeutic"
}

NEGATIVE_TERMS: Set[str] = {
    "ineffective", "fails", "failed", "no effect", "no significant", "adverse", "risk",
    "toxic", "toxicity", "contraindicated", "negative", "lack", "impairment", "not", "did", "no"
}


def clean_text_words(text: str) -> Set[str]:
    """Extract lowercase words of length >= 3 from text string."""
    if not text:
        return set()
    cleaned = re.sub(r"[^\w\s]", "", text.lower())
    return set(re.findall(r"\b\w{3,}\b", cleaned))


def calculate_topic_overlap(text1: str, text2: str) -> float:
    """Calculate Jaccard term overlap between two text passages (0.0 - 1.0)."""
    words1 = clean_text_words(text1)
    words2 = clean_text_words(text2)

    if not words1 or not words2:
        return 0.0

    intersection = words1.intersection(words2)
    union = words1.union(words2)

    return float(len(intersection) / len(union)) if union else 0.0


def classify_nli_relationship(
    text1: str, text2: str, topic_overlap: float
) -> Tuple[NLIRelationship, float, float, bool]:
    """Classify relationship between two claims deterministically.

    Args:
        text1: First claim / abstract text.
        text2: Second claim / abstract text.
        topic_overlap: Pre-calculated Jaccard topic overlap score.

    Returns:
        Tuple containing (nli_relationship, contradiction_probability, contra_score, alert_status).
    """
    # If topic overlap is minimal (< 0.08), claims are about different topics
    if topic_overlap < 0.08:
        return NLIRelationship.NEUTRAL, 0.0, 0.0, False

    words1 = clean_text_words(text1)
    words2 = clean_text_words(text2)

    has_pos1 = bool(words1.intersection(POSITIVE_TERMS))
    has_neg1 = bool(words1.intersection(NEGATIVE_TERMS))
    has_pos2 = bool(words2.intersection(POSITIVE_TERMS))
    has_neg2 = bool(words2.intersection(NEGATIVE_TERMS))

    # Check for direct opposing polarity on the same topic
    is_opposing = (has_pos1 and has_neg2) or (has_neg1 and has_pos2)
    is_supporting = (has_pos1 and has_pos2 and not has_neg1 and not has_neg2) or (has_neg1 and has_neg2 and not has_pos1 and not has_pos2)

    if is_opposing:
        nli_rel = NLIRelationship.CONTRADICTION
        prob = float(min(1.0, max(0.5, 0.5 + (0.5 * topic_overlap))))
        score = float(min(1.0, max(0.0, prob * (0.6 + (0.4 * topic_overlap)))))
        alert = bool(score >= 0.35 or prob >= 0.70)
        return nli_rel, prob, score, alert

    if is_supporting:
        nli_rel = NLIRelationship.ENTAILMENT
        prob = 0.05
        score = 0.0
        alert = False
        return nli_rel, prob, score, alert

    # Default fallback when overlap exists but polarities are neutral/undetermined
    return NLIRelationship.NEUTRAL, 0.1, 0.05, False
