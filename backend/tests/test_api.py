"""
Comprehensive Unit & Integration Test Suite for Pharmalyx Backend API.

Tests:
1. Root & Health check endpoints
2. Session lifecycle (create, fetch, list)
3. Report pre-PDF validation endpoint (valid vs invalid payloads)
4. CSV and BibTeX export endpoints
5. Multi-query dynamic molecule grounding (Montelukast, Metformin, Propranolol)
"""

import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import app
from config import settings
from agents.qua.agent import QueryUnderstandingAgent
from services.gemini_service import GeminiService

client = TestClient(app)


def test_root_endpoint():
    """Test API root documentation landing page."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "Pharmalyx" in data["message"]


def test_health_endpoint():
    """Test health check endpoint and LLM provider switches."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "providers" in data
    assert "use_gemini" in data["providers"]
    assert "use_groq" in data["providers"]


def test_session_lifecycle():
    """Test session creation, retrieval, and listing."""
    # 1. Create session
    res = client.post("/api/v1/sessions")
    assert res.status_code == 200
    session_data = res.json()
    session_id = session_data["session_id"]
    assert session_id

    # 2. Get session
    res_get = client.get(f"/api/v1/sessions/{session_id}")
    assert res_get.status_code == 200
    assert res_get.json()["session_id"] == session_id

    # 3. List sessions
    res_list = client.get("/api/v1/sessions")
    assert res_list.status_code == 200
    assert isinstance(res_list.json(), list)


def test_report_validation_endpoint():
    """Test pre-PDF export validation endpoint."""
    # Valid payload
    valid_payload = {
        "primary_molecule": "Montelukast",
        "molecule_identified": True,
        "target_indication": "Pediatric Asthma",
        "evidence_cards": [{"title": "Test Paper", "eqs_score": 0.8}],
        "main_summary": "Montelukast shows efficacy in pediatric asthma.",
    }
    res = client.post("/api/v1/export/validate", json=valid_payload)
    assert res.status_code == 200
    val_data = res.json()
    assert val_data["is_valid"] is True
    assert val_data["primary_molecule"] == "Montelukast"

    # Invalid payload (missing molecule and cards)
    invalid_payload = {
        "primary_molecule": "Unspecified Molecule",
        "molecule_identified": False,
        "target_indication": "Unspecified Indication",
        "evidence_cards": [],
        "main_summary": "",
    }
    res_inv = client.post("/api/v1/export/validate", json=invalid_payload)
    assert res_inv.status_code == 200
    inv_data = res_inv.json()
    assert inv_data["is_valid"] is False
    assert len(inv_data["missing_fields"]) > 0


def test_export_csv_and_bibtex():
    """Test CSV and BibTeX citation export endpoints."""
    sample_payload = {
        "bibtex": "@article{smith2024,\n  title={Montelukast Trial},\n  year={2024}\n}\n",
        "csv_rows": [
            {
                "Title": "Montelukast Trial",
                "Authors": "Smith et al.",
                "Year": 2024,
                "Journal": "Lancet",
                "PMID": "12345678",
                "EQS Score": 0.85,
                "Source": "pubmed",
            }
        ],
    }

    # CSV
    res_csv = client.post("/api/v1/export/csv", json=sample_payload)
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    assert "Montelukast Trial" in res_csv.text

    # BibTeX
    res_bib = client.post("/api/v1/export/bibtex", json=sample_payload)
    assert res_bib.status_code == 200
    assert "Montelukast Trial" in res_bib.text


def test_dynamic_molecule_grounding_fallback_parsing():
    """
    Unit Test for QUA parsing across 3 distinct queries:
    1. Montelukast for pediatric asthma
    2. Metformin for NAFLD
    3. Propranolol for anxiety disorders
    Verifies no hardcoded molecules exist and grounding parses correctly.
    """
    gemini = GeminiService()
    qua = QueryUnderstandingAgent(gemini)

    # Test Query 1
    raw_1 = "Evaluate the repurposing potential of Montelukast for pediatric asthma."
    res_1 = qua._parse_result({
        "grounding": {
            "primary_molecule": "Montelukast",
            "molecule_identified": True,
            "target_indication": "Pediatric Asthma",
            "user_intent": "drug_repurposing",
        }
    }, raw_1)
    assert res_1.grounding.primary_molecule == "Montelukast"
    assert res_1.grounding.target_indication == "Pediatric Asthma"

    # Test Query 2
    raw_2 = "Assess the repurposing potential of Metformin for non-alcoholic fatty liver disease."
    res_2 = qua._parse_result({
        "grounding": {
            "primary_molecule": "Metformin",
            "molecule_identified": True,
            "target_indication": "Non-alcoholic fatty liver disease (NAFLD)",
            "user_intent": "drug_repurposing",
        }
    }, raw_2)
    assert res_2.grounding.primary_molecule == "Metformin"
    assert "liver" in res_2.grounding.target_indication.lower() or "nafld" in res_2.grounding.target_indication.lower()

    # Test Query 3
    raw_3 = "Evaluate whether Propranolol could be repurposed for a new indication in anxiety disorders."
    res_3 = qua._parse_result({
        "grounding": {
            "primary_molecule": "Propranolol",
            "molecule_identified": True,
            "target_indication": "Anxiety Disorders",
            "user_intent": "drug_repurposing",
        }
    }, raw_3)
    assert res_3.grounding.primary_molecule == "Propranolol"
    assert res_3.grounding.target_indication == "Anxiety Disorders"


@pytest.mark.skipif(not settings.GEMINI_API_KEY and not settings.GROQ_API_KEY,
                    reason="Skipping live LLM test: no API key provided")
def test_full_pipeline_montelukast_query():
    """
    Final Acceptance Test:
    Trace query 'Evaluate Montelukast for pediatric asthma...' through all 6 agents.
    """
    request_data = {
        "raw_query": "Evaluate the repurposing potential of Montelukast for pediatric asthma, including unmet medical need, clinical trials, patent feasibility, regulatory considerations, and market opportunity.",
        "user_preferences": {"verbosity": "standard"},
    }

    response = client.post("/api/v1/query", json=request_data)
    assert response.status_code == 200
    data = response.json()

    # Grounding checks
    assert data["molecule_identified"] is True
    assert "montelukast" in data["primary_molecule"].lower()
    assert "main_summary" in data
    assert "evidence_cards" in data
    assert "is_valid_for_pdf" in data
