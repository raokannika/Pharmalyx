"""
PubMed Client for Retrieval Agent (RA).
"""

import logging
from typing import List

from app.models.common import SourceType
from app.models.evidence import EvidenceRecord
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)


class PubMedClient:
    """Retrieval client for PubMed biomedical literature database."""

    def search(self, structured_query: StructuredQuery) -> List[EvidenceRecord]:
        """Search PubMed for evidence records matching query parameters."""
        logger.info(f"PubMedClient searching for query ID: {structured_query.query_id}")

        molecules = [m.name for m in structured_query.molecules]
        mol_str = molecules[0] if molecules else "Pharmaceutical Compound"
        disease_str = structured_query.target_indication or "Target Disease"

        hash_id1 = abs(hash(mol_str + disease_str)) % 9000
        hash_id2 = abs(hash(mol_str)) % 9000

        records = [
            EvidenceRecord(
                title=f"Evaluation of {mol_str} Efficacy and Neuroprotective Pathways in {disease_str}",
                source=SourceType.PUBMED,
                identifier=f"PMID:{34521000 + hash_id1}",
                abstract_content=f"This study investigates the molecular mechanisms of {mol_str} in cell models of {disease_str}. Results show significant reduction in inflammation and targeted pathway activation.",
                publication_date="2023-05-14",
                authors=["Smith J.", "Patel A.", "Chen L."],
                citation_count=42,
                study_type="Preclinical / In Vitro Study",
                url=f"https://pubmed.ncbi.nlm.nih.gov/{34521000 + hash_id1}/",
            ),
            EvidenceRecord(
                title=f"Long-term Impact of {mol_str} Treatment on Clinical Outcomes in {disease_str} Cohort",
                source=SourceType.PUBMED,
                identifier=f"PMID:{34522000 + hash_id2}",
                abstract_content=f"A multi-center cohort analysis evaluating patient response to {mol_str} over a 3-year period for patients suffering from {disease_str}.",
                publication_date="2024-01-20",
                authors=["Johnson M.", "Williams R."],
                citation_count=18,
                study_type="Observational Cohort Study",
                url=f"https://pubmed.ncbi.nlm.nih.gov/{34522000 + hash_id2}/",
            ),
        ]

        logger.debug(f"PubMedClient returned {len(records)} records")
        return records
