"""
Utility functions for Evidence Ranking Agent (ERA).
Provides deterministic, explainable scoring and metadata evaluation algorithms.
"""

import logging
import re
from typing import List, Optional

from app.models.common import SourceType
from app.models.evidence import EvidenceRecord

logger = logging.getLogger(__name__)

# Evidence hierarchy weights for study types (medical evidence pyramid)
STUDY_TYPE_WEIGHTS = {
    "systematic review": 1.0,
    "meta-analysis": 1.0,
    "phase 3 clinical trial": 0.9,
    "phase 3": 0.9,
    "rct": 0.9,
    "randomized controlled trial": 0.9,
    "phase 2 clinical trial": 0.8,
    "phase 2": 0.8,
    "phase 1 clinical trial": 0.7,
    "phase 1": 0.7,
    "observational cohort study": 0.7,
    "cohort study": 0.7,
    "preclinical / in vitro study": 0.5,
    "in vitro study": 0.5,
    "preclinical": 0.5,
    "pharmacological database entry": 0.5,
}

# Impact factor estimates by source database registry
SOURCE_IMPACT_FACTORS = {
    SourceType.PUBMED: 3.5,
    SourceType.CLINICAL_TRIALS: 4.0,
    SourceType.DRUGBANK: 3.0,
    SourceType.OTHER: 1.0,
}


def calculate_study_type_score(study_type: Optional[str]) -> float:
    """Calculate normalized study type score (0.0 - 1.0) based on medical evidence hierarchy.
    
    Assumption: Higher phase clinical trials and systematic reviews carry higher evidence weight.
    """
    if not study_type:
        return 0.4

    normalized = study_type.strip().lower()
    for key, weight in STUDY_TYPE_WEIGHTS.items():
        if key in normalized:
            return weight

    return 0.5


def calculate_recency_score(publication_date: Optional[str], current_year: int = 2026) -> float:
    """Calculate publication recency score (0.0 - 1.0) based on publication year.
    
    Assumption: Publication score decreases by 0.05 per year elapsed from current_year, capped between 0.2 and 1.0.
    """
    if not publication_date:
        return 0.5

    # Extract 4-digit year pattern
    match = re.search(r"\b(19\d{2}|20\d{2})\b", publication_date)
    if not match:
        return 0.5

    try:
        pub_year = int(match.group(1))
        years_old = max(0, current_year - pub_year)
        score = 1.0 - (years_old * 0.05)
        return float(max(0.2, min(1.0, score)))
    except ValueError:
        return 0.5


def calculate_impact_factor(source: SourceType) -> float:
    """Return estimated impact factor baseline based on source database type."""
    return SOURCE_IMPACT_FACTORS.get(source, 1.0)


def calculate_citation_score(citation_count: Optional[int]) -> float:
    """Return raw citation count as float (>= 0.0)."""
    if citation_count is None or citation_count < 0:
        return 0.0
    return float(citation_count)


def calculate_semantic_similarity(evidence: EvidenceRecord, keywords: Optional[List[str]] = None) -> float:
    """Calculate deterministic keyword overlap similarity score (0.0 - 1.0).
    
    Assumption: Jaccard term overlap between query keywords and evidence title/abstract.
    If no keywords provided, defaults to baseline similarity of 0.5.
    """
    if not keywords:
        return 0.5

    text_to_search = f"{evidence.title} {evidence.abstract_content or ''}".lower()
    text_words = set(re.findall(r"\b\w{2,}\b", text_to_search))

    if not text_words:
        return 0.5

    query_words = set(k.lower() for k in keywords if len(k) > 1)
    if not query_words:
        return 0.5

    intersection = query_words.intersection(text_words)
    union = query_words.union(text_words)

    overlap_ratio = len(intersection) / len(query_words) if query_words else 0.0
    jaccard_ratio = len(intersection) / len(union) if union else 0.0

    score = 0.7 * overlap_ratio + 0.3 * jaccard_ratio
    return float(max(0.0, min(1.0, score)))


def calculate_eqs(
    study_type_score: float,
    recency_score: float,
    citation_count: Optional[int],
    impact_factor: float = 1.0,
) -> float:
    """Calculate Evidence Quality Score (EQS) (0.0 - 1.0).
    
    Assumption: EQS is a deterministic weighted average of evidence strength parameters:
    - 40% Study Type Weight (study design hierarchy)
    - 30% Recency Score (publication freshness)
    - 30% Citation / Registry Score (normalized citation count + registry baseline)
    """
    norm_citations = min(1.0, (citation_count or 0) / 100.0)
    norm_impact = min(1.0, impact_factor / 5.0)

    citation_component = 0.7 * norm_citations + 0.3 * norm_impact

    eqs = (0.4 * study_type_score) + (0.3 * recency_score) + (0.3 * citation_component)
    return float(max(0.0, min(1.0, eqs)))
