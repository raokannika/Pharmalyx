"""
Consolidated API endpoints for Flutter frontend and external client integration (/api/v1/query and /api/v1/health).
Executes the full 6-agent Pharmalyx pipeline: QUA -> RA -> ERA -> CDA -> SA -> RGA.
"""

import logging
import time
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.cda.agent import detect_contradictions
from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.agents.ra.agent import retrieve_evidence
from app.agents.rga.agent import generate_response
from app.agents.sa.agent import synthesize_research

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["v1 Pipeline API"])


class UserPreferences(BaseModel):
    verbosity: Optional[str] = "standard"
    temporal_preference: Optional[str] = "recent"
    study_type_preference: Optional[List[str]] = Field(default_factory=lambda: ["all"])


class ConsolidatedQueryRequest(BaseModel):
    raw_query: Optional[str] = Field(None, description="Raw query string from Flutter frontend")
    query: Optional[str] = Field(None, description="Alternative raw query string parameter")
    session_id: Optional[str] = Field(default="", description="Optional conversation session ID")
    conversation_history: Optional[List[Dict[str, str]]] = Field(default_factory=list)
    user_preferences: Optional[UserPreferences] = None

    def get_query_string(self) -> str:
        q = self.raw_query or self.query
        if not q or not q.strip():
            raise ValueError("query string must not be empty or blank")
        return q.strip()


@router.get("/health")
def api_v1_health():
    """Health check endpoint for Flutter frontend."""
    return {"status": "healthy", "service": "Pharmalyx Backend", "pipeline_status": "ready"}


