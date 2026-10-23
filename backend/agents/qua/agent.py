"""
Agent 1: Query Understanding Agent (QUA).

Transforms raw natural language pharmaceutical queries into structured
query objects with strict Molecule Grounding and intent classification.
"""

from __future__ import annotations

import json
import re
import time
import logging
from typing import Any

from models.schemas import (
    StructuredQuery, ExtractedEntity, TemporalFilter, IntentType,
    MoleculeGrounding, ConversationMessage,
)
from services.gemini_service import GeminiService

logger = logging.getLogger("pharmalyx.agent.qua")

QUA_SYSTEM_PROMPT = """You are a pharmaceutical research query analyst integrated into
Pharmalyx, a scientific evidence intelligence platform.

Your primary task: Analyse the researcher's query and extract structured information,
paying CRITICAL attention to MOLECULE GROUNDING.

MOLECULE GROUNDING RULES:
- Identify if the query specifies an APPROVED or EXPERIMENTAL DRUG MOLECULE (e.g., "montelukast", "metformin", "semaglutide", "pembrolizumab").
- Set "primary_molecule" to the canonical drug name.
- Set "molecule_identified" to true if a specific molecule is named; otherwise false.
- Set "target_indication" to the disease/condition being evaluated (e.g., "pediatric asthma", "NAFLD", "type 2 diabetes").
- Set "patient_population" (e.g. "pediatric patients", "adults", "elderly", "all").
- Set "therapy_area" (e.g. "Respiratory", "Metabolic", "Oncology", "Cardiovascular", "General").
- Set "geography" (e.g. "Global", "Southeast Asia", "North America", "EU").
- Set "time_horizon" (e.g. "5 Years", "Current").
- Set "user_intent": choose ONE from ["drug_repurposing", "evidence_retrieval", "drug_interaction", "clinical_trial", "contradiction_check", "drug_comparison", "general_summary"].

DO NOT INVENT A MOLECULE IF NONE IS MENTIONED IN THE QUERY. If no molecule is mentioned, set "molecule_identified": false and "primary_molecule": "Unspecified Molecule".

OUTPUT SCHEMA (JSON):
{{
  "grounding": {{
    "primary_molecule": "string",
    "molecule_identified": true/false,
    "target_indication": "string",
    "patient_population": "string",
    "therapy_area": "string",
    "geography": "string",
    "time_horizon": "string",
    "user_intent": "drug_repurposing | evidence_retrieval | drug_interaction | clinical_trial | contradiction_check | drug_comparison | general_summary"
  }},
  "entities": [
    {{
      "entity_text": "string",
      "entity_type": "Drug | Disease | Gene | Protein | Outcome | Population | Procedure",
      "canonical_name": "string",
      "mesh_id": "string",
      "confidence": 0.0
    }}
  ],
  "expanded_terms": {{
    "entity_canonical_name": ["synonym1", "synonym2", "mesh_term"]
  }},
  "temporal_filter": {{
    "from_year": 2018,
    "to_year": 2025,
    "recency_bias": true
  }},
  "comparison_mode": false,
  "comparison_entities": [],
  "pubmed_query_string": "string",
  "clinicaltrials_params": {{"condition": "string", "intervention": "string"}},
  "is_followup": false,
  "resolved_from_history": false
}}

CONVERSATION HISTORY:
{conversation_history}

CURRENT QUERY: {raw_query}
USER PREFERENCES: {user_preferences}
"""


