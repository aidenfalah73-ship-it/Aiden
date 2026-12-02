import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


class FitmentEvidenceRegistryV078Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "fitment-evidence.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text())
        conn.executescript((root / "migrations_007_auth_accounts.sql").read_text())
        conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text())
        conn.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text())
        migration = (root / "migrations_015_vehicle_fitment_evidence_registry.sql").read_text()
        conn.executescript(migration)
        conn.executescript(migration)  # idempotency
        now = int(time.time())
        users = {}
        for role in ("admin", "technician"):
            users[role] = conn.execute(
                "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                (f"{role}@fitment.test", role, "unused", role, "active", now, now),
            ).lastrowid
        cls.source_id = conn.execute(
            "INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
            ("OEM wiring manual", "OEM", "oem_wiring", "https://example.invalid/manual"),
        ).lastrowid
        conn.commit(); conn.close()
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
                token = main._issue_session(db, user, "fitment evidence tests")["access_token"]
                cls.headers[role] = {"Authorization": "Bearer " + token}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        with main.db() as conn:
            conn.execute("DELETE FROM vehicle_fitment_evidence")
            self.source_id = conn.execute(
                "INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
                (f"OEM wiring manual {time.time_ns()}", "OEM", "oem_wiring", "https://example.invalid/manual"),
            ).lastrowid

    def payload(self):
        return {
            "make_name": "Toyota", "model_name": "Corolla", "model_year": 2005,
            "engine_code": "1ZZ-FE", "market_code": "GCC", "chassis_code": "ZZE121",
            "diagram_ref": "EWD-COROLLA-2005", "diagram_revision": "2005-10",
            "source_id": self.source_id, "source_page_ref": "page 12 / sheet 3",
            "evidence_summary": "Document explicitly identifies this chassis and engine scope.",
        }

    def test_admin_submission_is_pending_and_not_publishable(self):
        r = self.client.post("/v1/admin/vehicle-fitment-evidence", headers=self.headers["admin"], json=self.payload())
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["status"], "pending_review")
        self.assertFalse(r.json()["technical_data_allowed"])
        with main.db() as conn:
            row = conn.execute("SELECT review_state,reviewed_by,reviewed_at FROM vehicle_fitment_evidence WHERE evidence_id=?", (r.json()["evidence_id"],)).fetchone()
            audit_count = conn.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='vehicle_fitment_evidence' AND entity_id=? AND action='insert'", (r.json()["evidence_id"],)).fetchone()[0]
        self.assertEqual(tuple(row), ("pending_review", None, None))
        self.assertEqual(audit_count, 1)

    def test_technician_cannot_submit_registry_evidence(self):
        r = self.client.post("/v1/admin/vehicle-fitment-evidence", headers=self.headers["technician"], json=self.payload())
        self.assertEqual(r.status_code, 403)

    def test_duplicate_evidence_is_rejected(self):
        first = self.client.post("/v1/admin/vehicle-fitment-evidence", headers=self.headers["admin"], json=self.payload())
        self.assertEqual(first.status_code, 201)
        second = self.client.post("/v1/admin/vehicle-fitment-evidence", headers=self.headers["admin"], json=self.payload())
        self.assertEqual(second.status_code, 409)

    def test_inactive_source_cannot_support_submission(self):
        with main.db() as conn:
            conn.execute("UPDATE source_documents SET source_state='withdrawn' WHERE source_id=?", (self.source_id,))
        r = self.client.post("/v1/admin/vehicle-fitment-evidence", headers=self.headers["admin"], json=self.payload())
        self.assertEqual(r.status_code, 409)

    def test_client_cannot_turn_pending_evidence_into_applicability_approval(self):
        with main.db() as conn:
            conn.execute("UPDATE source_documents SET source_state='active' WHERE source_id=?", (self.source_id,))
        self.client.post("/v1/admin/vehicle-fitment-evidence", headers=self.headers["admin"], json=self.payload())
        check = {
            "make": "Toyota", "model": "Corolla", "year": 2005, "engine_code": "1ZZ-FE",
            "market_code": "GCC", "chassis_code": "ZZE121", "vin_identity_verified": True,
            "exact_wiring_diagram_ref": "EWD-COROLLA-2005", "exact_wiring_diagram_verified": True,
        }
        r = self.client.post("/v1/vehicle/applicability/check", headers=self.headers["admin"], json=check)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["technical_data_allowed"])
        self.assertIn("SERVER_APPROVED_FITMENT_REGISTRY_NOT_AVAILABLE", r.json()["blockers"])

    def test_migration_records_version_once(self):
        with main.db() as conn:
            count = conn.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=15").fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
