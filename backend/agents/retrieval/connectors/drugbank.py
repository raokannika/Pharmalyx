"""
DrugBank Connector — fetches drug profiles and interactions.

Uses the DrugBank API. Falls back gracefully when API key is
unavailable or invalid.
"""

from __future__ import annotations

import logging
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings

logger = logging.getLogger("pharmalyx.connector.drugbank")


class DrugBankConnector:
    """Async connector for DrugBank API."""

    BASE_URL = "https://api.drugbank.com/v1"

    def __init__(self):
        self.api_key = settings.DRUGBANK_API_KEY
        self._available = bool(self.api_key)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def get_drug(self, drug_name: str) -> dict | None:
        """Search for a drug by name and return its profile."""
        if not self._available:
            logger.info("DrugBank API key not configured, skipping drug lookup for '%s'", drug_name)
            return None

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                # Search by name
                r = await client.get(
                    f"{self.BASE_URL}/drugs",
                    params={"q": drug_name, "fuzzy": "true"},
                    headers=self._headers(),
                )
                if r.status_code != 200 or not r.json():
                    logger.warning("DrugBank search failed for '%s': %d", drug_name, r.status_code)
                    return None

                results = r.json()
                if not results:
                    return None

                drug_id = results[0].get("drugbank_id", "")
                if not drug_id:
                    return None

                # Get full profile
                r2 = await client.get(
                    f"{self.BASE_URL}/drugs/{drug_id}",
                    headers=self._headers(),
                )
                if r2.status_code != 200:
                    return None

                return self._normalise(r2.json())

        except Exception as e:
            logger.warning("DrugBank lookup failed for '%s': %s", drug_name, e)
            return None

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def get_interactions(self, drug_name: str) -> list[dict]:
        """Get drug-drug interactions for a given drug."""
        if not self._available:
            return []

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                r = await client.get(
                    f"{self.BASE_URL}/ddi",
                    params={"drug": drug_name},
                    headers=self._headers(),
                )
                if r.status_code == 200:
                    return r.json() if isinstance(r.json(), list) else []
                return []
        except Exception as e:
            logger.warning("DrugBank interaction lookup failed: %s", e)
            return []

    def _normalise(self, drug: dict) -> dict:
        """Normalise DrugBank response to our unified schema."""
        drugbank_id = drug.get("drugbank_id", "")
        return {
            "drugbank_id": drugbank_id,
            "title": drug.get("name", ""),
            "abstract": drug.get("description", ""),
            "mechanism_of_action": drug.get("mechanism_of_action", ""),
            "pharmacokinetics": drug.get("pharmacokinetics", ""),
            "indication": drug.get("indication", ""),
            "contraindications": drug.get("contraindications", ""),
            "drug_interactions": drug.get("drug_interactions", []),
            "authors": [],
            "journal": "DrugBank",
            "publication_year": None,
            "source": "drugbank",
            "url": f"https://go.drugbank.com/drugs/{drugbank_id}",
        }
