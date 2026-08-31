"""
Service layer for Query Understanding Agent (QUA).
Coordinates parsing, validation, and StructuredQuery construction.
"""

import logging
from typing import Optional

from app.agents.qua.parser import QueryParser
from app.agents.qua.validator import QueryValidator
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)


class QUAService:
    """Business logic service executing QUA workflow."""

    def __init__(self, parser: Optional[QueryParser] = None, validator: Optional[QueryValidator] = None):
        self.parser = parser or QueryParser()
        self.validator = validator or QueryValidator()

    def process_query(self, raw_query: str) -> StructuredQuery:
        """Process natural language query into a validated StructuredQuery model.
        
        Args:
            raw_query: User research question string.
            
        Returns:
            StructuredQuery model.
        """
        logger.info(f"QUA service processing query: '{raw_query}'")

        # 1. Parse raw query
        parsed_data = self.parser.parse(raw_query)
        logger.debug(f"Parser output: {parsed_data}")

        # 2. Validate parsed components
        validated_data = self.validator.validate(parsed_data)
        logger.debug("Validation completed")

        # 3. Construct StructuredQuery reusing existing Pydantic model
        structured_query = StructuredQuery(
            original_query=validated_data["original_query"],
            intent=validated_data["intent"],
            molecules=validated_data["molecules"],
            target_indication=validated_data["target_indication"],
            temporal_information=validated_data["temporal_information"],
            extracted_keywords=validated_data["extracted_keywords"],
        )

        logger.info(f"StructuredQuery created successfully with ID: {structured_query.query_id}")
        return structured_query