# Expanded known drug dictionary covering common approved, experimental, and repurposed molecules
COMMON_DRUG_LEXICON: set[str] = {
    # Core reference molecules
    "metformin", "montelukast", "propranolol", "semaglutide", "tirzepatide",
    "pembrolizumab", "donepezil", "aspirin", "cannabidiol", "atorvastatin", "losartan",
    # Targeted Oncology & Kinase Inhibitors
    "ibrutinib", "sotorasib", "imatinib", "osimertinib", "erlotinib", "gefitinib",
    "baricitinib", "tofacitinib", "ruxolitinib", "olaparib", "rucaparib", "niraparib",
    "talazoparib", "vemurafenib", "dabrafenib", "trametinib", "cobimetinib",
    "palbociclib", "ribociclib", "abemaciclib", "alpelisib", "copanlisib", "idelalisib",
    "crizotinib", "ceritinib", "alectinib", "brigatinib", "lorlatinib", "entrectinib",
    "larotrectinib", "selpercatinib", "pralsetinib", "capmatinib", "tepotinib",
    "sunitinib", "sorafenib", "pazopanib", "axitinib", "cabozantinib", "lenvatinib",
    "regorafenib", "dasatinib", "nilotinib", "bosutinib", "ponatinib", "asciminib",
    # Biologics & Monoclonal Antibodies
    "adalimumab", "nivolumab", "rituximab", "trastuzumab", "infliximab", "dupilumab",
    "lecanemab", "donanemab", "aducanumab", "secukinumab", "ixekizumab", "ustekinumab",
    "guselkumab", "risankizumab", "vedolizumab", "belimumab", "daratumumab", "isatuximab",
    "elotuzumab", "brentuximab", "polatuzumab", "enfortumab", "sacituzumab",
    "cetuximab", "panitumumab", "bevacizumab", "ranibizumab", "aflibercept", "faricimab",
    "tocilizumab", "sarilumab", "canakinumab", "anakinra",
    # Cardiometabolic, Antidiabetics & Antithrombotics
    "dapagliflozin", "empagliflozin", "canagliflozin", "sitagliptin", "linagliptin",
    "saxagliptin", "liraglutide", "exenatide", "dulaglutide", "lixisenatide",
    "apixaban", "rivaroxaban", "edoxaban", "dabigatran", "clopidogrel", "ticagrelor",
    "prasugrel", "warfarin", "amlodipine", "nifedipine", "felodipine", "diltiazem",
    "verapamil", "lisinopril", "ramipril", "enalapril", "valsartan", "candesartan",
    "telmisartan", "irbesartan", "simvastatin", "rosuvastatin", "pravastatin",
    "pitavastatin", "ezetimibe", "bempedoic acid", "alirocumab", "evolocumab",
    "metoprolol", "atenolol", "carvedilol", "bisoprolol", "nebivolol", "spironolactone",
    "eplerenone", "finerenone", "sacubitril",
    # Antivirals & Antimicrobials
    "remdesivir", "paxlovid", "nirmatrelvir", "ritonavir", "sofosbuvir", "velpatasvir",
    "ledipasvir", "acyclovir", "valacyclovir", "ganciclovir", "oseltamivir",
    "amoxicillin", "ampicillin", "azithromycin", "clarithromycin", "doxycycline",
    "ciprofloxacin", "levofloxacin", "ceftriaxone", "vancomycin",
    # Neurology, Psychiatry & Immunology
    "levetiracetam", "lamotrigine", "carbamazepine", "valproate", "gabapentin",
    "pregabalin", "bupropion", "fluoxetine", "sertraline", "escitalopram",
    "duloxetine", "venlafaxine", "ketamine", "esketamine", "memantine",
    "galantamine", "rivastigmine", "fingolimod", "siponimod", "ozanimod",
    "methotrexate", "hydroxychloroquine", "dexamethasone", "prednisone",
    "methylprednisolone", "colchicine", "rapamycin", "sirolimus", "everolimus",
    "tacrolimus", "cyclosporine", "mycophenolate", "azathioprine", "lenalidomide",
    "pomalidomide", "thalidomide",
    # Classical Chemotherapies & Other Actives
    "cisplatin", "carboplatin", "oxaliplatin", "doxorubicin", "daunorubicin",
    "paclitaxel", "docetaxel", "fluorouracil", "gemcitabine", "capecitabine",
    "irinotecan", "etoposide", "cyclophosphamide", "ifosfamide", "sildenafil",
    "tadalafil", "vardenafil", "omeprazole", "pantoprazole", "esomeprazole",
    "lansoprazole", "ivacaftor", "lumacaftor", "elexacaftor", "tezacaftor",
    "eteplirsen", "nusinersen", "risdiplam",
}

# Standard INN/USAN pharmacological drug suffixes
DRUG_SUFFIXES: tuple[str, ...] = (
    "mab", "nib", "tinib", "rafenib", "lisib", "ciclib", "parib", "statin",
    "sartan", "gliflozin", "gliptin", "tide", "lukast", "vir", "olol", "pril",
    "pine", "zole", "prazole", "cillin", "mycin", "cycline", "cept", "afil",
    "mod", "kiren", "grel", "xaban", "gatran", "bactam", "zumab", "ximab",
)

