"""
Consolidated API endpoints for Flutter frontend and external client integration.
Provides:
- POST /api/v1/query — Executes the 6-agent Pharmalyx pipeline with SQLite session persistence and caching.
- GET /api/v1/health — Health check.
- POST /api/v1/sessions — Create new session.
- GET /api/v1/sessions — List recent sessions.
- GET /api/v1/sessions/{session_id} — Retrieve session details, query history, and latest investigation.
- DELETE /api/v1/sessions/{session_id} — Delete session and cascading records.
- GET /api/v1/sessions/{session_id}/investigations — Retrieve investigation history for a session.
- GET /api/v1/investigations/{result_id} — Retrieve specific investigation result.
- GET /api/v1/sessions/{session_id}/reports — Retrieve generated reports for a session.
- GET /api/v1/reports — List all reports.
"""

from __future__ import annotations

import logging
import time
import uuid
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
from services.session_service import SessionService
from services.cache_service import CacheService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["v1 Pipeline API"])

_session_service = SessionService()
_cache_service = CacheService()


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


class CreateSessionRequest(BaseModel):
    session_id: Optional[str] = None
    title: Optional[str] = None
    user_preferences: Optional[UserPreferences] = None
    metadata: Optional[Dict[str, Any]] = None


@router.get("/health")
def api_v1_health():
    """Health check endpoint for Flutter frontend."""
    from config import settings
    return {
        "status": "healthy",
        "service": "Pharmalyx Backend",
        "pipeline_status": "ready",
        "version": "1.0.0",
        "providers": {
            "use_gemini": settings.USE_GEMINI,
            "use_groq": settings.USE_GROQ,
            "has_gemini_key": bool(settings.GEMINI_API_KEY),
            "has_groq_key": bool(settings.GROQ_API_KEY),
            "has_pubmed_key": bool(settings.PUBMED_API_KEY),
            "has_drugbank_key": bool(settings.DRUGBANK_API_KEY),
        },
    }


# =============================================================================
# PIPELINE EXECUTION (WITH PERSISTENCE & CACHING)
# =============================================================================

@router.post("/query", status_code=status.HTTP_200_OK)
async def process_consolidated_query(payload: ConsolidatedQueryRequest) -> Dict[str, Any]:
    """Execute the 6-agent pipeline with SQLite session persistence and response caching."""
    start_time = time.time()

    try:
        raw_q = payload.get_query_string()

        # Step 0: Resolve or create session
        sid = payload.session_id.strip() if payload.session_id and payload.session_id.strip() else str(uuid.uuid4())
        logger.info("POST /api/v1/query endpoint invoked (session_id=%s): %s", sid, raw_q[:80])

        session_ctx = await _session_service.get_session(sid)
        if session_ctx is None:
            await _session_service.create_session(
                session_id=sid,
                title=raw_q.strip(),
                user_preferences=payload.user_preferences.model_dump() if payload.user_preferences else {},
            )

        # Step 0.5: Check Cache
        pref_dict = payload.user_preferences.model_dump() if payload.user_preferences else {}
        cache_key = _cache_service.generate_query_cache_key(raw_q, pref_dict)
        cached_payload = await _cache_service.get(cache_key)

        if cached_payload and isinstance(cached_payload, dict):
            logger.info("Serving query from cache (key=%s)", cache_key)
            query_id = str(uuid.uuid4())
            result_id = str(uuid.uuid4())

            # Adapt cached payload for current session
            cached_res = dict(cached_payload)
            cached_res["session_id"] = sid
            cached_res["query_id"] = query_id
            cached_res["response_id"] = result_id
            cached_res["cached"] = True
            cached_res["processing_time_ms"] = int((time.time() - start_time) * 1000)

            # Persist query and result
            await _session_service.save_query(
                query_id=query_id,
                session_id=sid,
                raw_query=raw_q,
                structured_query={"cached": True},
                status="completed",
            )
            await _session_service.save_investigation_result(
                result_id=result_id,
                query_id=query_id,
                session_id=sid,
                response_payload=cached_res,
                generation_mode=cached_res.get("generation_mode", "deterministic_fallback"),
                model_name=cached_res.get("llm_model"),
            )
            await _session_service.add_message(sid, "user", raw_q)
            await _session_service.add_message(sid, "assistant", cached_res.get("response_text", ""))

            return cached_res

        # Record query as processing
        query_id = str(uuid.uuid4())
        await _session_service.save_query(
            query_id=query_id,
            session_id=sid,
            raw_query=raw_q,
            status="processing",
        )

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

        primary_mol = structured_query.molecules[0].name if structured_query.molecules else "Target Molecule"
        target_ind = structured_query.target_indication if structured_query.target_indication else "Target Indication"

        # Construct full unified response map satisfying backend & Flutter schemas
        response_dict = {
            # Top-level ResearchResponse fields
            "response_id": response_result.response_id,
            "query_id": query_id,
            "final_answer": response_result.final_answer,
            "structured_synthesis": response_result.structured_synthesis.model_dump(),
            "evidence_summary": [e.model_dump() for e in response_result.evidence_summary],
            "contradiction_alerts": [c.model_dump() for c in response_result.contradiction_alerts],
            "citations": [c.model_dump() for c in response_result.citations],
            "evidence_cards": flutter_evidence_cards,
            "suggested_followups": response_result.suggested_followups,
            "strategic_decision": response_result.strategic_decision,
            "generation_mode": getattr(response_result, "generation_mode", "deterministic_fallback"),
            "llm_model": getattr(response_result, "llm_model", None),
            "validation_result": response_result.validation_result.model_dump() if response_result.validation_result else None,
            "export_metadata": response_result.export_metadata,

            # Additional Flutter PharmalyxQueryResponse compatibility fields
            "primary_molecule": primary_mol,
            "target_indication": target_ind,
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
            "session_id": sid,
            "bibtex": response_result.export_metadata.get("bibtex", "") if response_result.export_metadata else "",
            "cached": False,
        }

        # Step 7: Persist investigation result and update session/query records
        try:
            await _session_service.save_query(
                query_id=query_id,
                session_id=sid,
                raw_query=raw_q,
                structured_query=structured_query.model_dump() if hasattr(structured_query, "model_dump") else {},
                status="completed",
            )
            await _session_service.save_investigation_result(
                result_id=response_result.response_id,
                query_id=query_id,
                session_id=sid,
                response_payload=response_dict,
                generation_mode=response_dict.get("generation_mode", "deterministic_fallback"),
                model_name=response_dict.get("llm_model"),
            )
            await _session_service.update_session(
                session_id=sid,
                title=f"{primary_mol} in {target_ind}",
                status="completed",
            )
            await _session_service.add_message(sid, "user", raw_q)
            await _session_service.add_message(sid, "assistant", response_result.final_answer)

            # Step 8: Cache valid response
            await _cache_service.set(cache_key, "query", response_dict, ttl_hours=24)
        except Exception as db_err:
            logger.error("Failed to persist investigation session: %s", db_err, exc_info=True)

        return response_dict

    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /api/v1/query: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error in /api/v1/query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during research query processing: {str(e)}",
        )


