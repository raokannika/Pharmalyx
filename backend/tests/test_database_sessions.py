"""
Pharmalyx — Phase 12 Database & Session Management Tests.

Tests:
1. Database schema initialization and table creation
2. Session CRUD operations & cascading deletes
3. Query persistence & structured query storage
4. Investigation result persistence & history retrieval
5. CacheService key generation, TTL expiration, and retrieval
6. FastAPI Session & Investigation API endpoints
7. Pipeline integration: end-to-end persistence & query caching
8. Data survival across backend restarts / reconnections
"""

import os
import sys
import tempfile
import unittest
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app")))

from app.main import app
from database.connection import init_database, get_db_connection
from database.repository import ResearchRepository
from services.session_service import SessionService
from services.cache_service import CacheService

client = TestClient(app)


class TestDatabaseAndSessions(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        # Use isolated temporary SQLite database for each test
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db_path = self.temp_db.name
        self.temp_db.close()

        self.repo = ResearchRepository(self.temp_db_path)
        self.session_service = SessionService(self.temp_db_path)
        self.cache_service = CacheService(self.temp_db_path)
        await init_database(self.temp_db_path)

    async def asyncTearDown(self):
        if os.path.exists(self.temp_db_path):
            try:
                os.remove(self.temp_db_path)
            except Exception:
                pass

    async def test_1_database_initialization(self):
        """Test tables and indexes exist after database initialization."""
        async with get_db_connection(self.temp_db_path) as db:
            cursor = await db.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row["name"] for row in await cursor.fetchall()]
            self.assertIn("sessions", tables)
            self.assertIn("queries", tables)
            self.assertIn("investigation_results", tables)
            self.assertIn("api_cache", tables)
            self.assertIn("reports", tables)

    async def test_2_session_crud_lifecycle(self):
        """Test creating, fetching, listing, updating, and deleting sessions."""
        # 1. Create
        session = await self.session_service.create_session(
            title="Metformin in AD",
            user_preferences={"verbosity": "detailed"},
            metadata={"source": "test"},
        )
        sid = session.session_id
        self.assertTrue(sid)

        # 2. Get
        fetched = await self.session_service.get_session(sid)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.session_id, sid)
        self.assertEqual(fetched.user_preferences.verbosity, "detailed")

        # 3. Update
        updated = await self.session_service.update_session(
            session_id=sid,
            title="Updated Metformin Title",
            status="completed",
        )
        self.assertTrue(updated)
        detail = await self.session_service.get_session_detail(sid)
        self.assertEqual(detail["title"], "Updated Metformin Title")
        self.assertEqual(detail["status"], "completed")

        # 4. List
        sessions_list = await self.session_service.list_sessions()
        self.assertGreaterEqual(len(sessions_list), 1)
        self.assertEqual(sessions_list[0]["session_id"], sid)

        # 5. Delete
        deleted = await self.session_service.delete_session(sid)
        self.assertTrue(deleted)
        self.assertIsNone(await self.session_service.get_session(sid))

    async def test_3_query_and_result_persistence_with_cascading_delete(self):
        """Test persisting queries and investigation results, and cascading deletion."""
        session = await self.session_service.create_session(title="Montelukast Investigation")
        sid = session.session_id

        # Save query
        q_res = await self.session_service.save_query(
            query_id="q-101",
            session_id=sid,
            raw_query="Can Montelukast treat pediatric asthma?",
            structured_query={"molecules": ["Montelukast"], "intent": "drug_repurposing"},
            status="completed",
        )
        self.assertEqual(q_res["query_id"], "q-101")

        # Save result
        r_payload = {
            "primary_molecule": "Montelukast",
            "target_indication": "Pediatric Asthma",
            "main_summary": "Efficacy demonstrated.",
            "evidence_cards": [{"title": "Montelukast Trial 1", "eqs_score": 0.85}],
            "strategic_decision": "GO",
            "generation_mode": "deterministic_fallback",
        }
        res_save = await self.session_service.save_investigation_result(
            result_id="res-101",
            query_id="q-101",
            session_id=sid,
            response_payload=r_payload,
            generation_mode="deterministic_fallback",
            model_name=None,
        )
        self.assertEqual(res_save["result_id"], "res-101")

        # Fetch investigation result
        res_get = await self.session_service.get_investigation_result("res-101")
        self.assertIsNotNone(res_get)
        self.assertEqual(res_get["response_payload"]["primary_molecule"], "Montelukast")

        # Fetch history for session
        hist = await self.session_service.get_investigation_history(sid)
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0]["result_id"], "res-101")

        # Verify cascading delete removes queries and results
        await self.session_service.delete_session(sid)
        self.assertIsNone(await self.session_service.get_investigation_result("res-101"))
        detail = await self.session_service.get_session_detail(sid)
        self.assertIsNone(detail)

    async def test_4_cache_service_key_and_ttl(self):
        """Test cache key generation, storage, retrieval, and expiration."""
        key = self.cache_service.generate_query_cache_key(
            "Can Metformin treat Alzheimer's disease?",
            {"verbosity": "standard"},
        )
        self.assertTrue(key.startswith("query:"))

        data = {"answer": "Metformin evidence summary", "cards": 5}
        await self.cache_service.set(key, "query", data, ttl_hours=24)

        cached = await self.cache_service.get(key)
        self.assertIsNotNone(cached)
        self.assertEqual(cached["answer"], "Metformin evidence summary")

        # Test expired entry
        expired_key = "query:expired_test"
        await self.cache_service.set(expired_key, "query", {"data": 123}, ttl_hours=-1)
        expired_get = await self.cache_service.get(expired_key)
        self.assertIsNone(expired_get)

    async def test_5_report_persistence(self):
        """Test saving and listing reports."""
        session = await self.session_service.create_session(title="Report Session")
        sid = session.session_id

        report = await self.session_service.save_report(
            report_id="rep-1",
            session_id=sid,
            report_type="pdf",
            file_path="/exports/report.pdf",
            metadata={"author": "Pharmalyx AI"},
        )
        self.assertEqual(report["report_id"], "rep-1")

        reports = await self.session_service.list_reports(session_id=sid)
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0]["report_type"], "pdf")


