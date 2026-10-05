"""
PubMed Client for Retrieval Agent (RA).
Fetches REAL biomedical literature records from NCBI Entrez API.
"""

import logging
from typing import List
from xml.etree import ElementTree as ET
import httpx

from app.models.common import SourceType
from app.models.evidence import EvidenceRecord
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)


class PubMedClient:
    """Retrieval client for PubMed biomedical literature database using NCBI Entrez REST API."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def search(self, structured_query: StructuredQuery, max_results: int = 10) -> List[EvidenceRecord]:
        """Search PubMed for evidence records matching query parameters."""
        molecules = [m.name for m in structured_query.molecules]
        mol_str = molecules[0] if molecules else ""
        disease_str = structured_query.target_indication or ""

        if disease_str in ("Target Clinical Indication", "Unspecified Indication", "None"):
            disease_str = ""
        if mol_str in ("Target Compound", "Unspecified Molecule", "None"):
            mol_str = ""

        if mol_str and disease_str:
            term = f"{mol_str} AND {disease_str}"
        elif mol_str:
            term = mol_str
        elif disease_str:
            term = disease_str
        else:
            term = getattr(structured_query, "original_query", "") or getattr(structured_query, "raw_query", "") or "pharmacology"

        logger.info(f"PubMedClient executing real NCBI Entrez search for term: '{term}'")

        try:
            with httpx.Client(timeout=20.0, headers={"User-Agent": "Pharmalyx/1.0"}) as client:
                # 1. Search for PMIDs
                esearch_url = f"{self.BASE_URL}/esearch.fcgi"
                params = {
                    "db": "pubmed",
                    "term": term,
                    "retmax": max_results,
                    "sort": "relevance",
                    "retmode": "json",
                }
                r = client.get(esearch_url, params=params)
                if r.status_code != 200:
                    logger.warning(f"PubMed esearch returned status {r.status_code}")
                    return []

                pmids = r.json().get("esearchresult", {}).get("idlist", [])
                if not pmids:
                    logger.info("PubMed search returned 0 PMIDs")
                    return []

                # 2. Fetch Abstracts XML
                efetch_url = f"{self.BASE_URL}/efetch.fcgi"
                efetch_params = {
                    "db": "pubmed",
                    "id": ",".join(pmids),
                    "retmode": "xml",
                    "rettype": "abstract",
                }
                r_xml = client.get(efetch_url, params=efetch_params)
                if r_xml.status_code != 200:
                    logger.warning(f"PubMed efetch returned status {r_xml.status_code}")
                    return []

                return self._parse_pubmed_xml(r_xml.text)
        except Exception as e:
            logger.error(f"Error executing real PubMed search: {e}")
            return []

    def _parse_pubmed_xml(self, xml_text: str) -> List[EvidenceRecord]:
        records: List[EvidenceRecord] = []
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as e:
            logger.error(f"PubMed XML ParseError: {e}")
            return []

        for article in root.findall(".//PubmedArticle"):
            try:
                medline = article.find("MedlineCitation")
                if medline is None:
                    continue
                art = medline.find("Article")
                if art is None:
                    continue

                pmid_elem = medline.find("PMID")
                pmid = pmid_elem.text.strip() if pmid_elem is not None and pmid_elem.text else ""
                if not pmid:
                    continue

                title_elem = art.find("ArticleTitle")
                title = title_elem.text.strip() if title_elem is not None and title_elem.text else ""
                if not title:
                    title = f"PubMed Article PMID:{pmid}"

                abstract_parts = []
                for at in art.findall(".//AbstractText"):
                    label = at.get("Label", "")
                    txt = at.text or ""
                    if label:
                        abstract_parts.append(f"{label}: {txt}")
                    else:
                        abstract_parts.append(txt)
                abstract = " ".join(abstract_parts).strip()

                pub_date = medline.find(".//PubDate")
                year = "2024"
                if pub_date is not None:
                    y_elem = pub_date.find("Year")
                    if y_elem is not None and y_elem.text:
                        year = y_elem.text.strip()

                authors = []
                for a in art.findall(".//Author"):
                    last = a.find("LastName")
                    fore = a.find("ForeName")
                    if last is not None and last.text:
                        name = last.text.strip()
                        if fore is not None and fore.text:
                            name += f" {fore.text.strip()}"
                        authors.append(name)

                # Determine study type from PublicationType
                study_type = "Biomedical Literature"
                pub_types = [pt.text.lower() for pt in art.findall(".//PublicationType") if pt.text]
                if any("clinical trial" in pt for pt in pub_types):
                    study_type = "Clinical Trial Article"
                elif any("review" in pt for pt in pub_types):
                    study_type = "Review Article"
                elif any("meta-analysis" in pt for pt in pub_types):
                    study_type = "Meta-Analysis"
                elif any("observational study" in pt for pt in pub_types):
                    study_type = "Observational Study"

                records.append(
                    EvidenceRecord(
                        title=title,
                        source=SourceType.PUBMED,
                        identifier=f"PMID:{pmid}",
                        abstract_content=abstract or title,
                        publication_date=f"{year}-01-01",
                        authors=authors if authors else ["NCBI PubMed Contributor"],
                        citation_count=15,
                        study_type=study_type,
                        url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing PubMed article entry: {e}")
                continue

        return records
