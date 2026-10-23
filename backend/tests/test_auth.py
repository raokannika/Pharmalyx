"""
Unit and Integration Tests for Pharmalyx Authentication & User Management.

Tests:
- User registration with PBKDF2-HMAC-SHA256 password hashing
- Duplicate username conflict handling (HTTP 409)
- Username & password constraint validation (HTTP 400)
- Successful login with valid credentials (HTTP 200)
- Rejection of invalid passwords (HTTP 401)
- Rejection of arbitrary/non-existent credentials (HTTP 401)
- Protected /me endpoint with token verification
- Token revocation on logout
"""

import pytest
from starlette.testclient import TestClient

from main import app
from services.auth_service import AuthService
from database.connection import get_db_connection


@pytest.fixture
def client():
    return TestClient(app)


class TestAuthServiceUnit:
    """Direct unit tests for AuthService cryptographic operations."""

    def test_password_hashing_and_verification(self):
        service = AuthService()
        salt = service.generate_salt()
        assert len(salt) == 32  # 16 bytes in hex

        password = "SecureResearchPass123"
        hashed = service.hash_password(password, salt)

        # Hash must not contain plaintext password
        assert password not in hashed
        assert len(hashed) == 64  # SHA256 hex digest length

        # Correct password verifies
        assert service.verify_password(password, salt, hashed) is True

        # Incorrect password fails
        assert service.verify_password("WrongPassword!", salt, hashed) is False

        # Empty password fails
        assert service.verify_password("", salt, hashed) is False

        # Altered salt fails
        altered_salt = service.generate_salt()
        assert service.verify_password(password, altered_salt, hashed) is False


class TestAuthAPIEndpoints:
    """Integration tests for /api/v1/auth routes."""

    def test_register_success(self, client):
        payload = {
            "username": "dr_smith",
            "password": "PasswordSmith2026",
            "email": "smith@pharma-research.org",
        }
        res = client.post("/api/v1/auth/register", json=payload)
        assert res.status_code == 201
        data = res.json()

        assert "token" in data
        assert len(data["token"]) > 20
        assert data["user"]["username"] == "dr_smith"
        assert data["user"]["email"] == "smith@pharma-research.org"
        assert "password" not in data["user"]
        assert "password_hash" not in data["user"]

    def test_register_duplicate_username_fails(self, client):
        payload = {
            "username": "researcher_alpha",
            "password": "AlphaPass12345",
        }
        res1 = client.post("/api/v1/auth/register", json=payload)
        assert res1.status_code == 201

        # Second attempt with same username
        res2 = client.post("/api/v1/auth/register", json=payload)
        assert res2.status_code == 409
        assert "already registered" in res2.json()["detail"].lower()

    def test_register_validation_constraints(self, client):
        # Short password (< 6 chars)
        res = client.post("/api/v1/auth/register", json={
            "username": "valid_user",
            "password": "123",
        })
        assert res.status_code == 422 or res.status_code == 400

        # Short username (< 3 chars)
        res = client.post("/api/v1/auth/register", json={
            "username": "ab",
            "password": "ValidPassword123",
        })
        assert res.status_code == 422 or res.status_code == 400

    def test_login_success(self, client):
        # Register first
        client.post("/api/v1/auth/register", json={
            "username": "analyst_jones",
            "password": "JonesPassword2026",
        })

        # Login with correct credentials
        res = client.post("/api/v1/auth/login", json={
            "username": "analyst_jones",
            "password": "JonesPassword2026",
        })
        assert res.status_code == 200
        data = res.json()
        assert "token" in data
        assert data["user"]["username"] == "analyst_jones"

    def test_login_incorrect_password_rejected(self, client):
        client.post("/api/v1/auth/register", json={
            "username": "analyst_clara",
            "password": "CorrectPassword123",
        })

        # Login with wrong password
        res = client.post("/api/v1/auth/login", json={
            "username": "analyst_clara",
            "password": "IncorrectPassword!",
        })
        assert res.status_code == 401
        assert "invalid username or password" in res.json()["detail"].lower()

    def test_arbitrary_credentials_rejected(self, client):
        """Prove that arbitrary non-registered credentials CANNOT gain access."""
        res = client.post("/api/v1/auth/login", json={
            "username": "random_unknown_agent_999",
            "password": "anyArbitraryPass123",
        })
        assert res.status_code == 401
        assert "invalid username or password" in res.json()["detail"].lower()

    def test_protected_me_endpoint_with_valid_token(self, client):
        # Register to obtain token
        reg_res = client.post("/api/v1/auth/register", json={
            "username": "dr_curie",
            "password": "Radioactivity123",
        })
        token = reg_res.json()["token"]

        # Call /me with Bearer token
        me_res = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_res.status_code == 200
        assert me_res.json()["username"] == "dr_curie"

        # Also supports X-Auth-Token header
        me_res2 = client.get(
            "/api/v1/auth/me",
            headers={"X-Auth-Token": token},
        )
        assert me_res2.status_code == 200
        assert me_res2.json()["username"] == "dr_curie"

    def test_protected_me_endpoint_rejects_missing_or_invalid_token(self, client):
        # Missing token
        res_no_token = client.get("/api/v1/auth/me")
        assert res_no_token.status_code == 401

        # Invalid token
        res_fake_token = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer totally_fake_token_12345"},
        )
        assert res_fake_token.status_code == 401

    def test_logout_revokes_session_token(self, client):
        # Register and get token
        reg_res = client.post("/api/v1/auth/register", json={
            "username": "logout_tester",
            "password": "LogoutPassword123",
        })
        token = reg_res.json()["token"]

        # Verify active
        check1 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert check1.status_code == 200

        # Logout
        logout_res = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
        assert logout_res.status_code == 200
        assert logout_res.json()["success"] is True

        # Token must now be rejected
        check2 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert check2.status_code == 401