@router.post("/query", status_code=status.HTTP_200_OK)
def process_consolidated_query(payload: ConsolidatedQueryRequest) -> Dict[str, Any]:
    """Execute the 6-agent pipeline and return a payload compatible with both Python & Flutter Dart clients."""
    start_time = time.time()
    logger.info("POST /api/v1/query endpoint invoked")

    try:
        raw_q = payload.get_query_string()

        # Step 1: QUA — Query Understanding Agent
        structured_query = understand_query(raw_q)

        # Step 2: RA — Retrieval Agent
        evidence_set = retrieve_evidence(structured_query)

        # Step 3: ERA — Evidence Ranking Agent
        ranking_result = rank_evidence(evidence_set, query_keywords=structured_query.extracted_keywords)

        # Step 4: CDA — Contradiction Detection Agent
        contradiction_result = detect_contradictions(ranking_result)

        # Step 5: SA — Summarisation Agent
        synthesis_result = synthesize_research(
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )

        # Step 6: RGA — Response Generation Agent
        response_result = generate_response(
            synthesis=synthesis_result,
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )

        proc_time_ms = int((time.time() - start_time) * 1000)

        # Build evidence cards formatted for Flutter PharmalyxEvidenceCard model
        flutter_evidence_cards = []
        for card in response_result.evidence_cards:
            ident = card.get("identifier", "")
            flutter_evidence_cards.append({
                "doc_id": ident,
                "title": card.get("title", ""),
                "authors_short": card.get("study_type", "Unspecified"),
                "journal": card.get("source", "PUBMED"),
                "year": int(card.get("publication_date", "2024")[:4]) if len(card.get("publication_date", "")) >= 4 and card.get("publication_date", "")[:4].isdigit() else 2024,
                "pmid": ident if "PMID" in ident else None,
                "doi": None,
                "url": card.get("url", ""),
                "abstract_excerpt": card.get("abstract_content") or card.get("title", ""),
                "study_type": card.get("study_type", "Observational"),
                "eqs_score": card.get("eqs", 0.0),
                "eqs_components": {
                    "semantic_similarity": card.get("score_components", {}).get("semantic_similarity", 0.0),
                    "journal_impact": card.get("score_components", {}).get("impact_factor", 0.0),
                    "recency": card.get("score_components", {}).get("recency_score", 0.0),
                    "citation_impact": card.get("score_components", {}).get("citation_score", 0.0),
                    "study_quality": card.get("score_components", {}).get("study_type_score", 0.0),
                },
                "source": card.get("source", "PUBMED"),
                "relevance_category": card.get("relevance_category", "DIRECT TARGET-INDICATION EVIDENCE"),
                "has_contradiction": contradiction_result.high_risk_flag,
                "contradiction_badge": "Contradiction Alert" if contradiction_result.high_risk_flag else None,
            })

        # Build contradiction alerts formatted for Flutter PharmalyxContradictionAlert model
        flutter_contradiction_alerts = []
        for alert in contradiction_result.contradictions:
            rel = alert.nli_relationship.value if hasattr(alert.nli_relationship, "value") else str(alert.nli_relationship)
            # Authoritative CDA condition: only include pairs whose semantic relationship is CONTRADICTION and have non-blank claims
            if rel.upper() == "CONTRADICTION" and alert.claim_1.strip() and alert.claim_2.strip():
                flutter_contradiction_alerts.append({
                    "alert_id": alert.contradiction_id,
                    "severity": "high" if alert.alert_status or contradiction_result.high_risk_flag else "medium",
                    "entity": structured_query.molecules[0].name if structured_query.molecules else "Target Molecule",
                    "headline": f"Claim Pair Relationship: {rel}",
                    "claim_1_excerpt": alert.claim_1,
                    "claim_1_source": alert.claim_1[:30],
                    "claim_2_excerpt": alert.claim_2,
                    "claim_2_source": alert.claim_2[:30],
                    "contra_score": alert.contra_score,
                    "explanation": f"NLI Relationship: {rel}, Topic Overlap: {alert.topic_overlap:.2f}, ContraScore: {alert.contra_score:.2f}",
                })

        # Key findings list
        key_findings = [
            {
                "finding": synthesis_result.clinical_evidence,
                "citation": response_result.citations[0].identifier if response_result.citations else "N/A",
                "pmid": response_result.citations[0].identifier if response_result.citations else None,
                "evidence_level": response_result.strategic_decision,
            }
        ]

        # Recommended readings list
        recommended_readings = [
            {
                "title": c.title,
                "citation": c.identifier,
                "pmid": c.identifier if "PMID" in c.identifier else None,
                "justification": f"Source: {c.source_type.value}",
            }
            for c in response_result.citations
        ]

        # Construct full unified response map satisfying both backend & Flutter schemas
        response_dict = {
            # Top-level ResearchResponse fields
            "response_id": response_result.response_id,
            "query_id": response_result.query_id,
            "final_answer": response_result.final_answer,
            "structured_synthesis": response_result.structured_synthesis.model_dump(),
            "evidence_summary": [e.model_dump() for e in response_result.evidence_summary],
            "contradiction_alerts": [c.model_dump() for c in response_result.contradiction_alerts],
            "citations": [c.model_dump() for c in response_result.citations],
            "evidence_cards": flutter_evidence_cards,
            "suggested_followups": response_result.suggested_followups,
            "strategic_decision": response_result.strategic_decision,
            "validation_result": response_result.validation_result.model_dump() if response_result.validation_result else None,
            "export_metadata": response_result.export_metadata,

            # Additional Flutter PharmalyxQueryResponse compatibility fields
            "primary_molecule": structured_query.molecules[0].name if structured_query.molecules else "Target Molecule",
            "target_indication": structured_query.target_indication if structured_query.target_indication else "Target Indication",
            "molecule_identified": bool(structured_query.molecules),
            "response_text": response_result.final_answer,
            "intent_label": structured_query.intent,
            "entity_labels": [m.name for m in structured_query.molecules] + ([structured_query.target_indication] if structured_query.target_indication else []),
            "follow_up_suggestions": response_result.suggested_followups,
            "evidence_strength": synthesis_result.evidence_strength.split()[0] if synthesis_result.evidence_strength else "Moderate",
            "evidence_strength_rationale": synthesis_result.evidence_strength,
            "main_summary": synthesis_result.executive_summary,
            "key_findings": key_findings,
            "study_populations": synthesis_result.target_indication_analysis,
            "methodological_limitations": synthesis_result.contradictions_summary,
            "recommended_readings": recommended_readings,
            "total_sources_retrieved": evidence_set.total_retrieved,
            "sources_analysed": len(ranking_result.ranked_items),
            "processing_time_ms": proc_time_ms,
            "session_id": payload.session_id or response_result.query_id,
            "bibtex": response_result.export_metadata.get("bibtex", "") if response_result.export_metadata else "",
        }

        return response_dict

    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /api/v1/query: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error in /api/v1/query: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during research query processing: {str(e)}",
        )
