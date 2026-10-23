"""
Parser module for Query Understanding Agent (QUA).
Responsible for extracting drugs, diseases, intents, temporal info, and keywords.
"""

import logging
import re
from typing import Dict, List, Optional, Tuple

from app.agents.qua.utils import clean_text, extract_keywords, remove_punctuation
from app.models.common import MoleculeEntity

logger = logging.getLogger(__name__)

# Intent detection pattern mappings
INTENT_PATTERNS: List[Tuple[str, str]] = [
    (r"\b(repurpos\w*|re-purpos\w*|reposition\w*|off-label|new indication)\b", "Drug Repurposing"),
    (r"\b(side effect\w*|adverse|toxic\w*|safety|risk\w*|contraindicat\w*)\b", "Safety & Toxicity"),
    (r"\b(mechanism|mode of action|moa|pathway|target|bind\w*)\b", "Mechanism of Action"),
    (r"\b(interaction\w*|combin\w*|synergy|co-adminis\w*)\b", "Drug Interaction"),
    (r"\b(efficac\w*|treat\w*|outcome\w*|trial\w*|response|benefit\w*)\b", "Efficacy & Clinical Outcome"),
]

# Suffixes commonly associated with drug names
DRUG_SUFFIXES: Tuple[str, ...] = (
    "in", "mab", "ib", "ol", "stat", "vir", "tan", "pril", "pine", "pam", "lam",
    "statin", "cillin", "mycin", "cycline", "zole", "tinib", "zumab", "ximab", "gliflozin",
    "gliptin", "tide", "lukast", "parib", "sartan", "ciclib", "lisib", "rafenib", "afil",
)

# Known list of common drug/molecule names for domain heuristic matching
KNOWN_DRUGS: set[str] = {
    "metformin", "aspirin", "ibuprofen", "paracetamol",
    "acetaminophen", "pembrolizumab", "atorvastatin",
    "omeprazole", "rituximab", "adalimumab", "imatinib",
    "remdesivir", "rapamycin", "sirolimus", "doxorubicin",
    "paclitaxel", "cisplatin", "lenalidomide",
    "empagliflozin", "dapagliflozin", "semaglutide",
    "tirzepatide", "donepezil", "lecanemab",
    "montelukast", "ibrutinib", "sotorasib", "olaparib",
    "baricitinib", "tofacitinib", "ruxolitinib", "propranolol",
    "cannabidiol", "losartan", "nivolumab", "trastuzumab"
}

# Known disease patterns
DISEASE_PATTERNS: List[str] = [
    r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:disease|syndrome|disorder|cancer|carcinoma|lymphoma|leukemia|infection|dementia))\b",
    r"\b(asthma|copd|bronchitis|alzheimer's(?:\s+disease)?|parkinson's(?:\s+disease)?|type 2 diabetes|diabetes mellitus|diabetes|hypertension|multiple sclerosis|rheumatoid arthritis|breast cancer|lung cancer|prostate cancer|melanoma|glioblastoma|covid-19|sars-cov-2|depression|schizophrenia|atherosclerosis|hyperlipidemia|heart failure|stroke|epilepsy|obesity|dementia|nafld|nash)\b",
]


class QueryParser:
    """Parses natural language pharmaceutical queries into structured component dictionaries."""

    def parse(self, query: str) -> Dict:
        """Parse raw query text into structured fields.
        
        Args:
            query: Raw natural language string.
            
        Returns:
            Dict containing parsed fields.
        """
        cleaned_query = clean_text(query)
        logger.debug(f"Parsing query string: '{cleaned_query}'")

        intent = self._detect_intent(cleaned_query)
        molecules = self._extract_molecules(cleaned_query)
        disease = self._extract_disease(cleaned_query)
        temporal = self._extract_temporal(cleaned_query)
        keywords = extract_keywords(cleaned_query)

        return {
            "original_query": cleaned_query,
            "intent": intent,
            "molecules": molecules,
            "target_indication": disease,
            "temporal_information": temporal,
            "extracted_keywords": keywords,
        }

    def _detect_intent(self, text: str) -> str:
        """Detect research intent based on pattern matching."""
        lower_text = text.lower()
        for pattern, intent in INTENT_PATTERNS:
            if re.search(pattern, lower_text):
                return intent
        return "General Pharmaceutical Research"

    def _extract_molecules(self, text: str) -> List[MoleculeEntity]:
        """Extract drug/molecule entities from input text."""
        extracted_names: set[str] = set()
        cleaned_text = remove_punctuation(text)
        tokens = cleaned_text.split()

        for token in tokens:
            lower_token = token.lower()
            if lower_token in KNOWN_DRUGS or any(
                lower_token.endswith(suf) for suf in DRUG_SUFFIXES if len(lower_token) > len(suf) + 2
            ):
                extracted_names.add(token.capitalize())

        # Fallback for capitalized tokens
        matches = re.findall(r"\b([A-Z][a-z]{3,})\b", text)
        for m in matches:
            if m.lower() in KNOWN_DRUGS:
                extracted_names.add(m.capitalize())

        return [MoleculeEntity(name=name) for name in sorted(extracted_names)]

    def _extract_disease(self, text: str) -> Optional[str]:
        """Extract target indication or disease name."""
        lower_text = text.lower()

        for pattern in DISEASE_PATTERNS:
            match = re.search(pattern, text if "A-Z" in pattern else lower_text, re.IGNORECASE)
            if match:
                found = match.group(1).strip()
                return found.title() if found.islower() else found

        # Fallback heuristic: phrase after indication prepositions and action phrases
        fallback_match = re.search(
            r"\b(?:repurposed\s+for|repurposing(?:\s+potential)?\s+(?:of\s+[A-Za-z0-9\-]+\s+)?for|in\s+treating|in\s+the\s+treatment\s+of|treatment\s+of|treating|treat|for\s+managing|for\s+the\s+management\s+of|management\s+of|for\s+the\s+prevention\s+of|prevention\s+of|preventing|in\s+patients\s+with|in|for|against|on)\s+([A-Za-z0-9\s\'\-]+)",
            text,
            re.IGNORECASE,
        )
        if fallback_match:
            candidate = fallback_match.group(1).strip()
            # Strip leading action verbs/articles
            candidate = re.sub(
                r"^(?:treating|the\s+treatment\s+of|treatment\s+of|managing|the\s+management\s+of|management\s+of|preventing|the\s+prevention\s+of|prevention\s+of)\s+",
                "",
                candidate,
                flags=re.IGNORECASE,
            ).strip()
            candidate = re.sub(r"[\?\.\!;,]+$", "", candidate).strip()
            words = candidate.split()
            if candidate and len(words) <= 5 and not any(w.lower() in KNOWN_DRUGS for w in words):
                return candidate.title() if candidate.islower() else candidate

        return None

    def _extract_temporal(self, text: str) -> Optional[str]:
        """Extract temporal constraints or phase information."""
        match = re.search(r"\b(phase\s+[1-4]|20\d{2}|last\s+\d+\s+years?|recent)\b", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None
