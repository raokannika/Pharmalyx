# PHASE 8 — DATABASE DESIGN & PERSISTENCE

This document details the actual database schema, CRUD queries, connection management, caching mechanics, and session storage implemented in the backend.

---

## 1. Database Choice & Configuration

* **Engine**: SQLite 3 (serverless, embedded relational database).
* **Driver**: `aiosqlite` (async Python wrapper for SQLite).
* **Database File Path**: `backend/data/pharmalyx.db` (configured via `settings.SQLITE_DB_PATH` in `backend/config.py`).
* **Directory Creation**: `Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)` automatically creates `backend/data/` if missing.

---

## 2. Table Schemas & Definitions

The database consists of **two tables**: `sessions` and `api_cache`.

### Table 1: `sessions`
Stores multi-turn research conversation history for user sessions.

```sql
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    conversation_history TEXT DEFAULT '[]',
    user_preferences TEXT DEFAULT '{}',
    created_at TEXT,
    updated_at TEXT
);
```

#### Column Descriptions:
* `session_id`: Unique UUID string identifying the user research session.
* `conversation_history`: JSON string array representing past messages `[{"role": "user", "content": "..."}, ...]`.
* `user_preferences`: JSON string object for user options (`verbosity`, `temporal_preference`).
* `created_at`: ISO 8601 UTC timestamp string (`2026-08-24T13:38:02.123456`).
* `updated_at`: ISO 8601 UTC timestamp string updated on every message turn.

---

### Table 2: `api_cache`
Stores cached external API responses (PubMed XML, ClinicalTrials JSON) and LLM outputs to prevent rate limiting and reduce latency.

```sql
CREATE TABLE IF NOT EXISTS api_cache (
    cache_key TEXT PRIMARY KEY,
    cache_type TEXT,
    payload TEXT,
    created_at TEXT,
    expires_at TEXT
);
```

#### Column Descriptions:
* `cache_key`: MD5 hash string with prefix (e.g. `pubmed:a1b2c3d4...`).
* `cache_type`: Category identifier (`pubmed`, `clinicaltrials`, `llm_summary`).
* `payload`: Serialized JSON payload returned by external service.
* `created_at`: Cache creation timestamp string.
* `expires_at`: Expiry timestamp string computed via Time-To-Live (TTL).

---

## 3. SQL CRUD Operations in Code

### Session Service (`backend/services/session_service.py`)

#### Create / Upsert Session:
```python
async with aiosqlite.connect(self._db_path) as db:
    await db.execute(
        "INSERT OR REPLACE INTO sessions (session_id, conversation_history, user_preferences, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (ctx.session_id, json.dumps(history), json.dumps(prefs), ctx.created_at, ctx.updated_at),
    )
    await db.commit()
```

#### Read Session:
```python
async with aiosqlite.connect(self._db_path) as db:
    db.row_factory = aiosqlite.Row
    cursor = await db.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
    row = await cursor.fetchone()
```

#### Update Session Message History (with Sliding Window Retention):
```python
session.conversation_history.append(msg)
if len(session.conversation_history) > 10:
    session.conversation_history = session.conversation_history[-10:] # Keep last 10 messages

async with aiosqlite.connect(self._db_path) as db:
    await db.execute(
        "UPDATE sessions SET conversation_history = ?, updated_at = ? WHERE session_id = ?",
        (json.dumps(history_dicts), session.updated_at, session_id),
    )
    await db.commit()
```

---

### Cache Service (`backend/services/cache_service.py`)

#### Read Cache with TTL Check & Automatic Invalidation:
```python
async with aiosqlite.connect(self._db_path) as db:
    db.row_factory = aiosqlite.Row
    cursor = await db.execute("SELECT payload, expires_at FROM api_cache WHERE cache_key = ?", (cache_key,))
    row = await cursor.fetchone()
    if not row:
        return None

    now_str = datetime.utcnow().isoformat()
    if row["expires_at"] and row["expires_at"] < now_str:
        await db.execute("DELETE FROM api_cache WHERE cache_key = ?", (cache_key,))
        await db.commit()
        return None

    return json.loads(row["payload"])
```

---

## 4. Connection & Session Handling Review

> [!WARNING]
> **Database Connection Architectural Considerations:**
> In the current implementation, every single database query opens a new connection (`async with aiosqlite.connect(_db_path) as db:`). While acceptable for lightweight SQLite usage, under high concurrent traffic this introduces disk I/O overhead. A connection pool or long-lived connection object with a write queue would be a recommended optimization for scaling.