# Common non-drug words to reject during candidate extraction
NON_DRUG_WORDS: set[str] = {
    "what", "when", "where", "which", "while", "who", "whom", "why", "how",
    "can", "could", "should", "would", "does", "did", "do", "is", "are", "was", "were",
    "has", "have", "had", "the", "this", "that", "these", "those",
    "compare", "comparison", "versus", "vs", "evaluating", "evaluate", "evaluation",
    "investigating", "investigate", "investigation", "repurposing", "repurpose", "repositioned",
    "evidence", "clinical", "trial", "trials", "study", "studies", "treatment", "treatments",
    "therapy", "therapies", "patient", "patients", "adult", "adults", "pediatric", "human", "humans",
    "drug", "drugs", "medicine", "medicines", "pharmaceutical", "pharmaceuticals",
    "disease", "diseases", "condition", "conditions", "syndrome", "disorder",
    "risk", "risks", "efficacy", "safety", "toxicity", "analysis", "overview", "review",
    "summary", "mechanism", "action", "interaction", "interactions", "protocol", "protocols",
    "outcome", "outcomes", "result", "results", "data", "finding", "findings", "table", "mobile",
    "profile", "people", "apple", "sample", "title", "single", "double", "multiple",
    "combine", "combination", "spine", "line", "mine", "fine", "nine", "shine", "define",
    "decline", "outline", "baseline", "online", "guideline", "vaccine", "routine",
    "determine", "examine", "discipline", "doctrine", "famine", "engine", "report", "reports",
    "phase", "placebo", "cohort", "dose", "dosage", "head", "novel", "potential",
}

DISEASE_KEYWORD_REGEX = (
    r'\b('
    r'non-alcoholic fatty liver disease|fatty liver disease|fatty liver|nafld|nash|'
    r'asthma|copd|bronchitis|alzheimer\'?s(?:\s+disease)?|parkinson\'?s(?:\s+disease)?|'
    r'type 2 diabetes|diabetes mellitus|diabetes|hypertension|multiple sclerosis|'
    r'rheumatoid arthritis|breast cancer|lung cancer|prostate cancer|melanoma|'
    r'glioblastoma(?:\s+multiforme)?|covid-19|sars-cov-2|depression|schizophrenia|'
    r'atherosclerosis|hyperlipidemia|heart failure|stroke|epilepsy|obesity|dementia|'
    r'cardiovascular risk reduction|cardiovascular risk|mantle cell lymphoma|'
    r'non-small cell lung cancer|nsclc|small cell lung cancer|sclc|crohn\'?s(?:\s+disease)?|'
    r'ulcerative colitis|inflammatory bowel disease|ibd|idiopathic pulmonary fibrosis|'
    r'ipf|pulmonary fibrosis|pulmonary arterial hypertension|pah|diabetic nephropathy|'
    r'chronic kidney disease|ckd|macular degeneration|psoriasis|psoriatic arthritis|'
    r'alopecia areata|atopic dermatitis|eczema|triple[- ]negative breast cancer|'
    r'colorectal cancer|pancreatic cancer|ovarian cancer|renal cell carcinoma|'
    r'hepatocellular carcinoma|acute myeloid leukemia|aml|chronic lymphocytic leukemia|'
    r'cll|diffuse large b[- ]cell lymphoma|dlbcl|multiple myeloma|myelofibrosis|'
    r'myasthenia gravis|systemic lupus erythematosus|lupus|ankylosing spondylitis|gout'
    r')\b'
)


