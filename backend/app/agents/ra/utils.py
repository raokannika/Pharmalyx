"""
Utility functions for Retrieval Agent (RA).
Provides metadata normalization and evidence deduplication.
"""

import logging
import re
from typing import List, Set

from app.models.evidence import EvidenceRecord

logger = logging.getLogger(__name__)


def normalize_title(title: str) -> str:
    """Clean and normalize title string for comparison."""
    if not title:
        return ""
    cleaned = re.sub(r"[^\w\s]", "", title.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def deduplicate_evidence(records: List[EvidenceRecord]) -> List[EvidenceRecord]:
    """Deduplicate evidence records based on identifier or normalized title.

    Args:
        records: List of EvidenceRecord objects.

    Returns:
        Deduplicated list of EvidenceRecord objects.
    """
    deduped: List[EvidenceRecord] = []
    seen_identifiers: Set[str] = set()
    seen_titles: Set[str] = set()

    for record in records:
        norm_id = record.identifier.strip().upper() if record.identifier else ""
        norm_title = normalize_title(record.title)

        if norm_id and norm_id in seen_identifiers:
            logger.debug(f"Duplicate evidence skipped by identifier: '{record.identifier}'")
            continue

        if norm_title and norm_title in seen_titles:
            logger.debug(f"Duplicate evidence skipped by title: '{record.title}'")
            continue

        if norm_id:
            seen_identifiers.add(norm_id)
        if norm_title:
            seen_titles.add(norm_title)

        deduped.append(record)

    logger.info(f"Deduplicated {len(records)} evidence items down to {len(deduped)}")
    return deduped
