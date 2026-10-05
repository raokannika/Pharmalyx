"""
Pharmalyx — SQLite Database Repository.

Provides structured repository methods for sessions, queries, investigation results,
reports, and cache management.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from database.connection import get_db_connection

logger = logging.getLogger("pharmalyx.repository")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ResearchRepository:
    """Repository handling all database persistence operations."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    # =========================================================================
    # SESSIONS
    # =========================================================================

    async def create_session(
        self,
        session_id: Optional[str] = None,
        title: Optional[str] = None,
        user_preferences: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create a new research session."""
        sid = session_id.strip() if session_id and session_id.strip() else str(uuid.uuid4())
        now = _now_iso()
        s_title = title.strip() if title and title.strip() else "New Investigation"
        prefs_json = json.dumps(user_preferences or {}, default=str)
        meta_json = json.dumps(metadata or {}, default=str)

        async with get_db_connection(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO sessions 
                (session_id, title, status, conversation_history, user_preferences, metadata, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (sid, s_title, "active", "[]", prefs_json, meta_json, now, now),
            )
            await db.commit()

        return {
            "session_id": sid,
            "title": s_title,
            "status": "active",
            "conversation_history": [],
            "user_preferences": user_preferences or {},
            "metadata": metadata or {},
            "created_at": now,
            "updated_at": now,
        }

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session by ID along with its queries and latest investigation result."""
        if not session_id or not session_id.strip():
            return None
        sid = session_id.strip()

        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute("SELECT * FROM sessions WHERE session_id = ?", (sid,))
            s_row = await cursor.fetchone()
            if not s_row:
                return None

            # Fetch associated queries
            q_cursor = await db.execute(
                "SELECT * FROM queries WHERE session_id = ? ORDER BY query_timestamp ASC",
                (sid,),
            )
            q_rows = await q_cursor.fetchall()
            queries = []
            for qr in q_rows:
                queries.append({
                    "query_id": qr["query_id"],
                    "session_id": qr["session_id"],
                    "raw_query": qr["raw_query"],
                    "query_timestamp": qr["query_timestamp"],
                    "status": qr["status"],
                    "structured_query": json.loads(qr["structured_query"] or "{}"),
                })

            # Fetch latest investigation result
            r_cursor = await db.execute(
                "SELECT * FROM investigation_results WHERE session_id = ? ORDER BY created_at DESC LIMIT 1",
                (sid,),
            )
            r_row = await r_cursor.fetchone()
            latest_result = None
            if r_row:
                latest_result = {
                    "result_id": r_row["result_id"],
                    "query_id": r_row["query_id"],
                    "session_id": r_row["session_id"],
                    "response_payload": json.loads(r_row["response_payload"]),
                    "generation_mode": r_row["generation_mode"],
                    "model_name": r_row["model_name"],
                    "created_at": r_row["created_at"],
                }

            return {
                "session_id": s_row["session_id"],
                "title": s_row["title"],
                "status": s_row["status"],
                "conversation_history": json.loads(s_row["conversation_history"] or "[]"),
                "user_preferences": json.loads(s_row["user_preferences"] or "{}"),
                "metadata": json.loads(s_row["metadata"] or "{}"),
                "created_at": s_row["created_at"],
                "updated_at": s_row["updated_at"],
                "queries": queries,
                "latest_result": latest_result,
            }

    async def list_sessions(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List previous sessions with summary information and molecule fallbacks."""
        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                """
                SELECT s.*, 
                       (SELECT COUNT(*) FROM queries q WHERE q.session_id = s.session_id) AS query_count,
                       (SELECT response_payload FROM investigation_results ir WHERE ir.session_id = s.session_id ORDER BY created_at DESC LIMIT 1) AS latest_payload,
                       (SELECT structured_query FROM queries q WHERE q.session_id = s.session_id ORDER BY query_timestamp DESC LIMIT 1) AS latest_sq
                FROM sessions s
                ORDER BY s.updated_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            rows = await cursor.fetchall()
            results = []
            for r in rows:
                latest_payload = json.loads(r["latest_payload"]) if r["latest_payload"] else None
                molecule = "Unspecified Molecule"
                summary = ""
                if latest_payload and isinstance(latest_payload, dict):
                    molecule = (
                        latest_payload.get("primary_molecule")
                        or (latest_payload.get("structured_query", {}).get("target_molecule") if isinstance(latest_payload.get("structured_query"), dict) else None)
                        or latest_payload.get("molecule_overview")
                        or molecule
                    )
                    summary = (
                        latest_payload.get("main_summary")
                        or (latest_payload.get("structured_synthesis", {}).get("executive_summary") if isinstance(latest_payload.get("structured_synthesis"), dict) else None)
                        or latest_payload.get("final_answer")
                        or latest_payload.get("response_text")
                        or ""
                    )

                if molecule == "Unspecified Molecule" and r["latest_sq"]:
                    try:
                        sq_data = json.loads(r["latest_sq"])
                        if isinstance(sq_data, dict):
                            mols = sq_data.get("molecules") or []
                            if mols and isinstance(mols, list):
                                molecule = mols[0] if isinstance(mols[0], str) else mols[0].get("name", molecule)
                    except Exception:
                        pass

                if molecule == "Unspecified Molecule" and r["title"] and r["title"] != "New Investigation":
                    title_str = r["title"].strip()
                    if " in " in title_str:
                        molecule = title_str.split(" in ")[0].strip()
                    elif " - " in title_str:
                        molecule = title_str.split(" - ")[0].strip()
                    elif " " in title_str:
                        first_word = title_str.split()[0].strip()
                        if len(first_word) > 2 and first_word.lower() not in ("can", "how", "what", "does", "is"):
                            molecule = first_word

                results.append({
                    "session_id": r["session_id"],
                    "title": r["title"],
                    "status": r["status"],
                    "query_count": r["query_count"],
                    "primary_molecule": molecule,
                    "summary": summary,
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                    "metadata": json.loads(r["metadata"] or "{}"),
                    "latest_payload": latest_payload,
                })
            return results

    async def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        status: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Update session details."""
        now = _now_iso()
        fields = ["updated_at = ?"]
        params: List[Any] = [now]

        if title is not None:
            fields.append("title = ?")
            params.append(title)
        if status is not None:
            fields.append("status = ?")
            params.append(status)
        if conversation_history is not None:
            fields.append("conversation_history = ?")
            params.append(json.dumps(conversation_history, default=str))
        if metadata is not None:
            fields.append("metadata = ?")
            params.append(json.dumps(metadata, default=str))

        params.append(session_id)
        sql = f"UPDATE sessions SET {', '.join(fields)} WHERE session_id = ?"

        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(sql, tuple(params))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_session(self, session_id: str) -> bool:
        """Delete a session and all related cascade records."""
        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            await db.commit()
            return cursor.rowcount > 0

    # =========================================================================
    # QUERIES
    # =========================================================================

    async def save_query(
        self,
        query_id: str,
        session_id: str,
        raw_query: str,
        structured_query: Optional[Dict[str, Any]] = None,
        status: str = "completed",
    ) -> Dict[str, Any]:
        """Save a research query."""
        now = _now_iso()
        sq_json = json.dumps(structured_query or {}, default=str)

        async with get_db_connection(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO queries
                (query_id, session_id, raw_query, query_timestamp, status, structured_query)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (query_id, session_id, raw_query, now, status, sq_json),
            )
            await db.commit()

        return {
            "query_id": query_id,
            "session_id": session_id,
            "raw_query": raw_query,
            "query_timestamp": now,
            "status": status,
            "structured_query": structured_query or {},
        }

    # =========================================================================
    # INVESTIGATION RESULTS
    # =========================================================================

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
        now = _now_iso()
        payload_json = json.dumps(response_payload, default=str)

        async with get_db_connection(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO investigation_results
                (result_id, query_id, session_id, response_payload, generation_mode, model_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (result_id, query_id, session_id, payload_json, generation_mode, model_name, now),
            )
            # Also update session updated_at
            await db.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
            await db.commit()

        return {
            "result_id": result_id,
            "query_id": query_id,
            "session_id": session_id,
            "response_payload": response_payload,
            "generation_mode": generation_mode,
            "model_name": model_name,
            "created_at": now,
        }

    async def get_investigation_result(self, result_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific investigation result."""
        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                "SELECT * FROM investigation_results WHERE result_id = ?",
                (result_id,),
            )
            row = await cursor.fetchone()
            if not row:
                return None
            return {
                "result_id": row["result_id"],
                "query_id": row["query_id"],
                "session_id": row["session_id"],
                "response_payload": json.loads(row["response_payload"]),
                "generation_mode": row["generation_mode"],
                "model_name": row["model_name"],
                "created_at": row["created_at"],
            }

    async def get_investigation_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve all investigation results for a session."""
        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                "SELECT * FROM investigation_results WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            )
            rows = await cursor.fetchall()
            return [
                {
                    "result_id": r["result_id"],
                    "query_id": r["query_id"],
                    "session_id": r["session_id"],
                    "response_payload": json.loads(r["response_payload"]),
                    "generation_mode": r["generation_mode"],
                    "model_name": r["model_name"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    # =========================================================================
    # REPORTS
    # =========================================================================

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
        """Save a generated report entry."""
        now = _now_iso()
        meta_json = json.dumps(metadata or {}, default=str)

        async with get_db_connection(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO reports
                (report_id, session_id, investigation_id, report_type, file_path, export_data, created_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (report_id, session_id, investigation_id, report_type, file_path, export_data, now, meta_json),
            )
            await db.commit()

        return {
            "report_id": report_id,
            "session_id": session_id,
            "investigation_id": investigation_id,
            "report_type": report_type,
            "file_path": file_path,
            "export_data": export_data,
            "created_at": now,
            "metadata": metadata or {},
        }

    async def list_reports(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List generated reports, optionally filtered by session."""
        sql = "SELECT * FROM reports"
        params = []
        if session_id:
            sql += " WHERE session_id = ?"
            params.append(session_id)
        sql += " ORDER BY created_at DESC"

        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(sql, tuple(params))
            rows = await cursor.fetchall()
            return [
                {
                    "report_id": r["report_id"],
                    "session_id": r["session_id"],
                    "investigation_id": r["investigation_id"],
                    "report_type": r["report_type"],
                    "file_path": r["file_path"],
                    "export_data": r["export_data"],
                    "created_at": r["created_at"],
                    "metadata": json.loads(r["metadata"] or "{}"),
                }
                for r in rows
            ]