def _extract_candidate_drugs(raw_query: str) -> list[str]:
    """Extract candidate drug/molecule entities from query text using lexicon, USAN/INN stems, and syntax."""
    import re
    candidates: list[str] = []
    seen_lower: set[str] = set()

    def _add(cand: str):
        c_clean = cand.strip(" ,.;:?!\"'()[]{}")
        c_lower = c_clean.lower()
        if not c_clean or len(c_clean) < 3 or c_lower in NON_DRUG_WORDS or c_lower in seen_lower:
            return
        if c_clean.isdigit():
            return
        seen_lower.add(c_lower)
        candidates.append(c_clean.capitalize())

    # 1. Direct match from expanded drug lexicon
    words = re.findall(r'[A-Za-z0-9\-]+', raw_query)
    for w in words:
        if w.lower() in COMMON_DRUG_LEXICON:
            _add(w)

    # 2. INN / USAN suffix match
    for w in words:
        w_lower = w.lower()
        if len(w_lower) >= 5 and w_lower not in NON_DRUG_WORDS:
            for suf in DRUG_SUFFIXES:
                if w_lower.endswith(suf) and len(w_lower) > len(suf) + 2:
                    _add(w)
                    break

    # 3. Syntactic frame patterns
    action_patterns = [
        r'(?:repurpos\w*(?:\s+potential)?\s+of|potential\s+of|evaluat\w*\s+of|evaluat\w*|effects?\s+of|role\s+of|efficacy\s+of|safety\s+of|trials?\s+of|use\s+of|investigat\w*\s+of|investigat\w*|can)\s+([A-Z][a-zA-Z0-9\-]+)',
        r'([A-Z][a-zA-Z0-9\-]+)\s+(?:for|in|against)\s+',
        r'\b(?:compare|versus|vs\.?)\s+([A-Z][a-zA-Z0-9\-]+)',
        r'\b([A-Z][a-zA-Z0-9\-]+)\s+(?:versus|vs\.?)\s+([A-Z][a-zA-Z0-9\-]+)',
    ]
    for pat in action_patterns:
        for m in re.finditer(pat, raw_query, re.IGNORECASE):
            for g in m.groups():
                if g:
                    _add(g)

    return candidates


def _extract_candidate_indication(raw_query: str, excluded_molecules: list[str]) -> str:
    """Extract candidate disease or target indication from query text."""
    import re
    excl = {m.lower() for m in excluded_molecules}

    # 1. Exact match against comprehensive disease lexicon
    dis_m = re.search(DISEASE_KEYWORD_REGEX, raw_query, re.IGNORECASE)
    if dis_m:
        matched = dis_m.group(1).strip()
        return matched.title() if matched.islower() else matched

    # 2. Preposition / Action verb phrase extraction
    ind_m = re.search(
        r'(?:repurposed\s+for|repurposing(?:\s+potential)?\s+(?:of\s+[A-Za-z0-9\-]+\s+)?for|'
        r'in\s+treating|in\s+the\s+treatment\s+of|treatment\s+of|treating|treat|for\s+managing|'
        r'for\s+the\s+management\s+of|management\s+of|for\s+the\s+prevention\s+of|prevention\s+of|'
        r'preventing|in\s+patients\s+with|in|for|against|on)\s+([A-Za-z0-9\s\'\-]+)',
        raw_query,
        re.IGNORECASE,
    )
    if ind_m:
        cand = ind_m.group(1).strip()
        cand = re.sub(
            r'^(?:treating|the\s+treatment\s+of|treatment\s+of|managing|the\s+management\s+of|management\s+of|preventing|the\s+prevention\s+of|prevention\s+of)\s+',
            '',
            cand,
            flags=re.IGNORECASE,
        ).strip()
        cand = re.sub(r'[\?\.\!;,]+$', '', cand).strip()
        words = cand.split()
        if cand and len(words) <= 6 and not any(w.lower() in excl or w.lower() in NON_DRUG_WORDS for w in words):
            return cand.title() if cand.islower() else cand

    return "Unspecified Indication"


