import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


class AdminDtcReviewQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "dtc-review.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_002_evidence_corrections.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        now = int(time.time())
        users = {}
        for role in ("admin", "technician"):
            users[role] = conn.execute(
                "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                (f"{role}@dtc.test", role, "unused", role, "active", now, now),
            ).lastrowid
        src = conn.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
                           ("OEM DTC manual", "Test OEM", "oem_manual", "https://example.invalid/dtc")).lastrowid
        make = conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('Review Motors')").lastrowid
        model = conn.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?, 'Model R')", (make,)).lastrowid
        config = conn.execute("INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
                              (model, 2021, "EU", "Base", "R21", "pending_review", src)).lastrowid
        cls.catalog_id = conn.execute("INSERT INTO dtc_catalog(code,code_scope,system_name,title,interpretation,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",
            ("P1234", "generic", "Engine", "Test code", "Test interpretation", "medium", "pending_review", src)).lastrowid
        cls.fitment_id = conn.execute("INSERT INTO dtc_fitments(dtc_id,configuration_id,symptoms_note,enable_conditions,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (cls.catalog_id, config, "Symptom note", "Enable condition", "medium", "pending_review", src)).lastrowid
        cls.step_id = conn.execute("INSERT INTO dtc_diagnostic_steps(dtc_fitment_id,step_order,procedure_text,expected_result,interpretation,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",
            (cls.fitment_id, 1, "Inspect according to OEM procedure", "OEM-specified result", "Interpret per manual", "medium", "pending_review", src)).lastrowid
        conn.commit(); conn.close()
        cls.catalog_id = cls.catalog_id
        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = "test-only-jwt-secret-32-bytes-minimum!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        main._hits.clear()
        cls.client = TestClient(main.app)
        cls.headers = {}
        with main.db() as db:
            for role, uid in users.items():
                user = dict(db.execute("SELECT * FROM app_users WHERE user_id=?", (uid,)).fetchone())
                token = main._issue_session(db, user, "DTC review queue tests")["access_token"]
                cls.headers[role] = {"Authorization": "Bearer " + token}

    def setUp(self):
        # Each test starts from the same pending review state.
        with main.db() as conn:
            conn.execute("UPDATE dtc_catalog SET review_state='pending_review' WHERE dtc_id=?", (self.catalog_id,))
            conn.execute("UPDATE dtc_fitments SET review_state='pending_review' WHERE dtc_fitment_id=?", (self.fitment_id,))
            conn.execute("UPDATE dtc_diagnostic_steps SET review_state='pending_review' WHERE step_id=?", (self.step_id,))
            conn.execute("DELETE FROM change_log WHERE entity_id IN (?,?,?)", (self.catalog_id, self.fitment_id, self.step_id))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_queue_lists_pending_catalog_fitment_and_step(self):
        r = self.client.get("/v1/admin/dtc/review-queue", headers=self.headers["admin"])
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["total"], 3)
        self.assertEqual({x["entity_type"] for x in body["items"]}, {"catalog", "fitment", "step"})
        self.assertTrue(body["read_only"])

    def test_code_filter_and_pagination(self):
        r = self.client.get("/v1/admin/dtc/review-queue?entity_type=fitment&code=p1234&limit=1&offset=0",
                            headers=self.headers["admin"])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["total"], 1)
        self.assertEqual(r.json()["items"][0]["code"], "P1234")

    def test_non_admin_is_forbidden(self):
        r = self.client.get("/v1/admin/dtc/review-queue", headers=self.headers["technician"])
        self.assertEqual(r.status_code, 403)

    def test_detail_includes_vehicle_and_source_scope(self):
        r = self.client.get(f"/v1/admin/dtc/review-queue/fitment/{self.fitment_id}",
                            headers=self.headers["admin"])
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["make_name"], "Review Motors")
        self.assertEqual(body["model_name"], "Model R")
        self.assertEqual(body["source_title"], "OEM DTC manual")
        self.assertTrue(body["read_only"])

    def test_fitment_cannot_be_approved_before_catalog(self):
        r = self.client.post(f"/v1/admin/dtc/review-queue/fitment/{self.fitment_id}/approve",
                             headers=self.headers["admin"], json={"reason": "Parent catalog is not approved"})
        self.assertEqual(r.status_code, 409, r.text)

    def test_catalog_approval_publishes_and_audits(self):
        r = self.client.post(f"/v1/admin/dtc/review-queue/catalog/{self.catalog_id}/approve",
                             headers=self.headers["admin"], json={"reason": "Source checked against OEM manual"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["published"])
        with main.db() as conn:
            state = conn.execute("SELECT review_state FROM dtc_catalog WHERE dtc_id=?", (self.catalog_id,)).fetchone()[0]
            audit = conn.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='dtc_catalog' AND entity_id=? AND action='publish'", (self.catalog_id,)).fetchone()[0]
        self.assertEqual(state, "approved")
        self.assertEqual(audit, 1)

    def test_fitment_and_step_require_parent_approval(self):
        self.client.post(f"/v1/admin/dtc/review-queue/catalog/{self.catalog_id}/approve",
                         headers=self.headers["admin"], json={"reason": "Catalog source verified"})
        fit = self.client.post(f"/v1/admin/dtc/review-queue/fitment/{self.fitment_id}/approve",
                               headers=self.headers["admin"], json={"reason": "Vehicle applicability verified"})
        self.assertEqual(fit.status_code, 200, fit.text)
        step = self.client.post(f"/v1/admin/dtc/review-queue/step/{self.step_id}/approve",
                                headers=self.headers["admin"], json={"reason": "Procedure source verified"})
        self.assertEqual(step.status_code, 200, step.text)

    def test_reject_keeps_technical_content_and_is_audited(self):
        r = self.client.post(f"/v1/admin/dtc/review-queue/catalog/{self.catalog_id}/reject",
                             headers=self.headers["admin"], json={"reason": "Source does not match market scope"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["technical_content_unchanged"])
        with main.db() as conn:
            row = conn.execute("SELECT title,interpretation,review_state FROM dtc_catalog WHERE dtc_id=?", (self.catalog_id,)).fetchone()
        self.assertEqual(tuple(row), ("Test code", "Test interpretation", "rejected"))

    def test_non_admin_cannot_approve(self):
        r = self.client.post(f"/v1/admin/dtc/review-queue/catalog/{self.catalog_id}/approve",
                             headers=self.headers["technician"], json={"reason": "Trying without admin role"})
        self.assertEqual(r.status_code, 403)

    def test_unknown_or_non_pending_record_is_not_exposed(self):
        missing = self.client.get("/v1/admin/dtc/review-queue/catalog/9999", headers=self.headers["admin"])
        self.assertEqual(missing.status_code, 404)
        invalid_type = self.client.get("/v1/admin/dtc/review-queue/unknown/1", headers=self.headers["admin"])
        self.assertEqual(invalid_type.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
