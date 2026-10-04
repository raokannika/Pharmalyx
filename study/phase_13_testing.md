# PHASE 13 — TESTING AND VERIFICATION SUITE

This document analyzes the current test suite, unit vs integration coverage, mocking strategies, and missing test cases.

---

## 1. Current Test Infrastructure

* **Framework**: `pytest` + Starlette `TestClient` (built on `httpx.ASGITransport`).
* **Test File Location**: `backend/tests/test_api.py`.
* **Execution Command**: `pytest backend/tests/test_api.py` (or `python -m pytest`).

---

## 2. Test Coverage Analysis (What is Tested)

| Test Function Name | Test Type | What It Verifies |
| :--- | :--- | :--- |
| `test_root_endpoint()` | API Integration | GET `/` returns HTTP 200 and landing payload. |
| `test_health_endpoint()` | API Integration | GET `/api/v1/health` reports status healthy and checks LLM provider flags. |
| `test_session_lifecycle()` | Integration | POST `/api/v1/sessions` creates session ID, GET fetches it, GET list returns array. |
| `test_report_validation_endpoint()` | Unit / API | POST `/api/v1/export/validate` correctly validates valid payload vs rejecting incomplete payload. |
| `test_export_csv_and_bibtex()` | API Integration | Verifies `/api/v1/export/csv` returns `text/csv` header and `/api/v1/export/bibtex` outputs valid BibTeX string. |
| `test_dynamic_molecule_grounding_fallback_parsing()` | Unit Test | Verifies Agent 1 QUA parsing logic across 3 distinct drugs (*Montelukast*, *Metformin*, *Propranolol*). |
| `test_full_pipeline_montelukast_query()` | Acceptance Test | Traces query end-to-end through all 6 agents (skipped if no API key is present). |

---

## 3. What is NOT Tested (Test Gaps)

1. **Connector XML/JSON Parsing**: `PubMedConnector` XML parsing (`_parse_xml`) and `ClinicalTrialsConnector` normalization have no unit tests asserting handling of broken or missing XML tags.
2. **EQS Math Scoring**: No isolated unit test verifies that `EvidenceRankingAgent` computes correct EQS scores, recency decay, or logarithmic citation metrics given fixed document inputs.
3. **CDA Contradiction Calculation**: No unit test verifies that `ContradictionDetectionAgent` correctly computes Jaccard topic overlap or filters pairs below threshold $\theta=0.72$.
4. **Flutter Frontend Tests**: The `test/` folder on the Flutter side contains zero widget or unit tests for `AppState` or `PharmalyxApiService`.

---

## 4. Proposed Additional Test Cases

### 1. PubMed XML Parser Unit Test (Mocked)
```python
def test_pubmed_xml_parsing_robustness():
    connector = PubMedConnector()
    sample_xml = """<PubmedArticleSet><PubmedArticle>
        <MedlineCitation><PMID>12345</PMID>
        <Article><ArticleTitle>Test Title</ArticleTitle>
        <Abstract><AbstractText>Test Abstract</AbstractText></Abstract>
        </Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""
    articles = connector._parse_xml(sample_xml)
    assert len(articles) == 1
    assert articles[0]["pmid"] == "12345"
    assert articles[0]["title"] == "Test Title"
```

### 2. EQS Formula Numerical Unit Test
```python
@pytest.mark.asyncio
async def test_eqs_math_calculation():
    gemini = GeminiService()
    era = EvidenceRankingAgent(gemini)
    doc = UnifiedDocument(
        doc_id="test", title="Test", abstract="Test",
        publication_year=2025, citation_count=0, impact_factor=0.0
    )
    # Verify mathematical formula computation
    ranked = await era.process([doc], StructuredQuery())
    assert ranked[0].eqs_score > 0.0
```
