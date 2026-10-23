"""
PubMed Connector — searches and fetches abstracts from NCBI Entrez.
"""

from __future__ import annotations

import logging
from xml.etree import ElementTree as ET

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings

logger = logging.getLogger("pharmalyx.connector.pubmed")


class PubMedConnector:
    """Async connector for PubMed Entrez API."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(self):
        self.api_key = settings.PUBMED_API_KEY

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def search(
        self,
        query: str,
        max_results: int = 50,
        date_range: dict | None = None,
    ) -> list[str]:
        """Search PubMed and return list of PMIDs."""
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "sort": "relevance",
            "retmode": "json",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        if date_range:
            params["datetype"] = "pdat"
            if "from" in date_range:
                params["mindate"] = str(date_range["from"])[:4]
            if "to" in date_range:
                params["maxdate"] = str(date_range["to"])[:4]

        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(f"{self.BASE_URL}/esearch.fcgi", params=params)
            r.raise_for_status()
            data = r.json()
            pmids = data.get("esearchresult", {}).get("idlist", [])
            logger.info("PubMed search returned %d PMIDs for query: %s", len(pmids), query[:60])
            return pmids

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def fetch_abstracts(self, pmids: list[str]) -> list[dict]:
        """Fetch abstract data for PMIDs in batches of 200."""
        if not pmids:
            return []

        results = []
        for i in range(0, len(pmids), 200):
            batch = pmids[i : i + 200]
            params = {
                "db": "pubmed",
                "id": ",".join(batch),
                "retmode": "xml",
                "rettype": "abstract",
            }
            if self.api_key:
                params["api_key"] = self.api_key

            async with httpx.AsyncClient(timeout=60) as client:
                r = await client.get(f"{self.BASE_URL}/efetch.fcgi", params=params)
                r.raise_for_status()
                results.extend(self._parse_xml(r.text))

        logger.info("PubMed fetched %d abstracts", len(results))
        return results

    def _parse_xml(self, xml_text: str) -> list[dict]:
        """Parse PubMed XML response into structured dicts."""
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as e:
            logger.error("XML parse error: %s", e)
            return []

        articles = []
        for article in root.findall(".//PubmedArticle"):
            try:
                medline = article.find("MedlineCitation")
                if medline is None:
                    continue
                art = medline.find("Article")
                if art is None:
                    continue

                # PMID
                pmid_elem = medline.find("PMID")
                pmid = pmid_elem.text if pmid_elem is not None else ""

                # Title — use itertext to preserve text within child tags (e.g. <i>KRAS</i>)
                title_elem = art.find("ArticleTitle")
                title = "".join(title_elem.itertext()).strip() if title_elem is not None else ""

                # Abstract — concatenate multiple AbstractText elements preserving child markup
                abstract_parts = []
                for at in art.findall(".//AbstractText"):
                    label = at.get("Label", "")
                    text = "".join(at.itertext()).strip()
                    if label:
                        abstract_parts.append(f"{label}: {text}")
                    else:
                        abstract_parts.append(text)
                abstract = " ".join(abstract_parts)

                # Journal
                journal_elem = art.find(".//Title")
                journal = "".join(journal_elem.itertext()).strip() if journal_elem is not None else ""

                # Year
                pub_date = medline.find(".//PubDate")
                year = None
                if pub_date is not None:
                    year_elem = pub_date.find("Year")
                    if year_elem is not None and year_elem.text:
                        try:
                            year = int(year_elem.text)
                        except ValueError:
                            pass
                    if year is None:
                        medline_date = pub_date.find("MedlineDate")
                        if medline_date is not None and medline_date.text:
                            try:
                                year = int(medline_date.text[:4])
                            except ValueError:
                                pass

                # Authors
                authors = []
                for a in medline.findall(".//Author"):
                    last = a.find("LastName")
                    fore = a.find("ForeName")
                    if last is not None and last.text:
                        name = last.text
                        if fore is not None and fore.text:
                            name += f" {fore.text}"
                        authors.append(name)

                # MeSH terms
                mesh_terms = []
                for m in medline.findall(".//MeshHeading"):
                    desc = m.find("DescriptorName")
                    if desc is not None and desc.text:
                        mesh_terms.append(desc.text)

                # DOI
                doi = ""
                for eid in art.findall(".//ELocationID"):
                    if eid.get("EIdType") == "doi":
                        doi = eid.text or ""
                        break

                articles.append({
                    "pmid": pmid,
                    "title": title,
                    "abstract": abstract,
                    "journal": journal,
                    "publication_year": year,
                    "authors": authors,
                    "mesh_terms": mesh_terms,
                    "doi": doi,
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    "source": "pubmed",
                })
            except Exception as e:
                logger.warning("Error parsing PubMed article: %s", e)
                continue

        return articles
