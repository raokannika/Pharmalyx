"""
Agent 1: Query Understanding Agent (QUA).

Transforms raw natural language pharmaceutical queries into structured
query objects with strict Molecule Grounding and intent classification.
"""

from __future__ import annotations

import json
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

        import re
        if not molecule_identified:
            found_drugs = re.findall(
                r'\b(Metformin|Montelukast|Propranolol|Semaglutide|Tirzepatide|Pembrolizumab|Donepezil|Aspirin|Cannabidiol|Atorvastatin|Losartan)\b',
                raw_query,
                re.IGNORECASE
            )
            if found_drugs:
                primary_molecule = found_drugs[0].capitalize()
                molecule_identified = True

        target_ind = g.get("target_indication", "Unspecified Indication")
        if target_ind == raw_query or target_ind in ("Unspecified Indication", "None", ""):
            dis_m = re.search(
                r'\b(non-alcoholic fatty liver disease|fatty liver disease|fatty liver|nafld|nash|asthma|copd|bronchitis|alzheimer\'?s(?:\s+disease)?|parkinson\'?s(?:\s+disease)?|type 2 diabetes|diabetes mellitus|diabetes|hypertension|multiple sclerosis|rheumatoid arthritis|breast cancer|lung cancer|prostate cancer|melanoma|glioblastoma|covid-19|sars-cov-2|depression|schizophrenia|atherosclerosis|hyperlipidemia|heart failure|stroke|epilepsy|obesity|dementia|cardiovascular risk reduction|cardiovascular risk)\b',
                raw_query,
                re.IGNORECASE
            )
            if dis_m:
                matched_dis = dis_m.group(1).strip()
                target_ind = matched_dis.title() if matched_dis.islower() else matched_dis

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
        import re
        if re.search(r'\b(compare|versus|vs\.?|head[- ]to[- ]head)\b', raw_query, re.IGNORECASE):
            comp_mode = True
            found_drugs = re.findall(
                r'\b(Metformin|Montelukast|Propranolol|Semaglutide|Tirzepatide|Pembrolizumab|Donepezil|Aspirin|Cannabidiol|Atorvastatin|Losartan)\b',
                raw_query,
                re.IGNORECASE
            )
            for d in found_drugs:
                c = d.capitalize()
                if c.lower() != primary_molecule.lower() and c not in comp_entities:
                    comp_entities.append(c)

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

        # Heuristic drug name search
        found_drugs = re.findall(
            r'\b(Metformin|Montelukast|Propranolol|Semaglutide|Tirzepatide|Pembrolizumab|Donepezil|Aspirin|Cannabidiol|Atorvastatin|Losartan)\b',
            raw_query,
            re.IGNORECASE
        )
        if found_drugs:
            # Deduplicate preserving order
            unique_drugs = []
            for d in found_drugs:
                c = d.capitalize()
                if c not in unique_drugs:
                    unique_drugs.append(c)

            molecule = unique_drugs[0]
            identified = True

            if len(unique_drugs) > 1:
                comp_entities = unique_drugs[1:]
                comp_mode = True

        # Check explicit comparison wording
        if not comp_mode and re.search(r'\b(compare|versus|vs\.?|head[- ]to[- ]head)\b', raw_query, re.IGNORECASE):
            comp_mode = True

        # Heuristic indication extraction
        # 1. Direct disease keyword check
        dis_m = re.search(r'\b(non-alcoholic fatty liver disease|fatty liver disease|fatty liver|nafld|nash|asthma|copd|bronchitis|alzheimer\'?s(?:\s+disease)?|parkinson\'?s(?:\s+disease)?|type 2 diabetes|diabetes mellitus|diabetes|hypertension|multiple sclerosis|rheumatoid arthritis|breast cancer|lung cancer|prostate cancer|melanoma|glioblastoma|covid-19|sars-cov-2|depression|schizophrenia|atherosclerosis|hyperlipidemia|heart failure|stroke|epilepsy|obesity|dementia|cardiovascular risk reduction|cardiovascular risk)\b', raw_query, re.IGNORECASE)
        if dis_m:
            matched_dis = dis_m.group(1).strip()
            indication = matched_dis.title() if matched_dis.islower() else matched_dis
        else:
            # 2. Preposition / Action verb phrase extraction
            ind_m = re.search(r'(?:repurposed\s+for|repurposing(?:\s+potential)?\s+(?:of\s+[A-Za-z0-9\-]+\s+)?for|in\s+treating|in\s+the\s+treatment\s+of|treatment\s+of|treating|treat|for\s+managing|for\s+the\s+management\s+of|management\s+of|for\s+the\s+prevention\s+of|prevention\s+of|preventing|in\s+patients\s+with|in|for|against|on)\s+([A-Za-z0-9\s\'\-]+)', raw_query, re.IGNORECASE)
            if ind_m:
                cand = ind_m.group(1).strip()
                cand = re.sub(r'^(?:treating|the\s+treatment\s+of|treatment\s+of|managing|the\s+management\s+of|management\s+of|preventing|the\s+prevention\s+of|prevention\s+of)\s+', '', cand, flags=re.IGNORECASE).strip()
                cand = re.sub(r'[\?\.\!;,]+$', '', cand).strip()
                words = cand.split()
                if cand and len(words) <= 5 and not any(w.lower() == molecule.lower() for w in words):
                    indication = cand.title() if cand.islower() else cand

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
