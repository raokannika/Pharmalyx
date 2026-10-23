"""
Pharmalyx — SQLite Database Connection Management.

Provides async SQLite database connection helpers, table initialization,
foreign key enforcement, and connection lifecycle management.
"""

from __future__ import annotations

import logging
from pathlib import Path
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional
import aiosqlite

from config import settings

logger = logging.getLogger("pharmalyx.database")

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    title TEXT DEFAULT 'Untitled Session',
    status TEXT DEFAULT 'active',
    conversation_history TEXT DEFAULT '[]',
    user_preferences TEXT DEFAULT '{}',
    metadata TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS queries (
    query_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    raw_query TEXT NOT NULL,
    query_timestamp TEXT NOT NULL,
    status TEXT DEFAULT 'completed',
    structured_query TEXT DEFAULT '{}',
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS investigation_results (
    result_id TEXT PRIMARY KEY,
    query_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    response_payload TEXT NOT NULL,
    generation_mode TEXT NOT NULL DEFAULT 'deterministic_fallback',
    model_name TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (query_id) REFERENCES queries(query_id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS api_cache (
    cache_key TEXT PRIMARY KEY,
    cache_type TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    metadata TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS reports (
    report_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    investigation_id TEXT,
    report_type TEXT NOT NULL,
    file_path TEXT,
    export_data TEXT,
    created_at TEXT NOT NULL,
    metadata TEXT DEFAULT '{}',
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role TEXT DEFAULT 'researcher',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_tokens (
    token TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_queries_session_id ON queries(session_id);
CREATE INDEX IF NOT EXISTS idx_results_session_id ON investigation_results(session_id);
CREATE INDEX IF NOT EXISTS idx_results_query_id ON investigation_results(query_id);
CREATE INDEX IF NOT EXISTS idx_reports_session_id ON reports(session_id);
CREATE INDEX IF NOT EXISTS idx_cache_expires_at ON api_cache(expires_at);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_auth_tokens_user_id ON auth_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_auth_tokens_token ON auth_tokens(token);
"""


def get_db_path(custom_path: Optional[str] = None) -> str:
    """Resolve database path, ensuring parent directories exist."""
    db_path = custom_path or settings.SQLITE_DB_PATH
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return db_path


@asynccontextmanager
async def get_db_connection(db_path: Optional[str] = None) -> AsyncGenerator[aiosqlite.Connection, None]:
    """Provide an async SQLite database connection context with foreign keys enabled."""
    path = get_db_path(db_path)
    async with aiosqlite.connect(path) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON;")
        yield db


async def init_database(db_path: Optional[str] = None) -> None:
    """Execute initial schema creation if tables do not exist."""
    path = get_db_path(db_path)
    async with get_db_connection(path) as db:
        await db.executescript(SCHEMA_SQL)
        await db.commit()
    logger.info("Pharmalyx database initialized at %s", path)
