"""
Pharmalyx — Production Cache & Resiliency Service.

Caches external API responses and 6-agent investigation outputs in SQLite
to prevent redundant queries, speed up response times, and provide resiliency.
"""

from __future__ import annotations

import json
import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import aiosqlite

from config import settings
from database.connection import init_database, get_db_connection, get_db_path

logger = logging.getLogger("pharmalyx.cache")


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class CacheService:
    """SQLite-backed cache for API responses and pipeline investigation results."""

    def __init__(self, db_path: Optional[str] = None):
        self._custom_db_path = db_path

    @property
    def _db_path(self) -> str:
        return get_db_path(self._custom_db_path)

    async def init_db(self) -> None:
        """Create cache table if not exists."""
        await init_database(self._db_path)

    @staticmethod
    def generate_key(prefix: str, content: str) -> str:
        """Generate deterministic MD5 hash key for cache content."""
        normalized = content.strip().lower()
        hashed = hashlib.md5(normalized.encode("utf-8")).hexdigest()
        return f"{prefix}:{hashed}"

    @staticmethod
    def generate_query_cache_key(
        raw_query: str, preferences: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate deterministic cache key for a research query with user preferences."""
        norm_query = raw_query.strip().lower()
        pref_str = json.dumps(preferences or {}, sort_keys=True)
        combined = f"{norm_query}|{pref_str}"
        hashed = hashlib.md5(combined.encode("utf-8")).hexdigest()
        return f"query:{hashed}"

    async def get(self, cache_key: str) -> Optional[Any]:
        """Get cached item if not expired."""
        await self.init_db()
        now_str = _now_utc().isoformat()

        async with get_db_connection(self._db_path) as db:
            cursor = await db.execute(
                "SELECT payload, expires_at FROM api_cache WHERE cache_key = ?",
                (cache_key,),
            )
            row = await cursor.fetchone()
            if not row:
                return None

            if row["expires_at"] and row["expires_at"] < now_str:
                logger.info("Cache key '%s' expired, deleting", cache_key)
                await db.execute("DELETE FROM api_cache WHERE cache_key = ?", (cache_key,))
                await db.commit()
                return None

            try:
                return json.loads(row["payload"])
            except (json.JSONDecodeError, TypeError):
                return None

    async def set(
        self,
        cache_key: str,
        cache_type: str,
        data: Any,
        ttl_hours: int = 24,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Set cached item with TTL in hours."""
        await self.init_db()
        now = _now_utc()
        expires = (now + timedelta(hours=ttl_hours)).isoformat()
        payload = json.dumps(data)
        meta_json = json.dumps(metadata or {})

        async with get_db_connection(self._db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO api_cache 
                (cache_key, cache_type, payload, created_at, expires_at, metadata) 
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cache_key, cache_type, payload, now.isoformat(), expires, meta_json),
            )
            await db.commit()

    async def delete(self, cache_key: str) -> bool:
        """Delete specific cache entry."""
        await self.init_db()
        async with get_db_connection(self._db_path) as db:
            cursor = await db.execute("DELETE FROM api_cache WHERE cache_key = ?", (cache_key,))
            await db.commit()
            return cursor.rowcount > 0

    async def clear_expired(self) -> int:
        """Remove all expired cache entries."""
        await self.init_db()
        now_str = _now_utc().isoformat()
        async with get_db_connection(self._db_path) as db:
            cursor = await db.execute("DELETE FROM api_cache WHERE expires_at < ?", (now_str,))
            await db.commit()
            return cursor.rowcount

    async def clear_all(self, cache_type: Optional[str] = None) -> int:
        """Clear all cache or cache by type."""
        await self.init_db()
        sql = "DELETE FROM api_cache"
        params = []
        if cache_type:
            sql += " WHERE cache_type = ?"
            params.append(cache_type)

        async with get_db_connection(self._db_path) as db:
            cursor = await db.execute(sql, tuple(params))
            await db.commit()
            return cursor.rowcount
