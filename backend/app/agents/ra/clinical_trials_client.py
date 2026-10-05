"""
ClinicalTrials.gov Client for Retrieval Agent (RA).
Fetches REAL clinical trial records from ClinicalTrials.gov v2 API.
"""

import logging
from typing import List
import httpx

from app.models.common import SourceType
from app.models.evidence import EvidenceRecord
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)


class ClinicalTrialsClient:
    """Retrieval client for ClinicalTrials.gov registry using v2 REST API."""

    BASE_URL = "https://clinicaltrials.gov/api/v2"

    def search(self, structured_query: StructuredQuery, max_results: int = 10) -> List[EvidenceRecord]:
        """Search ClinicalTrials.gov for real clinical trials matching query parameters."""
        molecules = [m.name for m in structured_query.molecules]
        mol_str = molecules[0] if molecules else ""
        disease_str = structured_query.target_indication or ""

        if disease_str in ("Target Clinical Indication", "Unspecified Indication", "None"):
            disease_str = ""
        if mol_str in ("Target Compound", "Unspecified Molecule", "None"):
            mol_str = ""

        logger.info(f"ClinicalTrialsClient querying v2 API for intervention='{mol_str}', condition='{disease_str}'")

        params = {
            "format": "json",
            "pageSize": min(max_results, 20),
        }
        if disease_str:
            params["query.cond"] = disease_str
        if mol_str:
            params["query.intr"] = mol_str

        if "query.cond" not in params and "query.intr" not in params:
            params["query.term"] = getattr(structured_query, "original_query", "") or getattr(structured_query, "raw_query", "") or "clinical study"

        records: List[EvidenceRecord] = []
        try:
            with httpx.Client(timeout=20.0) as client:
                r = client.get(f"{self.BASE_URL}/studies", params=params)
                if r.status_code != 200:
                    logger.warning(f"ClinicalTrials.gov API returned status {r.status_code}")
                    return []

                studies = r.json().get("studies", [])
                for study in studies:
                    proto = study.get("protocolSection", {})
                    ident = proto.get("identificationModule", {})
                    desc = proto.get("descriptionModule", {})
                    status_mod = proto.get("statusModule", {})
                    design = proto.get("designModule", {})

                    nct_id = ident.get("nctId", "").strip()
                    if not nct_id:
                        continue

                    title = ident.get("officialTitle") or ident.get("briefTitle", "")
                    if not title:
                        title = f"Clinical Trial {nct_id}"

                    phases = design.get("phases", [])
                    phase_str = ", ".join(phases) if phases else "Unspecified Phase"

                    summary = desc.get("briefSummary", "") or title

                    pub_date = "2024-01-01"
                    start_date = status_mod.get("startDateStruct", {})
                    if start_date and start_date.get("date"):
                        d_str = start_date.get("date", "")
                        if len(d_str) >= 4 and d_str[:4].isdigit():
                            pub_date = f"{d_str[:4]}-01-01"

                    records.append(
                        EvidenceRecord(
                            title=title,
                            source=SourceType.CLINICAL_TRIALS,
                            identifier=nct_id,
                            abstract_content=summary,
                            publication_date=pub_date,
                            authors=["ClinicalTrials.gov Registry Sponsor"],
                            citation_count=5,
                            study_type=f"Clinical Trial ({phase_str})",
                            url=f"https://clinicaltrials.gov/study/{nct_id}",
                        )
                    )
        except Exception as e:
            logger.error(f"Error querying ClinicalTrials.gov API: {e}")
            return []

        logger.info(f"ClinicalTrialsClient returned {len(records)} real records")
        return records
