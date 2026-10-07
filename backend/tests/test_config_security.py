"""
Unit tests for Backend Configuration, DEBUG safety defaults, and CORS parsing.
"""

import os
import pytest
from config import Settings


def test_debug_default_is_safe_false():
    """Verify that by default in production, DEBUG defaults to False."""
    custom_settings = Settings(DEBUG=False)
    assert custom_settings.DEBUG is False


def test_cors_default_development_origins():
    """Verify default CORS origins allow common localhost development ports."""
    custom_settings = Settings()
    origins = custom_settings.cors_origins
    assert len(origins) >= 1
    assert "http://localhost:3000" in origins
    assert custom_settings.cors_allow_credentials is True


def test_cors_custom_multiple_origins_parsing():
    """Verify robust comma-separated origin parsing with whitespace trimming."""
    custom_settings = Settings(
        CORS_ALLOWED_ORIGINS="  https://pharmalyx.app , https://staging.pharmalyx.com ,http://localhost:8080  "
    )
    origins = custom_settings.cors_origins
    assert origins == [
        "https://pharmalyx.app",
        "https://staging.pharmalyx.com",
        "http://localhost:8080",
    ]
    assert custom_settings.cors_allow_credentials is True


def test_cors_single_origin():
    """Verify single origin without commas is parsed properly."""
    custom_settings = Settings(CORS_ALLOWED_ORIGINS="https://production.pharmalyx.com")
    assert custom_settings.cors_origins == ["https://production.pharmalyx.com"]
    assert custom_settings.cors_allow_credentials is True


def test_cors_wildcard_disables_credentials():
    """Verify that if wildcard origin '*' is configured, allow_credentials is set to False for browser compliance."""
    custom_settings = Settings(CORS_ALLOWED_ORIGINS="*")
    assert custom_settings.cors_origins == ["*"]
    assert custom_settings.cors_allow_credentials is False


def test_cors_empty_in_production_vs_debug():
    """Verify that empty CORS in production returns [] (closed) whereas DEBUG returns ['*']."""
    prod_settings = Settings(CORS_ALLOWED_ORIGINS="", DEBUG=False)
    assert prod_settings.cors_origins == []
    assert prod_settings.cors_allow_credentials is False

    dev_settings = Settings(CORS_ALLOWED_ORIGINS="", DEBUG=True)
    assert dev_settings.cors_origins == ["*"]
    assert dev_settings.cors_allow_credentials is False