# =============================================================================
# SESSION MANAGEMENT ENDPOINTS
# =============================================================================

@router.post("/sessions", status_code=status.HTTP_200_OK)
async def create_session_endpoint(payload: Optional[CreateSessionRequest] = None) -> Dict[str, Any]:
    """Create a new research session."""
    sid = payload.session_id if payload else None
    title = payload.title if payload else None
    prefs = payload.user_preferences.model_dump() if payload and payload.user_preferences else {}
    meta = payload.metadata if payload else {}

    ctx = await _session_service.create_session(
        session_id=sid,
        title=title,
        user_preferences=prefs,
        metadata=meta,
    )
    return ctx.model_dump()


@router.get("/sessions", status_code=status.HTTP_200_OK)
async def list_sessions_endpoint(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """List recent research sessions."""
    return await _session_service.list_sessions(limit=limit, offset=offset)


@router.get("/sessions/{session_id}", status_code=status.HTTP_200_OK)
async def get_session_endpoint(session_id: str) -> Dict[str, Any]:
    """Retrieve session details including query history and latest investigation result."""
    detail = await _session_service.get_session_detail(session_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Session '{session_id}' not found.")
    return detail


@router.delete("/sessions/{session_id}", status_code=status.HTTP_200_OK)
async def delete_session_endpoint(session_id: str) -> Dict[str, Any]:
    """Delete a research session and its associated data."""
    success = await _session_service.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Session '{session_id}' not found.")
    return {"message": f"Session '{session_id}' deleted successfully", "deleted": True}


@router.get("/sessions/{session_id}/investigations", status_code=status.HTTP_200_OK)
async def get_session_investigations_endpoint(session_id: str) -> List[Dict[str, Any]]:
    """Retrieve all investigation results for a session."""
    return await _session_service.get_investigation_history(session_id)


@router.get("/investigations/{result_id}", status_code=status.HTTP_200_OK)
async def get_investigation_result_endpoint(result_id: str) -> Dict[str, Any]:
    """Retrieve a specific stored investigation result."""
    result = await _session_service.get_investigation_result(result_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Investigation result '{result_id}' not found.")
    return result


@router.get("/sessions/{session_id}/reports", status_code=status.HTTP_200_OK)
async def get_session_reports_endpoint(session_id: str) -> List[Dict[str, Any]]:
    """Retrieve all generated reports for a session."""
    return await _session_service.list_reports(session_id=session_id)


@router.get("/reports", status_code=status.HTTP_200_OK)
async def list_all_reports_endpoint() -> List[Dict[str, Any]]:
    """List all generated reports across all sessions."""
    return await _session_service.list_reports()
