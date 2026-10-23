"""
Pharmalyx — Authentication & User Management Service.

Provides secure cryptographic password hashing (PBKDF2-HMAC-SHA256 with 100,000 iterations),
constant-time credential comparison, persistent SQLite user and session token management.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from database.connection import get_db_connection

logger = logging.getLogger("pharmalyx.auth")

PBKDF2_ITERATIONS = 100_000
TOKEN_EXPIRY_DAYS = 7
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_\-\.]{3,50}$")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _future_iso(days: int = TOKEN_EXPIRY_DAYS) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


class AuthService:
    """Service managing persistent user accounts, password hashing, and token authentication."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    @staticmethod
    def generate_salt() -> str:
        """Generate a cryptographically secure random 16-byte hex salt."""
        return secrets.token_hex(16)

    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        """Derive secure PBKDF2-HMAC-SHA256 hash using 100,000 iterations."""
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            PBKDF2_ITERATIONS,
        )
        return derived.hex()

    @classmethod
    def verify_password(cls, password: str, salt: str, expected_hash: str) -> bool:
        """Verify password using constant-time comparison to prevent timing attacks."""
        computed_hash = cls.hash_password(password, salt)
        return hmac.compare_digest(computed_hash, expected_hash)

    @staticmethod
    def generate_token() -> str:
        """Generate a cryptographically secure 256-bit URL-safe session token."""
        return secrets.token_urlsafe(32)

    async def register_user(
        self,
        username: str,
        password: str,
        email: Optional[str] = None,
        role: str = "researcher",
    ) -> Dict[str, Any]:
        """
        Register a new user account with secure password hashing.
        Validates username and password constraints.
        Raises HTTPException 400 for validation errors, 409 for duplicate username.
        """
        clean_username = username.strip() if username else ""
        clean_email = email.strip() if email else None

        if not clean_username or not USERNAME_PATTERN.match(clean_username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username must be 3-50 alphanumeric characters (or _, -, .)",
            )

        if not password or len(password) < 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 6 characters long",
            )

        if len(password) > 128:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must not exceed 128 characters",
            )

        # Check existing user
        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                "SELECT user_id FROM users WHERE username = ?",
                (clean_username,),
            )
            existing = await cursor.fetchone()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Username already registered. Please choose another username or log in.",
                )

            user_id = str(uuid.uuid4())
            salt = self.generate_salt()
            password_hash = self.hash_password(password, salt)
            now = _now_iso()

            await db.execute(
                """
                INSERT INTO users (user_id, username, email, password_hash, salt, role, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, clean_username, clean_email, password_hash, salt, role, now, now),
            )

            # Issue initial session token
            token = self.generate_token()
            expires_at = _future_iso()
            await db.execute(
                """
                INSERT INTO auth_tokens (token, user_id, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (token, user_id, now, expires_at),
            )
            await db.commit()

        logger.info("Registered new user '%s' (ID: %s)", clean_username, user_id)
        return {
            "token": token,
            "user": {
                "user_id": user_id,
                "username": clean_username,
                "email": clean_email,
                "role": role,
                "created_at": now,
            },
            "message": "User registered successfully",
        }

    async def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """
        Authenticate credentials against stored password hash.
        Returns token and user info on success.
        Raises HTTPException 401 on invalid username or password.
        """
        clean_username = username.strip() if username else ""

        if not clean_username or not password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                "SELECT user_id, username, email, password_hash, salt, role, created_at FROM users WHERE username = ?",
                (clean_username,),
            )
            row = await cursor.fetchone()

            if not row:
                logger.warning("Authentication failed: user '%s' not found", clean_username)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid username or password",
                )

            user_id = row["user_id"]
            salt = row["salt"]
            expected_hash = row["password_hash"]

            if not self.verify_password(password, salt, expected_hash):
                logger.warning("Authentication failed: incorrect password for '%s'", clean_username)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid username or password",
                )

            # Issue fresh session token
            now = _now_iso()
            token = self.generate_token()
            expires_at = _future_iso()

            await db.execute(
                """
                INSERT INTO auth_tokens (token, user_id, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (token, user_id, now, expires_at),
            )
            await db.commit()

        logger.info("User '%s' authenticated successfully", clean_username)
        return {
            "token": token,
            "user": {
                "user_id": user_id,
                "username": row["username"],
                "email": row["email"],
                "role": row["role"],
                "created_at": row["created_at"],
            },
            "message": "Login successful",
        }

    async def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Validate active session token and return user details.
        Returns None if token is invalid or expired.
        """
        if not token or not token.strip():
            return None

        clean_token = token.strip()
        now = _now_iso()

        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                """
                SELECT u.user_id, u.username, u.email, u.role, u.created_at, t.expires_at
                FROM auth_tokens t
                JOIN users u ON t.user_id = u.user_id
                WHERE t.token = ? AND t.expires_at > ?
                """,
                (clean_token, now),
            )
            row = await cursor.fetchone()
            if not row:
                return None

            return {
                "user_id": row["user_id"],
                "username": row["username"],
                "email": row["email"],
                "role": row["role"],
                "created_at": row["created_at"],
            }

    async def revoke_token(self, token: str) -> bool:
        """Invalidate session token on logout."""
        if not token or not token.strip():
            return False

        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM auth_tokens WHERE token = ?",
                (token.strip(),),
            )
            await db.commit()
            return cursor.rowcount > 0

    async def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Look up user record without exposing password hash or salt."""
        async with get_db_connection(self.db_path) as db:
            cursor = await db.execute(
                "SELECT user_id, username, email, role, created_at FROM users WHERE username = ?",
                (username.strip(),),
            )
            row = await cursor.fetchone()
            if not row:
                return None
            return dict(row)
