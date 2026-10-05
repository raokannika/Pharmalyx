"""
Pharmalyx Backend Configuration.
Loads settings from environment variables / .env file.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env from backend dir or project root
_backend_dir = Path(__file__).parent
_project_root = _backend_dir.parent

for env_path in [_backend_dir / ".env", _project_root / ".env"]:
    if env_path.exists():
        load_dotenv(env_path)
        break


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # --- LLM Provider Flags ---
    USE_GEMINI: bool = True
    USE_GROQ: bool = False

    # --- API Keys ---
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    PUBMED_API_KEY: str = ""
    DRUGBANK_API_KEY: str = ""

    # --- Server ---
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    DEBUG: bool = True

    # --- Models ---
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # --- Pipeline Defaults ---
    MAX_PUBMED_RESULTS: int = 50
    MAX_CLINICAL_TRIALS: int = 20
    MAX_DRUGBANK_ENTRIES: int = 10
    EQS_TOP_K: int = 20
    CONTRADICTION_THRESHOLD: float = 0.72
    SUMMARY_TOP_N: int = 10

    # --- Database ---
    SQLITE_DB_PATH: str = str(_backend_dir / "data" / "pharmalyx.db")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