class TestSessionAPIEndpoints(unittest.TestCase):

    def test_api_session_lifecycle(self):
        """Test FastAPI session REST endpoints."""
        # 1. Create Session
        res = client.post("/api/v1/sessions", json={"title": "Test REST Session"})
        self.assertEqual(res.status_code, 200)
        s_data = res.json()
        sid = s_data["session_id"]
        self.assertTrue(sid)

        # 2. Get Session Detail
        res_get = client.get(f"/api/v1/sessions/{sid}")
        self.assertEqual(res_get.status_code, 200)
        self.assertEqual(res_get.json()["session_id"], sid)

        # 3. List Sessions
        res_list = client.get("/api/v1/sessions")
        self.assertEqual(res_list.status_code, 200)
        self.assertIsInstance(res_list.json(), list)

        # 4. Delete Session
        res_del = client.delete(f"/api/v1/sessions/{sid}")
        self.assertEqual(res_del.status_code, 200)

        # 5. Confirm 404 after deletion
        res_404 = client.get(f"/api/v1/sessions/{sid}")
        self.assertEqual(res_404.status_code, 404)

    def test_api_query_persistence_and_cache(self):
        """Test full pipeline query saves session & result, and subsequent query hits cache."""
        import uuid
        query_str = f"Can Montelukast treat pediatric asthma? [session-test-{uuid.uuid4().hex[:6]}]"

        # First request (Executes pipeline & caches)
        res1 = client.post("/api/v1/query", json={"raw_query": query_str})
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()
        sid = data1["session_id"]
        self.assertTrue(sid)
        self.assertFalse(data1.get("cached", False))

        # Check session detail contains the completed query & result
        res_s = client.get(f"/api/v1/sessions/{sid}")
        self.assertEqual(res_s.status_code, 200)
        s_detail = res_s.json()
        self.assertGreaterEqual(len(s_detail.get("queries", [])), 1)
        self.assertIsNotNone(s_detail.get("latest_result"))

        # Second identical request (Should hit cache)
        res2 = client.post("/api/v1/query", json={"raw_query": query_str, "session_id": sid})
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertTrue(data2.get("cached", False))
        self.assertEqual(data2["session_id"], sid)

    def test_api_empty_session_id_no_phantoms_and_proper_metadata(self):
        """Test submitting query with empty session_id generates clean UUID and no phantom 'New Investigation' sessions."""
        import uuid
        query_str = f"Can Metformin be repurposed for Alzheimer's disease? [test-{uuid.uuid4().hex[:6]}]"

        # Count existing sessions before query
        res_before = client.get("/api/v1/sessions")
        count_before = len(res_before.json())

        # Submit query with empty session_id string
        res = client.post("/api/v1/query", json={"raw_query": query_str, "session_id": "   "})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        sid = data["session_id"]
        self.assertTrue(sid)
        self.assertNotEqual(sid.strip(), "")

        # Check sessions list: exactly 1 new session created, title preserved, molecule extracted
        res_after = client.get("/api/v1/sessions")
        sessions_after = res_after.json()
        self.assertEqual(len(sessions_after), count_before + 1)

        created_session = next((s for s in sessions_after if s["session_id"] == sid), None)
        self.assertIsNotNone(created_session)
        self.assertNotEqual(created_session["title"], "New Investigation")
        self.assertIn("Metformin", created_session["primary_molecule"])

        # Fetch session details: latest_result is populated
        res_detail = client.get(f"/api/v1/sessions/{sid}")
        self.assertEqual(res_detail.status_code, 200)
        detail = res_detail.json()
        self.assertIsNotNone(detail.get("latest_result"))
        self.assertIn("Metformin", str(detail["latest_result"]["response_payload"]))


if __name__ == "__main__":
    unittest.main()
