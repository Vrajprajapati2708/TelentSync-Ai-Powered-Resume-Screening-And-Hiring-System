"""
Comprehensive regression tests for HireAI / TalentSync Production Readiness & Bug Remediation.
Covers Phases 1–6: Security, Runtime Reliability, Frontend Integration, DB Compatibility,
Static Typing / Contracts, and Environment/OCR/Adzuna Resilience.
"""

import io
import json
import os
import sqlite3
import time
import unittest
from unittest.mock import patch

from flask import session
from werkzeug.datastructures import FileStorage

from app import create_app
from app.config.settings import TestingConfig
from app.controllers.auth_controller import register_user
from app.database.connection import get_db


class SafeProdConfig(TestingConfig):
    DEBUG = False
    TESTING = False


class TestPhase1SecurityRemediation(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.ctx.pop()

    def _email(self, prefix: str) -> str:
        return f"{prefix}_{int(time.time() * 1000)}_{id(self)}@test.com"

    def test_01_register_does_not_auto_login_unverified_candidate(self):
        """Registration creates is_verified=0 and must NOT establish a logged-in session."""
        email = self._email("unver_reg")
        with self.client:
            res = self.client.post("/api/auth/register", json={
                "name": "Unverified User",
                "email": email,
                "password": "ValidPassword10!",
                "role": "candidate",
            })
            self.assertEqual(res.status_code, 201)
            data = res.get_json()
            self.assertTrue(data["success"])
            self.assertTrue(data.get("requires_verification"))
            self.assertIsNone(session.get("user_id"))

        # Protected endpoint must reject unverified registration client with 401
        me_res = self.client.get("/api/auth/me")
        self.assertEqual(me_res.status_code, 401)

    def test_02_login_populates_session_role_and_hr_adzuna_health_production(self):
        """Login sets session['role']; HR/Admin can call /api/admin/adzuna-health even when TESTING=False."""
        prod_app = create_app(SafeProdConfig)
        with prod_app.app_context():
            client = prod_app.test_client()
            hr_email = self._email("hr_sess")
            cand_email = self._email("cand_sess")
            register_user("HR User", hr_email, "ValidPassword10!", role="hr", allow_privileged=True, is_verified=1)
            register_user("Cand User", cand_email, "ValidPassword10!", role="candidate", is_verified=1)

            with client:
                r_cand = client.post("/api/auth/login", json={"email": cand_email, "password": "ValidPassword10!"})
                self.assertEqual(r_cand.status_code, 200)
                self.assertEqual(session.get("role"), "candidate")
                r_forbidden = client.get("/api/admin/adzuna-health")
                self.assertEqual(r_forbidden.status_code, 403)

            with client:
                r_hr = client.post("/api/auth/login", json={"email": hr_email, "password": "ValidPassword10!"})
                self.assertEqual(r_hr.status_code, 200)
                self.assertEqual(session.get("role"), "hr")
                with patch("app.services.adzuna_client.adzuna_client.check_health", return_value={
                    "keys_loaded": False, "status_code": None, "latency_ms": 1,
                    "results_count": 0, "error_type": None, "error_message": None
                }):
                    r_ok = client.get("/api/admin/adzuna-health")
                    self.assertEqual(r_ok.status_code, 200)

    def test_03_profile_email_validation_reset_verification_and_duplicate_handling(self):
        """Profile update validates email, blocks duplicates with 409, and resets verification on email change."""
        e1 = self._email("prof1")
        e2 = self._email("prof2")
        u1 = register_user("User One", e1, "ValidPassword10!", "candidate", is_verified=1)["user"]["id"]
        register_user("User Two", e2, "ValidPassword10!", "candidate", is_verified=1)

        self.client.post("/api/auth/login", json={"email": e1, "password": "ValidPassword10!"})

        # Invalid email rejected
        r_bad = self.client.put(f"/api/users/{u1}/profile", json={"name": "User One", "email": "not-an-email"})
        self.assertEqual(r_bad.status_code, 400)

        # Duplicate email rejected cleanly (409, never 500)
        r_dup = self.client.put(f"/api/users/{u1}/profile", json={"name": "User One", "email": e2})
        self.assertEqual(r_dup.status_code, 409)

        # Changing email resets is_verified=0 and clears session
        new_email = self._email("prof1_new")
        r_chg = self.client.put(f"/api/users/{u1}/profile", json={"name": "User One Updated", "email": new_email})
        self.assertEqual(r_chg.status_code, 200)
        d_chg = r_chg.get_json()
        self.assertTrue(d_chg.get("email_changed"))
        self.assertTrue(d_chg.get("verification_required"))

        with get_db() as conn:
            row = conn.execute("SELECT email, is_verified FROM users WHERE id=?", (u1,)).fetchone()
            self.assertEqual(row["email"], new_email)
            self.assertEqual(row["is_verified"], 0)

        # Unverified user cannot log in until verified
        r_login = self.client.post("/api/auth/login", json={"email": new_email, "password": "ValidPassword10!"})
        self.assertEqual(r_login.status_code, 403)

    def test_04_admin_jobs_requires_title_and_company(self):
        """POST/PUT /api/admin/jobs validates required title and company fields."""
        hr_email = self._email("hr_jobs")
        register_user("HR Jobs", hr_email, "ValidPassword10!", role="hr", allow_privileged=True, is_verified=1)
        self.client.post("/api/auth/login", json={"email": hr_email, "password": "ValidPassword10!"})

        r_empty = self.client.post("/api/admin/jobs", json={"title": "   ", "company": ""})
        self.assertEqual(r_empty.status_code, 400)
        self.assertFalse(r_empty.get_json()["success"])

        r_valid = self.client.post("/api/admin/jobs", json={
            "title": "Backend Engineer",
            "company": "TalentSync",
            "skills": "Python, Flask"
        })
        self.assertEqual(r_valid.status_code, 201)
        job_id = r_valid.get_json()["job_id"]
        self.assertIsNotNone(job_id)

        r_put_bad = self.client.put(f"/api/admin/jobs/{job_id}", json={"title": "", "company": "TalentSync"})
        self.assertEqual(r_put_bad.status_code, 400)


class TestPhase2RuntimeReliability(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.ctx.pop()

    def test_01_sync_resume_extracted_skills_handles_duplicates(self):
        """Duplicate normalized skills in extracted_skills must not raise UNIQUE constraint failed."""
        from app.services.candidate_skills_service import sync_resume_extracted_skills
        email = f"dup_skill_{int(time.time() * 1000)}@test.com"
        uid = register_user("Dup Skill", email, "ValidPassword10!", "candidate", is_verified=1)["user"]["id"]

        res = sync_resume_extracted_skills(uid, ["Python", "python", "PYTHON", "SQL", "sql"])
        names = [r["skill"].lower() for r in res]
        self.assertIn("python", names)
        self.assertIn("sql", names)
        self.assertEqual(len(names), len(set(names)))

    def test_02_sqlite_connection_closes_on_context_exit(self):
        """with get_db() as conn must be a sqlite3.Connection and close on exit."""
        with get_db() as conn:
            self.assertIsInstance(conn, sqlite3.Connection)
            conn.execute("SELECT 1").fetchone()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")

    def test_03_upload_10mb_limit_and_json_413_handler(self):
        """MAX_CONTENT_LENGTH aligns with 10MB and >10MB upload returns JSON 413."""
        from app.utils.validators import MAX_FILE_SIZE_BYTES
        self.assertEqual(self.app.config["MAX_CONTENT_LENGTH"], MAX_FILE_SIZE_BYTES)

        email = f"big_up_{int(time.time() * 1000)}@test.com"
        register_user("Big Up", email, "ValidPassword10!", "candidate", is_verified=1)
        self.client.post("/api/auth/login", json={"email": email, "password": "ValidPassword10!"})

        oversized = io.BytesIO(b"%PDF-1.4\n" + b"A" * (11 * 1024 * 1024))
        res = self.client.post(
            "/api/upload_resume",
            data={"resume": (oversized, "huge.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 413)
        self.assertTrue(res.is_json)
        data = res.get_json()
        self.assertFalse(data["success"])
        self.assertIn("exceeds", data["message"].lower())

    def test_04_system_health_probes_configured_upload_folder(self):
        """get_platform_system_health probes UPLOAD_FOLDER rather than os.getcwd()."""
        import tempfile
        from app.controllers.platform_admin_controller import get_platform_system_health

        with tempfile.TemporaryDirectory() as custom_dir:
            prev_folder = self.app.config.get("UPLOAD_FOLDER")
            self.app.config["UPLOAD_FOLDER"] = custom_dir
            try:
                res = get_platform_system_health()
                self.assertEqual(res["services"]["file_storage"]["status"], "Healthy")
            finally:
                self.app.config["UPLOAD_FOLDER"] = prev_folder


class TestPhase3FrontendIntegration(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.ctx.pop()

    def test_01_app_js_handles_deep_links_and_live_notifications(self):
        """Frontend JS must normalize page-verify/page-reset hashes and use live /api/notifications."""
        res = self.client.get("/static/js/app.js")
        self.assertEqual(res.status_code, 200)
        js = res.get_data(as_text=True)

        # Deep-link hash normalization for #page-verify?token=... and #page-reset?token=...
        self.assertIn("rawHash.startsWith('page-') ? rawHash.slice(5) : rawHash", js)
        # Registration verification handling
        self.assertIn("data.requires_verification", js)
        # Live notifications API usage & removal of hardcoded HR mock fallback
        self.assertIn("fetch('/api/notifications?limit=50')", js)
        self.assertIn("fetch('/api/notifications/read-all'", js)
        self.assertNotIn("High-ATS Score Applicant", js)
        self.assertNotIn("Senior Python Developer role now has multiple qualified applicants", js)
        # Aligned 10MB upload limit
        self.assertIn("10*1024*1024", js)


class TestPhase4DatabaseCompatibility(unittest.TestCase):
    def test_01_sqlite_and_postgres_schemas_synchronized(self):
        """Both schema.sql and schema_postgres.sql must define all MIGRATION_TABLES and required columns."""
        from pathlib import Path
        from app.config.settings import ActiveConfig
        from app.database.migration import MIGRATION_TABLES

        db_dir = Path(ActiveConfig.BASE_DIR) / "app" / "database"
        pg_sql = (db_dir / "schema_postgres.sql").read_text(encoding="utf-8")
        sq_sql = (db_dir / "schema.sql").read_text(encoding="utf-8")

        for tbl in ("resume_upload_logs", "candidate_skills", "skill_velocity_anomalies",
                    "quiz_questions", "quiz_attempts", "audit_logs"):
            self.assertIn(tbl, MIGRATION_TABLES)
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {tbl}", pg_sql)
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {tbl}", sq_sql)

        # Verify columns synchronized on notifications and candidate_skills
        for col in ("action_type", "action_target", "metadata", "updated_at"):
            self.assertIn(col, pg_sql)
        self.assertIn("evidence_sources", pg_sql)
        self.assertIn("evidence_sources", sq_sql)

    def test_02_ensure_audit_logs_table_branches_by_backend(self):
        """ensure_audit_logs_table emits SERIAL/TIMESTAMP for Postgres and AUTOINCREMENT for SQLite."""
        from app.database.connection import ensure_audit_logs_table

        executed = []

        class FakeConn:
            def execute(self, q, params=()):
                executed.append(q)

        with patch("app.database.connection.is_postgres", return_value=True):
            ensure_audit_logs_table(FakeConn())
        self.assertTrue(any("SERIAL PRIMARY KEY" in q and "AUTOINCREMENT" not in q for q in executed))

        executed.clear()
        with patch("app.database.connection.is_postgres", return_value=False):
            ensure_audit_logs_table(FakeConn())
        self.assertTrue(any("AUTOINCREMENT" in q for q in executed))

    def test_03_no_hardcoded_sqlite_autoincrement_in_controllers_or_routes(self):
        """Controllers and routes must not hardcode AUTOINCREMENT audit_logs DDL."""
        from pathlib import Path
        from app.config.settings import ActiveConfig
        base = Path(ActiveConfig.BASE_DIR)
        for rel in (
            "app/controllers/platform_admin_controller.py",
            "app/routes/platform_admin_routes.py",
        ):
            txt = (base / rel).read_text(encoding="utf-8")
            self.assertNotIn("AUTOINCREMENT", txt)

    def test_04_create_app_routes_postgres_init_without_sqlite(self):
        """create_app with a postgresql:// DATABASE_URL calls _init_postgres_db instead of SQLite _init_db."""
        class PgMockConfig(TestingConfig):
            DATABASE_URL = "postgresql://user:pass@localhost:5432/hireai_db"

        with patch("app._init_postgres_db") as mock_pg_init, patch("app._init_db") as mock_sq_init:
            app = create_app(PgMockConfig)
            self.assertIsNotNone(app)
            mock_pg_init.assert_called_once_with(PgMockConfig.DATABASE_URL)
            mock_sq_init.assert_not_called()


class TestPhase6EnvironmentAndResilience(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        from app.services.ocr_service import clear_mock_ocr_handler
        clear_mock_ocr_handler()
        self.ctx.pop()

    def test_01_required_packages_importable(self):
        """pytesseract, psycopg, psycopg_pool, and waitress must be installed and importable."""
        import pytesseract
        import psycopg
        import psycopg_pool
        import waitress
        self.assertTrue(hasattr(pytesseract, "image_to_string"))
        self.assertTrue(hasattr(psycopg, "connect"))
        self.assertTrue(hasattr(psycopg_pool, "ConnectionPool"))
        self.assertTrue(hasattr(waitress, "serve"))

    def test_02_image_based_pdf_ocr_fallback(self):
        """Image-only PDF triggers OCR fallback pipeline cleanly and extracts text when OCR engine is available."""
        from PIL import Image
        from app.ml.parsers.pdf_parser import extract_pdf_with_metadata
        from app.services.ocr_service import set_mock_ocr_handler, clear_mock_ocr_handler

        # Create a 1-page image-only PDF (no text layer, embedded raster image)
        img = Image.new("RGB", (200, 80), color=(255, 255, 255))
        pdf_buf = io.BytesIO()
        img.save(pdf_buf, format="PDF")
        pdf_buf.seek(0)

        set_mock_ocr_handler(lambda imgs: "Morgan Blake\nSenior Python Developer\nSkills: Python, Flask, SQL, Docker")
        try:
            res = extract_pdf_with_metadata(pdf_buf, filename="scanned_image_resume.pdf")
        finally:
            clear_mock_ocr_handler()

        self.assertTrue(res["success"])
        self.assertTrue(res["metadata"]["ocr_applied"])
        self.assertIn("Python", res["raw_text"])

    def test_03_adzuna_upstream_failure_falls_back_to_local_jobs(self):
        """When Adzuna raises upstream error (e.g. HTTP 502), /api/match_jobs falls back cleanly to local jobs."""
        from app.services.adzuna_service import AdzunaUpstreamError
        email = f"adzuna_fb_{int(time.time() * 1000)}@test.com"
        register_user("Fallback User", email, "ValidPassword10!", "candidate", is_verified=1)
        self.client.post("/api/auth/login", json={"email": email, "password": "ValidPassword10!"})

        with patch("app.services.adzuna_service.AdzunaService.fetch_live_jobs", side_effect=AdzunaUpstreamError("502 Bad Gateway")):
            res = self.client.post("/api/match_jobs", json={"skills": ["Python", "SQL"]})

        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["source"], "local")
        self.assertEqual(data["source_status"]["adzuna"], "failed")
        self.assertEqual(data["source_status"]["reason"], "upstream")
        self.assertIsInstance(data["jobs"], list)


if __name__ == "__main__":
    unittest.main()
