"""
ClinicalTrials.gov Connector — searches the v2 API for clinical studies.
"""

from __future__ import annotations

import logging
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger("pharmalyx.connector.clinicaltrials")


class ClinicalTrialsConnector:
    """Async connector for ClinicalTrials.gov v2 API."""

    BASE_URL = "https://clinicaltrials.gov/api/v2"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def search(
        self,
        condition: str = "",
        intervention: str = "",
        max_results: int = 20,
    ) -> list[dict]:
        """Search ClinicalTrials.gov for matching studies."""
        params: dict = {
            "format": "json",
            "pageSize": min(max_results, 100),
        }
        if condition:
            params["query.cond"] = condition
        if intervention:
            params["query.intr"] = intervention

        if not condition and not intervention:
            return []

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.get(f"{self.BASE_URL}/studies", params=params)
                r.raise_for_status()
                studies = r.json().get("studies", [])
                logger.info(
                    "ClinicalTrials.gov returned %d studies for condition='%s' intervention='%s'",
                    len(studies), condition[:30], intervention[:30],
                )
                return [self._normalise(s) for s in studies]
        except Exception as e:
            logger.error("ClinicalTrials.gov search failed: %s", e)
            return []

    def _normalise(self, study: dict) -> dict:
        """Normalise a ClinicalTrials.gov study to our unified schema."""
        proto = study.get("protocolSection", {})
        ident = proto.get("identificationModule", {})
        desc = proto.get("descriptionModule", {})
        status = proto.get("statusModule", {})
        design = proto.get("designModule", {})
        outcomes = proto.get("outcomesModule", {})
        contacts = proto.get("contactsLocationsModule", {})
        sponsor = proto.get("sponsorCollaboratorsModule", {})

        nct_id = ident.get("nctId", "")
        title = ident.get("officialTitle") or ident.get("briefTitle", "")

        # Sponsor
        lead_sponsor = ""
        if sponsor:
            ls = sponsor.get("leadSponsor", {})
            lead_sponsor = ls.get("name", "")

        # Phase
        phases = design.get("phases", [])
        phase_str = ", ".join(phases) if phases else "N/A"

        # Primary outcomes
        primary_outcomes = []
        for o in outcomes.get("primaryOutcomes", []):
            measure = o.get("measure", "")
            if measure:
                primary_outcomes.append(measure)

        # Year from dates
        year = None
        start_date = status.get("startDateStruct", {})
        if start_date:
            date_str = start_date.get("date", "")
            if date_str:
                try:
                    year = int(date_str[:4])
                except (ValueError, IndexError):
                    pass

        return {
            "nct_id": nct_id,
            "title": title,
            "abstract": desc.get("briefSummary", ""),
            "full_text": desc.get("detailedDescription", ""),
            "status": status.get("overallStatus", ""),
            "phase": phase_str,
            "study_type": design.get("studyType", ""),
            "enrollment": design.get("enrollmentInfo", {}).get("count"),
            "primary_outcomes": primary_outcomes,
            "lead_sponsor": lead_sponsor,
            "publication_year": year,
            "authors": [lead_sponsor] if lead_sponsor else [],
            "source": "clinicaltrials",
            "url": f"https://clinicaltrials.gov/study/{nct_id}",
        }
