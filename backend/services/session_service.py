"""
Pharmalyx — Session & Persistence Service.

SQLite-backed research session, query history, investigation results, and report management.
Integrates ResearchRepository with Pydantic models and API layers.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any, Dict, List, Optional

from config import settings
from database.connection import init_database, get_db_path
from database.repository import ResearchRepository
from models.schemas import SessionContext, ConversationMessage, UserPreferences

logger = logging.getLogger("pharmalyx.session")


class SessionService:
    """Manages research sessions and investigation persistence with SQLite."""

    def __init__(self, db_path: Optional[str] = None):
        self._custom_db_path = db_path

    @property
    def _db_path(self) -> str:
        return get_db_path(self._custom_db_path)

    @property
    def _repo(self) -> ResearchRepository:
        return ResearchRepository(self._db_path)

    async def init_db(self) -> None:
        """Create tables if they do not exist."""
        await init_database(self._db_path)

    # -------------------------------------------------------------------------
    # Session Operations
    # -------------------------------------------------------------------------

    async def create_session(
        self,
        session_id: Optional[str] = None,
        title: Optional[str] = None,
        user_preferences: Optional[UserPreferences | Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> SessionContext:
        """Create a new research session."""
        await self.init_db()
        prefs_dict = (
            user_preferences.model_dump()
            if isinstance(user_preferences, UserPreferences)
            else (user_preferences or {})
        )

        res = await self._repo.create_session(
            session_id=session_id,
            title=title,
            user_preferences=prefs_dict,
            metadata=metadata,
        )

        return SessionContext(
            session_id=res["session_id"],
            conversation_history=[],
            user_preferences=UserPreferences(**res["user_preferences"]),
            created_at=res["created_at"],
            updated_at=res["updated_at"],
        )

    async def get_session(self, session_id: str) -> Optional[SessionContext]:
        """Retrieve an existing session as SessionContext."""
        await self.init_db()
        data = await self._repo.get_session(session_id)
        if not data:
            return None

        return SessionContext(
            session_id=data["session_id"],
            conversation_history=[
                ConversationMessage(**m) if isinstance(m, dict) else m
                for m in data.get("conversation_history", [])
            ],
            user_preferences=UserPreferences(**data.get("user_preferences", {})),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    async def get_session_detail(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve complete session detail including queries and latest investigation result."""
        await self.init_db()
        return await self._repo.get_session(session_id)

    async def list_sessions(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List recent research sessions."""
        await self.init_db()
        return await self._repo.list_sessions(limit=limit, offset=offset)

    async def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        status: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Update session attributes."""
        await self.init_db()
        return await self._repo.update_session(
            session_id=session_id,
            title=title,
            status=status,
            conversation_history=conversation_history,
            metadata=metadata,
        )

    async def delete_session(self, session_id: str) -> bool:
        """Delete session and cascading records."""
        await self.init_db()
        return await self._repo.delete_session(session_id)

    async def add_message(
        self, session_id: str, role: str, content: str
    ) -> SessionContext:
        """Add a conversation message to session history. Creates session if needed."""
        await self.init_db()
        sid = session_id.strip() if session_id and session_id.strip() else str(uuid.uuid4())
        session = await self.get_session(sid)
        if session is None:
            session = await self.create_session(sid)

        from datetime import datetime, timezone
        now_str = datetime.now(timezone.utc).isoformat()
        msg = ConversationMessage(
            role=role,
            content=content,
            timestamp=now_str,
        )
        session.conversation_history.append(msg)

        # Keep last 20 messages for context
        if len(session.conversation_history) > 20:
            session.conversation_history = session.conversation_history[-20:]

        history_dicts = [m.model_dump() for m in session.conversation_history]
        await self._repo.update_session(
            session_id=sid,
            conversation_history=history_dicts,
        )

        session.updated_at = now_str
        return session

    # -------------------------------------------------------------------------
    # Query & Investigation Persistence
    # -------------------------------------------------------------------------

    async def save_query(
        self,
        query_id: str,
        session_id: str,
        raw_query: str,
        structured_query: Optional[Dict[str, Any]] = None,
        status: str = "completed",
    ) -> Dict[str, Any]:
        """Save a research query under a session."""
        await self.init_db()
        return await self._repo.save_query(
            query_id=query_id,
            session_id=session_id,
            raw_query=raw_query,
            structured_query=structured_query,
            status=status,
        )

    async def save_investigation_result(
        self,
        result_id: str,
        query_id: str,
        session_id: str,
        response_payload: Dict[str, Any],
        generation_mode: str = "deterministic_fallback",
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Save a completed investigation result."""
        await self.init_db()
        return await self._repo.save_investigation_result(
            result_id=result_id,
            query_id=query_id,
            session_id=session_id,
            response_payload=response_payload,
            generation_mode=generation_mode,
            model_name=model_name,
        )

    async def get_investigation_result(self, result_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific investigation result."""
        await self.init_db()
        return await self._repo.get_investigation_result(result_id)

    async def get_investigation_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve all investigation results for a session."""
        await self.init_db()
        return await self._repo.get_investigation_history(session_id)

    # -------------------------------------------------------------------------
    # Reports Persistence
    # -------------------------------------------------------------------------

    async def save_report(
        self,
        report_id: str,
        session_id: str,
        report_type: str,
        investigation_id: Optional[str] = None,
        file_path: Optional[str] = None,
        export_data: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Save a generated report."""
        await self.init_db()
        return await self._repo.save_report(
            report_id=report_id,
            session_id=session_id,
            report_type=report_type,
            investigation_id=investigation_id,
            file_path=file_path,
            export_data=export_data,
            metadata=metadata,
        )

    async def list_reports(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List generated reports."""
        await self.init_db()
        return await self._repo.list_reports(session_id=session_id)