class QueryUnderstandingAgent:
    """Agent 1: Parses and structures raw research queries with Molecule Grounding."""

    def __init__(self, gemini: GeminiService):
        self.gemini = gemini

    async def process(
        self,
        raw_query: str,
        conversation_history: list[ConversationMessage] | None = None,
        user_preferences: dict[str, Any] | None = None,
    ) -> StructuredQuery:
        start = time.time()
        logger.info("QUA processing query: %s", raw_query[:80])

        history_str = "None"
        if conversation_history:
            history_str = json.dumps(
                [m.model_dump() for m in conversation_history[-5:]], indent=2
            )

        prefs_str = json.dumps(user_preferences or {}, indent=2)

        prompt = QUA_SYSTEM_PROMPT.format(
            raw_query=raw_query,
            conversation_history=history_str,
            user_preferences=prefs_str,
        )

        try:
            result = await self.gemini.generate_json(
                system_prompt=prompt,
                user_prompt=raw_query,
                temperature=0.1,
            )

            query = self._parse_result(result, raw_query)
            query.processing_time_ms = int((time.time() - start) * 1000)

            logger.info(
                "QUA complete: molecule='%s' (identified=%s), intent=%s, entities=%d in %dms",
                query.grounding.primary_molecule,
                query.grounding.molecule_identified,
                query.grounding.user_intent.value,
                len(query.entities),
                query.processing_time_ms,
            )
            return query

        except Exception as e:
            logger.error("QUA processing failed: %s, using fallback grounding", e)
            return self._fallback_query(raw_query, start)

    def _parse_result(self, result: dict, raw_query: str) -> StructuredQuery:
        """Parse LLM JSON output into validated StructuredQuery contract."""
        g = result.get("grounding", {})

        # Parse intent
        intent_str = g.get("user_intent", result.get("intent", "drug_repurposing"))
        try:
            intent = IntentType(intent_str)
        except ValueError:
            intent = IntentType.DRUG_REPURPOSING

        # Grounding
        primary_molecule = g.get("primary_molecule", "").strip()
        molecule_identified = bool(g.get("molecule_identified", False))
        if primary_molecule and primary_molecule.lower() not in {"unspecified", "none", "unspecified molecule", ""}:
            molecule_identified = True
        else:
            primary_molecule = "Unspecified Molecule"
            molecule_identified = False

        if not molecule_identified:
            found_drugs = _extract_candidate_drugs(raw_query)
            if found_drugs:
                primary_molecule = found_drugs[0]
                molecule_identified = True

        target_ind = g.get("target_indication", "Unspecified Indication")
        if target_ind == raw_query or target_ind in ("Unspecified Indication", "None", ""):
            target_ind = _extract_candidate_indication(raw_query, [primary_molecule] if molecule_identified else [])

        grounding = MoleculeGrounding(
            primary_molecule=primary_molecule,
            molecule_identified=molecule_identified,
            target_indication=target_ind,
            patient_population=g.get("patient_population", "General Population"),
            therapy_area=g.get("therapy_area", "General Medicine"),
            geography=g.get("geography", "Global"),
            time_horizon=g.get("time_horizon", "5 Years"),
            user_intent=intent,
        )

        # Parse entities
        entities = []
        for e in result.get("entities", []):
            entities.append(ExtractedEntity(
                entity_text=e.get("entity_text", ""),
                entity_type=e.get("entity_type", ""),
                canonical_name=e.get("canonical_name", ""),
                mesh_id=e.get("mesh_id", ""),
                confidence=float(e.get("confidence", 0.0)),
            ))

        # Parse temporal filter
        tf = result.get("temporal_filter", {})
        temporal = TemporalFilter(
            from_year=int(tf.get("from_year", 2018)),
            to_year=int(tf.get("to_year", 2025)),
            recency_bias=bool(tf.get("recency_bias", True)),
        )

        # Generate pubmed query string if empty or unformatted
        pubmed_str = result.get("pubmed_query_string", "")
        has_indication = bool(grounding.target_indication and grounding.target_indication not in ("Unspecified Indication", "None", raw_query))
        if not pubmed_str:
            if molecule_identified and has_indication:
                pubmed_str = f'"{primary_molecule}"[TIAB] AND "{grounding.target_indication}"[TIAB]'
            elif molecule_identified:
                pubmed_str = f'"{primary_molecule}"[TIAB]'
            else:
                pubmed_str = raw_query

        # Generate CT params
        ct_params = result.get("clinicaltrials_params", {})
        if not ct_params.get("condition") and not ct_params.get("intervention"):
            ct_params = {
                "condition": grounding.target_indication if has_indication else "",
                "intervention": primary_molecule if molecule_identified else "",
            }

        # Parse comparison mode and entities
        comp_mode = bool(result.get("comparison_mode", False))
        comp_entities = [str(x).strip() for x in result.get("comparison_entities", []) if str(x).strip()]
        if not comp_entities and comp_mode:
            for e in entities:
                if e.entity_type.lower() == "drug" and e.canonical_name and e.canonical_name.lower() != primary_molecule.lower():
                    comp_entities.append(e.canonical_name)

        # Check raw query for comparison cues if LLM missed it
        if re.search(r'\b(compare|versus|vs\.?|head[- ]to[- ]head)\b', raw_query, re.IGNORECASE):
            comp_mode = True
            found_drugs = _extract_candidate_drugs(raw_query)
            for d in found_drugs:
                if d.lower() != primary_molecule.lower() and d not in comp_entities:
                    comp_entities.append(d)

        if comp_entities and not comp_mode:
            comp_mode = True
        if comp_mode and intent in (IntentType.DRUG_REPURPOSING, IntentType.EVIDENCE_RETRIEVAL):
            intent = IntentType.DRUG_COMPARISON
            grounding.user_intent = IntentType.DRUG_COMPARISON

        return StructuredQuery(
            grounding=grounding,
            entities=entities,
            expanded_terms=result.get("expanded_terms", {}),
            temporal_filter=temporal,
            comparison_mode=comp_mode,
            comparison_entities=comp_entities,
            pubmed_query_string=pubmed_str,
            clinicaltrials_params=ct_params,
            is_followup=bool(result.get("is_followup", False)),
            resolved_from_history=bool(result.get("resolved_from_history", False)),
        )

    def _fallback_query(self, raw_query: str, start: float) -> StructuredQuery:
        """Create fallback structured query when LLM call fails."""
        import re
        molecule = "Unspecified Molecule"
        identified = False
        indication = "Unspecified Indication"
        comp_mode = False
        comp_entities: list[str] = []

        # Candidate drug entity search using lexicon, INN/USAN stems, and syntax
        found_drugs = _extract_candidate_drugs(raw_query)
        if found_drugs:
            molecule = found_drugs[0]
            identified = True

            if len(found_drugs) > 1:
                comp_entities = found_drugs[1:]
                comp_mode = True

        # Check explicit comparison wording
        if not comp_mode and re.search(r'\b(compare|versus|vs\.?|head[- ]to[- ]head)\b', raw_query, re.IGNORECASE):
            comp_mode = True

        # Candidate indication extraction
        indication = _extract_candidate_indication(raw_query, found_drugs if found_drugs else [molecule])

        has_indication = (indication != "Unspecified Indication" and indication.strip() != "")

        # Infer intent
        q_lower = raw_query.lower()
        if comp_mode or "compare" in q_lower or " vs " in q_lower or "versus" in q_lower:
            intent = IntentType.DRUG_COMPARISON
        elif "mechanism" in q_lower or "interaction" in q_lower or "pathway" in q_lower or "pharmacology" in q_lower:
            intent = IntentType.DRUG_INTERACTION
        elif "contradict" in q_lower or "conflict" in q_lower or "safety" in q_lower or "adverse" in q_lower or "side effect" in q_lower or "toxic" in q_lower:
            intent = IntentType.CONTRADICTION_CHECK
        elif "clinical trial" in q_lower or "trials" in q_lower:
            intent = IntentType.CLINICAL_TRIAL
        elif "everything" in q_lower or "overview" in q_lower or "all about" in q_lower:
            intent = IntentType.GENERAL_SUMMARY
        elif identified and has_indication:
            intent = IntentType.DRUG_REPURPOSING
        else:
            intent = IntentType.EVIDENCE_RETRIEVAL

        if identified and has_indication:
            pubmed_str = f'"{molecule}"[TIAB] AND "{indication}"[TIAB]'
            ct_condition = indication
        elif identified:
            pubmed_str = f'"{molecule}"[TIAB]'
            ct_condition = ""
        else:
            pubmed_str = raw_query
            ct_condition = indication if has_indication else ""

        extracted_entities = []
        if identified:
            extracted_entities.append(ExtractedEntity(entity_text=molecule, entity_type="Drug", canonical_name=molecule))
        for ce in comp_entities:
            extracted_entities.append(ExtractedEntity(entity_text=ce, entity_type="Drug", canonical_name=ce))
        if has_indication:
            extracted_entities.append(ExtractedEntity(entity_text=indication, entity_type="Disease", canonical_name=indication))

        return StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule=molecule,
                molecule_identified=identified,
                target_indication=indication,
                user_intent=intent,
            ),
            entities=extracted_entities,
            comparison_mode=comp_mode,
            comparison_entities=comp_entities,
            pubmed_query_string=pubmed_str,
            clinicaltrials_params={"condition": ct_condition, "intervention": molecule if identified else ""},
            processing_time_ms=int((time.time() - start) * 1000),
        )
