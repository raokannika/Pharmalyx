"""
Pharmalyx — Authentication API Endpoints.

Provides REST endpoints for:
- POST /api/v1/auth/register — Register new user account with hashed password
- POST /api/v1/auth/login — Authenticate credentials and receive session token
- GET /api/v1/auth/me — Retrieve authenticated user profile
- POST /api/v1/auth/logout — Invalidate session token
"""

from __future__ import annotations

import logging
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from services.auth_service import AuthService

logger = logging.getLogger("pharmalyx.routes.auth")

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & User Management"])

# Singleton auth service instance
_auth_service: AuthService | None = None


def get_auth_service() -> AuthService:
    """Dependency provider for AuthService."""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service


# --- Request & Response Models ---

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Unique username for researcher")
    password: str = Field(..., min_length=6, max_length=128, description="User passkey (minimum 6 characters)")
    email: Optional[str] = Field(None, max_length=120, description="Optional contact email")


class LoginRequest(BaseModel):
    username: str = Field(..., description="Registered username or Agent ID")
    password: str = Field(..., description="User passkey")


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: Optional[str] = None
    role: str = "researcher"
    created_at: str


class AuthResponse(BaseModel):
    token: str
    user: UserResponse
    message: str


class LogoutResponse(BaseModel):
    success: bool
    message: str


# --- Security Dependencies ---

async def get_current_user(
    authorization: Optional[str] = Header(None),
    x_auth_token: Optional[str] = Header(None),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    """
    Extract and verify bearer token or X-Auth-Token header.
    Raises HTTPException 401 if missing or invalid.
    """
    token: Optional[str] = None

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif x_auth_token and x_auth_token.strip():
        token = x_auth_token.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required. Provide 'Authorization: Bearer <token>' or 'X-Auth-Token'.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await auth_service.verify_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_optional_user(
    authorization: Optional[str] = Header(None),
    x_auth_token: Optional[str] = Header(None),
    auth_service: AuthService = Depends(get_auth_service),
) -> Optional[dict]:
    """Extract token if present, but do not raise if omitted."""
    token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif x_auth_token and x_auth_token.strip():
        token = x_auth_token.strip()

    if not token:
        return None

    return await auth_service.verify_token(token)


# --- Endpoints ---

@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    Register a new researcher account.
    Creates a user record with a cryptographic PBKDF2-HMAC-SHA256 password hash and salt.
    Returns session token on success.
    """
    return await auth_service.register_user(
        username=request.username,
        password=request.password,
        email=request.email,
    )


@router.post("/login", response_model=AuthResponse, status_code=status.HTTP_200_OK)
async def login(
    request: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    Authenticate researcher credentials.
    Verifies username and password hash. Returns session token on success.
    Rejects invalid credentials with HTTP 401.
    """
    return await auth_service.authenticate_user(
        username=request.username,
        password=request.password,
    )


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_me(
    current_user: dict = Depends(get_current_user),
):
    """Retrieve authenticated researcher profile."""
    return current_user


@router.post("/logout", response_model=LogoutResponse, status_code=status.HTTP_200_OK)
async def logout(
    authorization: Optional[str] = Header(None),
    x_auth_token: Optional[str] = Header(None),
    current_user: dict = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Revoke active session token."""
    token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif x_auth_token and x_auth_token.strip():
        token = x_auth_token.strip()

    if token:
        await auth_service.revoke_token(token)

    return {"success": True, "message": "Logged out successfully"}
