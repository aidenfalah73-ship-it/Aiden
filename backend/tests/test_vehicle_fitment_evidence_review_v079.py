import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


class FitmentEvidenceReviewV079Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "fitment-evidence-review.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text())
        for migration_name in (
            "migrations_007_auth_accounts.sql",
            "migrations_013_catalog_withdrawal_feed.sql",
            "migrations_014_refresh_retry_recovery.sql",
            "migrations_015_vehicle_fitment_evidence_registry.sql",
            "migrations_016_vehicle_fitment_evidence_withdrawal.sql",
        ):
            conn.executescript((root / migration_name).read_text())
        # The new migration is intentionally safe to apply more than once.
        conn.executescript((root / "migrations_016_vehicle_fitment_evidence_withdrawal.sql").read_text())
        now = int(time.time())
        users = {}
        for role, email in (
            ("admin", "submitter@fitment-review.test"),
            ("admin", "reviewer@fitment-review.test"),
            ("technician", "tech@fitment-review.test"),
        ):
            users[email] = conn.execute(
                "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                (email, email.split("@")[0], "unused", role, "active", now, now),
            ).lastrowid
        cls.user_ids = {email.split("@")[0]: uid for email, uid in users.items()}
        conn.commit()
        conn.close()

        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = "test-only-jwt-secret-32-bytes-minimum!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        main._hits.clear()
        cls.client = TestClient(main.app)
        cls.headers = {}
        with main.db() as db:
            for email, uid in users.items():
                user = dict(db.execute("SELECT * FROM app_users WHERE user_id=?", (uid,)).fetchone())
                token = main._issue_session(db, user, "fitment evidence review tests")["access_token"]
                cls.headers[email.split("@")[0]] = {"Authorization": "Bearer " + token}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        with main.db() as conn:
            conn.execute("DELETE FROM vehicle_fitment_evidence_withdrawals")
            conn.execute("DELETE FROM change_log WHERE entity_table='vehicle_fitment_evidence'")
            conn.execute("DELETE FROM vehicle_fitment_evidence")

    def create_pending(self):
        with main.db() as conn:
            source_id = conn.execute(
                "INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
                (f"OEM wiring manual {time.time_ns()}", "OEM", "oem_wiring", "https://example.invalid/ewd"),
            ).lastrowid
        payload = {
            "make_name": "Toyota", "model_name": "Corolla", "model_year": 2005,
            "engine_code": "1ZZ-FE", "market_code": "GCC", "chassis_code": "ZZE121",
            "diagram_ref": "EWD-COROLLA-2005", "diagram_revision": "2005-10",
            "source_id": source_id, "source_page_ref": "page 12 / sheet 3",
            "evidence_summary": "Document explicitly identifies this chassis and engine scope.",
        }
        response = self.client.post(
            "/v1/admin/vehicle-fitment-evidence", headers=self.headers["submitter"], json=payload
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["evidence_id"], source_id

    def decision(self, evidence_id, action, reason="OEM source and exact scope reviewed"):
        return self.client.post(
            f"/v1/admin/vehicle-fitment-evidence/{evidence_id}/{action}",
            headers=self.headers["reviewer"], json={"reason": reason},
        )

    def test_queue_is_admin_only_paginated_and_pending_by_default(self):
        evidence_id, _ = self.create_pending()
        admin = self.client.get("/v1/admin/vehicle-fitment-evidence/review-queue",
                                headers=self.headers["reviewer"])
        self.assertEqual(admin.status_code, 200, admin.text)
        self.assertTrue(admin.json()["read_only"])
        self.assertEqual(admin.json()["total"], 1)
        self.assertEqual(admin.json()["items"][0]["evidence_id"], evidence_id)
        detail = self.client.get(f"/v1/admin/vehicle-fitment-evidence/{evidence_id}",
                                 headers=self.headers["reviewer"])
        self.assertEqual(detail.status_code, 200, detail.text)
        self.assertEqual(detail.json()["review_state"], "pending_review")
        self.assertFalse(detail.json()["technical_data_allowed"])
        tech = self.client.get("/v1/admin/vehicle-fitment-evidence/review-queue",
                               headers=self.headers["tech"])
        self.assertEqual(tech.status_code, 403)

    def test_submitter_cannot_approve_own_evidence(self):
        evidence_id, _ = self.create_pending()
        response = self.client.post(
            f"/v1/admin/vehicle-fitment-evidence/{evidence_id}/approve",
            headers=self.headers["submitter"],
            json={"reason": "I submitted and now approve this"},
        )
        self.assertEqual(response.status_code, 409, response.text)
        with main.db() as conn:
            state = conn.execute("SELECT review_state FROM vehicle_fitment_evidence WHERE evidence_id=?",
                                 (evidence_id,)).fetchone()[0]
        self.assertEqual(state, "pending_review")

    def test_independent_admin_approval_records_reviewer_and_audit(self):
        evidence_id, _ = self.create_pending()
        response = self.decision(evidence_id, "approve")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["review_state"], "approved")
        self.assertFalse(response.json()["technical_data_allowed"])
        with main.db() as conn:
            row = conn.execute("SELECT review_state,reviewed_by,reviewed_at,review_reason,submitted_by FROM vehicle_fitment_evidence WHERE evidence_id=?",
                               (evidence_id,)).fetchone()
            audit = conn.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='vehicle_fitment_evidence' AND entity_id=? AND action='publish'",
                                 (evidence_id,)).fetchone()[0]
        self.assertEqual(row[0], "approved")
        self.assertEqual(row[1], self.user_ids["reviewer"])
        self.assertNotEqual(row[1], row[4])
        self.assertIsNotNone(row[2])
        self.assertEqual(row[3], "OEM source and exact scope reviewed")
        self.assertEqual(audit, 1)

    def test_rejection_preserves_evidence_scope_and_reason(self):
        evidence_id, _ = self.create_pending()
        with main.db() as conn:
            before = tuple(conn.execute("SELECT make_name,model_name,model_year,engine_code,diagram_ref,evidence_summary FROM vehicle_fitment_evidence WHERE evidence_id=?",
                                        (evidence_id,)).fetchone())
        response = self.decision(evidence_id, "reject", "Source does not prove this chassis scope")
        self.assertEqual(response.status_code, 200, response.text)
        with main.db() as conn:
            after = conn.execute("SELECT make_name,model_name,model_year,engine_code,diagram_ref,evidence_summary,review_state,review_reason FROM vehicle_fitment_evidence WHERE evidence_id=?",
                                 (evidence_id,)).fetchone()
        self.assertEqual(tuple(after[:6]), before)
        self.assertEqual(after[6], "rejected")
        self.assertEqual(after[7], "Source does not prove this chassis scope")

    def test_approval_requires_active_source(self):
        evidence_id, source_id = self.create_pending()
        with main.db() as conn:
            conn.execute("UPDATE source_documents SET source_state='withdrawn' WHERE source_id=?", (source_id,))
        response = self.decision(evidence_id, "approve")
        self.assertEqual(response.status_code, 409, response.text)

    def test_withdrawal_is_admin_audited_and_immutable(self):
        evidence_id, _ = self.create_pending()
        approved = self.decision(evidence_id, "approve")
        self.assertEqual(approved.status_code, 200, approved.text)
        withdrawn = self.decision(evidence_id, "withdraw", "Diagram revision found to be incorrect")
        self.assertEqual(withdrawn.status_code, 200, withdrawn.text)
        self.assertEqual(withdrawn.json()["review_state"], "withdrawn")
        with main.db() as conn:
            meta = conn.execute("SELECT withdrawal_reason FROM vehicle_fitment_evidence_withdrawals WHERE evidence_id=?",
                                (evidence_id,)).fetchone()
            audit = conn.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='vehicle_fitment_evidence' AND entity_id=? AND action='retire'",
                                 (evidence_id,)).fetchone()[0]
            state = conn.execute("SELECT review_state FROM vehicle_fitment_evidence WHERE evidence_id=?",
                                 (evidence_id,)).fetchone()[0]
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE vehicle_fitment_evidence_withdrawals SET withdrawal_reason='changed reason' WHERE evidence_id=?",
                             (evidence_id,))
        self.assertEqual(meta[0], "Diagram revision found to be incorrect")
        self.assertEqual(audit, 1)
        self.assertEqual(state, "withdrawn")
        again = self.decision(evidence_id, "withdraw", "Trying to withdraw twice")
        self.assertEqual(again.status_code, 409)

    def test_approved_evidence_does_not_unlock_technical_datasets(self):
        evidence_id, _ = self.create_pending()
        self.assertEqual(self.decision(evidence_id, "approve").status_code, 200)
        check = {
            "make": "Toyota", "model": "Corolla", "year": 2005, "engine_code": "1ZZ-FE",
            "market_code": "GCC", "chassis_code": "ZZE121", "vin_identity_verified": True,
            "exact_wiring_diagram_ref": "EWD-COROLLA-2005", "exact_wiring_diagram_verified": True,
        }
        response = self.client.post("/v1/vehicle/applicability/check",
                                    headers=self.headers["reviewer"], json=check)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["technical_data_allowed"])
        self.assertIn("SERVER_APPROVED_FITMENT_REGISTRY_NOT_AVAILABLE", response.json()["blockers"])

    def test_missing_detail_and_non_admin_actions_are_rejected(self):
        missing = self.client.get("/v1/admin/vehicle-fitment-evidence/99999",
                                  headers=self.headers["reviewer"])
        self.assertEqual(missing.status_code, 404)
        evidence_id, _ = self.create_pending()
        forbidden = self.client.post(
            f"/v1/admin/vehicle-fitment-evidence/{evidence_id}/approve",
            headers=self.headers["tech"], json={"reason": "Technician must not approve"},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_blank_review_reason_is_rejected(self):
        evidence_id, _ = self.create_pending()
        response = self.client.post(
            f"/v1/admin/vehicle-fitment-evidence/{evidence_id}/reject",
            headers=self.headers["reviewer"], json={"reason": "        "},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
