"""
Pharmalyx — API Routes.

FastAPI endpoints for:
- POST /api/v1/query — execute 6-agent research pipeline with caching and SQLite session persistence
- POST /api/v1/sessions — create new session
- GET /api/v1/sessions/{session_id} — get session history & detail
- GET /api/v1/sessions — list recent sessions
- DELETE /api/v1/sessions/{session_id} — delete session
- GET /api/v1/sessions/{session_id}/investigations — get session investigations
- GET /api/v1/investigations/{result_id} — get specific investigation result
- GET /api/v1/sessions/{session_id}/reports — get session reports
- GET /api/v1/reports — list all reports
- GET /api/v1/health — health check
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Depends, status

from models.schemas import (
    QueryRequest, QueryResponse, SessionContext, ConversationMessage,
)
from services.gemini_service import GeminiService
from services.session_service import SessionService
from services.cache_service import CacheService
from orchestrator.pipeline import AgentPipeline

logger = logging.getLogger("pharmalyx.routes")

router = APIRouter(prefix="/api/v1", tags=["Research Intelligence"])

# Global service instances (initialized at app startup)
gemini_service: GeminiService | None = None
session_service: SessionService | None = None
cache_service: CacheService | None = None
pipeline: AgentPipeline | None = None


def get_services():
    """Dependency provider for pipeline services."""
    global gemini_service, session_service, cache_service, pipeline
    if gemini_service is None:
        gemini_service = GeminiService()
        session_service = SessionService()
        cache_service = CacheService()
        pipeline = AgentPipeline(gemini_service)
    return pipeline, session_service, cache_service


@router.post("/query", response_model=QueryResponse)
async def execute_query(
    request: QueryRequest,
    services=Depends(get_services),
):
    """
    Execute a natural language pharmaceutical research query
    through the 6-agent pipeline with SQLite session persistence and response caching.
    """
    pipe, sessions, cache = services

    if not request.raw_query.strip():
        raise HTTPException(status_code=400, detail="Query text cannot be empty.")

    # 1. Sanitize & resolve session ID upfront
    sid = request.session_id.strip() if request.session_id and request.session_id.strip() else str(uuid.uuid4())
    request.session_id = sid

    logger.info("Received query request (session_id=%s): %s", sid, request.raw_query[:80])

    # Fetch or create session context
    session = await sessions.get_session(sid)
    if session is None:
        session = await sessions.create_session(
            session_id=sid,
            title=request.raw_query.strip(),
            user_preferences=request.user_preferences,
        )

    # Attach conversation history if not provided in request
    if not request.conversation_history and session.conversation_history:
        request.conversation_history = session.conversation_history

    # 2. Check query cache
    pref_dict = request.user_preferences.model_dump()
    cache_key = cache.generate_query_cache_key(request.raw_query, pref_dict)

    if getattr(request, "bypass_cache", False):
        logger.info("Bypassing cache on explicit request: %s", cache_key)
        await cache.delete(cache_key)
        cached_data = None
    else:
        cached_data = await cache.get(cache_key)

    if cached_data and isinstance(cached_data, dict):
        # Self-healing cache integrity check:
        # If cached payload contains obsolete hardcoded strings from legacy versions
        # (e.g. "pediatric surveillance and head-to-head"), invalidate stale entry immediately.
        resp_text = cached_data.get("response_text", "")
        if "pediatric surveillance and head-to-head" in resp_text:
            logger.warning("Invalidating stale cache entry containing legacy boilerplate: %s", cache_key)
            await cache.delete(cache_key)
            cached_data = None
        else:
            logger.info("Serving query response from cache: %s", cache_key)
            cached_data["session_id"] = sid
            response = QueryResponse(**cached_data)
            query_id = str(uuid.uuid4())
            result_id = str(uuid.uuid4())

            await sessions.save_query(
                query_id=query_id,
                session_id=sid,
                raw_query=request.raw_query,
                structured_query={"cached": True},
                status="completed",
            )
            await sessions.save_investigation_result(
                result_id=result_id,
                query_id=query_id,
                session_id=sid,
                response_payload=cached_data,
                generation_mode=cached_data.get("generation_mode", "deterministic_fallback"),
                model_name=cached_data.get("llm_model"),
            )
            await sessions.add_message(sid, "user", request.raw_query)
            await sessions.add_message(sid, "assistant", response.response_text)
            return response

    # 3. Execute 6-agent pipeline
    try:
        response = await pipe.run(request)
        response.session_id = sid
    except Exception as e:
        logger.error("Pipeline execution error: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Research intelligence pipeline failed: {str(e)}",
        )

    # 4. Save turn to session history & SQLite
    query_id = str(uuid.uuid4())
    result_id = str(uuid.uuid4())
    resp_dict = response.model_dump()

    await sessions.save_query(
        query_id=query_id,
        session_id=sid,
        raw_query=request.raw_query,
        structured_query=resp_dict.get("structured_synthesis"),
        status="completed",
    )
    await sessions.save_investigation_result(
        result_id=result_id,
        query_id=query_id,
        session_id=sid,
        response_payload=resp_dict,
        generation_mode=resp_dict.get("generation_mode", "deterministic_fallback"),
        model_name=resp_dict.get("llm_model"),
    )
    await sessions.add_message(sid, "user", request.raw_query)
    await sessions.add_message(sid, "assistant", response.response_text)

    # 5. Cache result
    await cache.set(cache_key, "query", resp_dict, ttl_hours=24)

    return response


@router.post("/sessions", response_model=SessionContext)
async def create_session(
    session_id: str | None = None,
    services=Depends(get_services),
):
    """Create a new research session."""
    _, sessions, _ = services
    return await sessions.create_session(session_id)


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    services=Depends(get_services),
):
    """Retrieve an existing research session by ID with query history and latest results."""
    _, sessions, _ = services
    session = await sessions.get_session_detail(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


@router.get("/sessions")
async def list_sessions(
    limit: int = 50,
    offset: int = 0,
    services=Depends(get_services),
):
    """List recent research sessions."""
    _, sessions, _ = services
    return await sessions.list_sessions(limit=limit, offset=offset)


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    services=Depends(get_services),
):
    """Delete a research session and its associated data."""
    _, sessions, _ = services
    success = await sessions.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return {"message": f"Session '{session_id}' deleted successfully", "deleted": True}


@router.get("/sessions/{session_id}/investigations")
async def get_session_investigations(
    session_id: str,
    services=Depends(get_services),
):
    """Retrieve all investigation results for a session."""
    _, sessions, _ = services
    return await sessions.get_investigation_history(session_id)


@router.get("/investigations/{result_id}")
async def get_investigation_result(
    result_id: str,
    services=Depends(get_services),
):
    """Retrieve a specific investigation result."""
    _, sessions, _ = services
    result = await sessions.get_investigation_result(result_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Investigation result '{result_id}' not found.")
    return result


@router.get("/sessions/{session_id}/reports")
async def get_session_reports(
    session_id: str,
    services=Depends(get_services),
):
    """Retrieve generated reports for a session."""
    _, sessions, _ = services
    return await sessions.list_reports(session_id=session_id)


@router.get("/reports")
async def list_all_reports(
    services=Depends(get_services),
):
    """List all generated reports."""
    _, sessions, _ = services
    return await sessions.list_reports()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    from config import settings
    return {
        "status": "healthy",
        "service": "Pharmalyx Backend API",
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
