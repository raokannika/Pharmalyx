"""
Validator module for Query Understanding Agent (QUA).
Validates parsed fields, checks for empty strings, and deduplicates keywords.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class QueryValidationError(ValueError):
    """Raised when query validation fails due to empty text or invalid format."""
    pass


class QueryValidator:
    """Validates extracted query fields according to business rules."""

    def validate(self, parsed_data: Dict) -> Dict:
        """Validate and clean parsed query dictionary.
        
        Args:
            parsed_data: Output dictionary from QueryParser.
            
        Returns:
            Dict: Validated dictionary ready for StructuredQuery model creation.
            
        Raises:
            QueryValidationError: If query text is missing or blank.
        """
        query_text = parsed_data.get("original_query", "")
        if not query_text or not query_text.strip():
            logger.error("Query validation failed: empty or whitespace query provided")
            raise QueryValidationError("Query string cannot be empty or whitespace only.")

        # Ensure intent is present
        intent = parsed_data.get("intent")
        if not intent or not intent.strip():
            parsed_data["intent"] = "General Pharmaceutical Research"

        # Deduplicate keywords preserving order
        keywords = parsed_data.get("extracted_keywords", [])
        deduped: List[str] = []
        seen = set()
        for kw in keywords:
            cleaned_kw = kw.strip()
            if cleaned_kw and cleaned_kw.lower() not in seen:
                seen.add(cleaned_kw.lower())
                deduped.append(cleaned_kw)
        parsed_data["extracted_keywords"] = deduped

        logger.debug("Validation completed successfully")
        return parsed_data
