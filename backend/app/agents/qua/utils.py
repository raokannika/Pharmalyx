"""
Utility functions for Query Understanding Agent (QUA).
Includes text cleaning, stop-word filtering, and normalization.
"""

import re
from typing import List, Optional, Set

COMMON_STOP_WORDS: Set[str] = {
    "a", "an", "the", "and", "or", "but", "if", "because", "as", "until", "while",
    "of", "at", "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "from", "up", "upon", "down",
    "in", "out", "on", "off", "over", "under", "again", "further", "then", "once",
    "here", "there", "when", "where", "why", "how", "all", "any", "both", "each",
    "few", "more", "most", "other", "some", "such", "no", "nor", "not", "only",
    "own", "same", "so", "than", "too", "very", "can", "will", "just", "should",
    "now", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "having", "do", "does", "did", "doing", "could", "would", "treat", "used",
    "use", "using", "effect", "effects", "role", "roles", "what", "which", "who",
    "whom", "this", "that", "these", "those"
}


def clean_text(text: str) -> str:
    """Normalize whitespace and strip leading/trailing spaces."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def remove_punctuation(text: str) -> str:
    """Strip special punctuation except alphanumeric, spaces, and hyphens."""
    if not text:
        return ""
    return re.sub(r"[^\w\s\-]", "", text)


def extract_keywords(text: str, custom_stop_words: Optional[Set[str]] = None) -> List[str]:
    """Clean text, remove stop words, and return unique extracted keywords preserving order."""
    if not text:
        return []

    stop_words = COMMON_STOP_WORDS if custom_stop_words is None else custom_stop_words
    cleaned = remove_punctuation(text)
    words = cleaned.split()

    keywords: List[str] = []
    seen: Set[str] = set()

    for word in words:
        normalized = word.strip().lower()
        if len(normalized) > 1 and normalized not in stop_words and normalized not in seen:
            seen.add(normalized)
            keywords.append(word.strip())

    return keywords
