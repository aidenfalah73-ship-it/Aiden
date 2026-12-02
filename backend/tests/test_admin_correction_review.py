import json
import sqlite3
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


class AdminCorrectionReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "review.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_002_evidence_corrections.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_008_admin_correction_review.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_009_unique_pending_correction.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        now = int(time.time())
        users = {}
        for role in ("admin", "technician", "standard_user"):
            email = f"{role}@review.test"
            uid = conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                               (email, role, "not-used", role, "active", now, now)).lastrowid
            users[role] = uid
        source1 = conn.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
                               ("OEM wiring manual", "Vehicle maker", "oem_wiring", "https://example.invalid/manual")).lastrowid
        source2 = conn.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
                               ("Updated OEM service manual", "Vehicle maker", "oem_manual", "https://example.invalid/manual-v2")).lastrowid
        make = conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('Test Motors')").lastrowid
        model = conn.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?, 'Model X')", (make,)).lastrowid
        config = conn.execute("INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
                              (model, 2020, "US", "Base", "E20", "approved", source1)).lastrowid
        box = conn.execute("INSERT INTO fuse_boxes(configuration_id,box_name,location_type,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
                           (config, "Engine bay", "engine_bay", "high", "approved", source1)).lastrowid
        cls.fuse_id = conn.execute("INSERT INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,function_text,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",
                                   (box, "F01", "F1", 10.0, "Fuel system", "high", "approved", source1)).lastrowid
        conn.commit(); conn.close()
        cls.source1, cls.source2 = source1, source2
        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = "test-only-jwt-secret-32-bytes-minimum!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        main._hits.clear()
        cls.client = TestClient(main.app)
        cls.headers = {}
        with main.db() as db:
            for role in users:
                user = dict(db.execute("SELECT * FROM app_users WHERE user_id=?", (users[role],)).fetchone())
                token = main._issue_session(db, user, "admin review tests")["access_token"]
                cls.headers[role] = {"Authorization": "Bearer " + token}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        with main.db() as db:
            db.execute("DELETE FROM correction_proposals")
            db.execute("DELETE FROM change_log")
            db.execute("UPDATE fuse_positions SET amperage_a=10.0,source_id=?,review_state='approved' WHERE fuse_position_id=?",
                       (self.source1, self.fuse_id))

    def create_proposal(self, old=10.0, new=15.0):
        return self.client.post("/v1/corrections/proposals", headers=self.headers["technician"], json={
            "target_table": "fuse_positions", "target_record_id": self.fuse_id,
            "field_path": "amperage_a", "old_value": old, "proposed_new_value": new,
            "source_id": self.source2, "reason": "New OEM revision confirms this rating"
        })

    def test_technician_can_list_registered_sources_with_provenance(self):
        r = self.client.get("/v1/sources?limit=20&offset=0", headers=self.headers["technician"])
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertGreaterEqual(body["total"], 2)
        source = next(item for item in body["items"] if item["source_id"] == self.source2)
        self.assertEqual(source["title"], "Updated OEM service manual")
        self.assertEqual(source["publisher"], "Vehicle maker")
        self.assertIn("source_type", source)

    def test_technician_can_search_registered_sources_by_title_and_publisher(self):
        by_title = self.client.get("/v1/sources?q=Updated%20OEM", headers=self.headers["technician"])
        self.assertEqual(by_title.status_code, 200, by_title.text)
        self.assertEqual(by_title.json()["total"], 1)
        self.assertEqual(by_title.json()["items"][0]["source_id"], self.source2)
        by_publisher = self.client.get("/v1/sources?q=Vehicle%20maker", headers=self.headers["technician"])
        self.assertEqual(by_publisher.status_code, 200, by_publisher.text)
        self.assertEqual(by_publisher.json()["total"], 2)

    def test_source_search_treats_like_wildcards_as_literal_text(self):
        response = self.client.get("/v1/sources?q=%25", headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["total"], 0)
        self.assertEqual(response.json()["items"], [])

    def test_standard_user_cannot_list_registered_sources(self):
        r = self.client.get("/v1/sources", headers=self.headers["standard_user"])
        self.assertEqual(r.status_code, 403)

    def test_technician_can_fetch_only_allowlisted_current_target_values(self):
        r = self.client.get(f"/v1/corrections/targets/fuse_positions/{self.fuse_id}",
                            headers=self.headers["technician"])
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["target_table"], "fuse_positions")
        self.assertEqual(body["target_record_id"], self.fuse_id)
        self.assertEqual(body["values"]["amperage_a"], 10.0)
        self.assertEqual(set(body["values"]), main.PROTECTED_COLUMN_MAP["fuse_positions"])
        self.assertNotIn("confidence", body["values"])
        self.assertNotIn("source_id", body["values"])

    def test_standard_user_cannot_fetch_correction_target(self):
        r = self.client.get(f"/v1/corrections/targets/fuse_positions/{self.fuse_id}",
                            headers=self.headers["standard_user"])
        self.assertEqual(r.status_code, 403)

    def test_unknown_target_table_is_rejected(self):
        r = self.client.get(f"/v1/corrections/targets/users/{self.fuse_id}",
                            headers=self.headers["technician"])
        self.assertEqual(r.status_code, 422)

    def test_missing_target_record_is_not_found(self):
        r = self.client.get("/v1/corrections/targets/fuse_positions/999999",
                            headers=self.headers["technician"])
        self.assertEqual(r.status_code, 404)

    def test_proposal_checks_old_value_against_database(self):
        r = self.create_proposal(old=20.0)
        self.assertEqual(r.status_code, 409)

    def test_non_admin_cannot_list_review_queue(self):
        r = self.client.get("/v1/admin/corrections/proposals", headers=self.headers["technician"])
        self.assertEqual(r.status_code, 403)

    def test_proposal_records_authenticated_submitter_id(self):
        created = self.create_proposal()
        self.assertEqual(created.status_code, 200, created.text)
        with main.db() as db:
            row = db.execute("SELECT proposed_by FROM correction_proposals WHERE proposal_id=?",
                             (created.json()["proposal_id"],)).fetchone()
            technician_id = db.execute("SELECT user_id FROM app_users WHERE role='technician'").fetchone()[0]
        self.assertEqual(row["proposed_by"], str(technician_id))

    def test_second_pending_proposal_for_same_field_is_rejected(self):
        first = self.create_proposal(new=15.0)
        self.assertEqual(first.status_code, 200, first.text)
        second = self.create_proposal(new=20.0)
        self.assertEqual(second.status_code, 409, second.text)
        self.assertIn("pending proposal already exists", second.text)
        with main.db() as db:
            count = db.execute("SELECT COUNT(*) FROM correction_proposals WHERE target_table='fuse_positions' AND target_record_id=? AND field_path='amperage_a' AND status='pending'",
                               (self.fuse_id,)).fetchone()[0]
        self.assertEqual(count, 1)

    def test_rejected_proposal_releases_field_for_a_new_pending_proposal(self):
        first = self.create_proposal(new=15.0)
        self.assertEqual(first.status_code, 200, first.text)
        first_id = first.json()["proposal_id"]
        rejected = self.client.post(
            f"/v1/admin/corrections/proposals/{first_id}/reject",
            headers=self.headers["admin"],
            json={"reason": "The cited document does not match the vehicle configuration"},
        )
        self.assertEqual(rejected.status_code, 200, rejected.text)

        second = self.create_proposal(new=20.0)
        self.assertEqual(second.status_code, 200, second.text)
        with main.db() as db:
            rows = db.execute(
                "SELECT status FROM correction_proposals WHERE target_table='fuse_positions' AND target_record_id=? AND field_path='amperage_a' ORDER BY proposal_id",
                (self.fuse_id,),
            ).fetchall()
        self.assertEqual([row["status"] for row in rows], ["rejected", "pending"])

    def test_database_index_prevents_second_pending_proposal_even_without_api_precheck(self):
        created = self.create_proposal()
        self.assertEqual(created.status_code, 200, created.text)
        with main.db() as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("""INSERT INTO correction_proposals
                    (target_table,target_record_id,field_path,old_value_json,new_value_json,source_id,reason,proposed_by,status)
                    VALUES ('fuse_positions',?,?,?,?,?,?,?,'pending')""",
                    (self.fuse_id, 'amperage_a', '10.0', '20.0', self.source2,
                     'Concurrent submission bypassing API precheck', 'test-user'))

    def test_admin_can_list_and_approve_and_value_is_applied(self):
        created = self.create_proposal()
        self.assertEqual(created.status_code, 200, created.text)
        pid = created.json()["proposal_id"]
        listing = self.client.get("/v1/admin/corrections/proposals", headers=self.headers["admin"])
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["total"], 1)
        approved = self.client.post(f"/v1/admin/corrections/proposals/{pid}/approve",
                                    headers=self.headers["admin"], json={"reason": "Verified against matching OEM manual"})
        self.assertEqual(approved.status_code, 200, approved.text)
        self.assertTrue(approved.json()["applied"])
        with main.db() as db:
            row = db.execute("SELECT amperage_a,source_id,review_state FROM fuse_positions WHERE fuse_position_id=?", (self.fuse_id,)).fetchone()
            proposal = db.execute("SELECT status,applied_at,reviewed_by FROM correction_proposals WHERE proposal_id=?", (pid,)).fetchone()
            log_count = db.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='fuse_positions' AND entity_id=?", (self.fuse_id,)).fetchone()[0]
        self.assertEqual(row["amperage_a"], 15.0)
        self.assertEqual(row["source_id"], self.source2)
        self.assertEqual(row["review_state"], "approved")
        self.assertEqual(proposal["status"], "approved")
        self.assertIsNotNone(proposal["applied_at"])
        self.assertEqual(log_count, 1)

    def test_reject_does_not_modify_technical_value(self):
        created = self.create_proposal(new=20.0)
        pid = created.json()["proposal_id"]
        rejected = self.client.post(f"/v1/admin/corrections/proposals/{pid}/reject",
                                    headers=self.headers["admin"], json={"reason": "Source scope does not match this market"})
        self.assertEqual(rejected.status_code, 200, rejected.text)
        with main.db() as db:
            row = db.execute("SELECT amperage_a,source_id FROM fuse_positions WHERE fuse_position_id=?", (self.fuse_id,)).fetchone()
            status = db.execute("SELECT status FROM correction_proposals WHERE proposal_id=?", (pid,)).fetchone()[0]
        self.assertEqual(row["amperage_a"], 10.0)
        self.assertEqual(row["source_id"], self.source1)
        self.assertEqual(status, "rejected")

    def test_admin_cannot_approve_same_proposal_twice(self):
        pid = self.create_proposal().json()["proposal_id"]
        first = self.client.post(f"/v1/admin/corrections/proposals/{pid}/approve", headers=self.headers["admin"], json={"reason": "Checked source scope"})
        second = self.client.post(f"/v1/admin/corrections/proposals/{pid}/approve", headers=self.headers["admin"], json={"reason": "Duplicate review attempt"})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 409)

    def test_concurrent_approvals_apply_a_proposal_only_once(self):
        pid = self.create_proposal().json()["proposal_id"]
        url = f"/v1/admin/corrections/proposals/{pid}/approve"

        def approve(reason):
            return self.client.post(url, headers=self.headers["admin"],
                                    json={"reason": reason})

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(approve, ["First reviewer checked source", "Second reviewer checked source"]))

        self.assertEqual(sorted(response.status_code for response in responses), [200, 409])
        with main.db() as db:
            proposal = db.execute("SELECT status FROM correction_proposals WHERE proposal_id=?", (pid,)).fetchone()
            target = db.execute("SELECT amperage_a FROM fuse_positions WHERE fuse_position_id=?", (self.fuse_id,)).fetchone()
            logs = db.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='fuse_positions' AND entity_id=?", (self.fuse_id,)).fetchone()[0]
        self.assertEqual(proposal["status"], "approved")
        self.assertEqual(target["amperage_a"], 15.0)
        self.assertEqual(logs, 1)

    def test_invalid_amperage_is_rejected_before_entering_review_queue(self):
        created = self.create_proposal(new=-5.0)
        self.assertEqual(created.status_code, 422, created.text)
        with main.db() as db:
            count = db.execute("SELECT COUNT(*) FROM correction_proposals WHERE target_record_id=?", (self.fuse_id,)).fetchone()[0]
        self.assertEqual(count, 0)

    def test_boolean_is_not_accepted_as_numeric_amperage(self):
        created = self.create_proposal(new=True)
        self.assertEqual(created.status_code, 422, created.text)

    def test_non_finite_amperage_values_are_rejected_before_review(self):
        for invalid_value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=invalid_value):
                payload = {
                    "target_table": "fuse_positions", "target_record_id": self.fuse_id,
                    "field_path": "amperage_a", "old_value": 10.0,
                    "proposed_new_value": invalid_value, "source_id": self.source2,
                    "reason": "New OEM revision confirms this rating",
                }
                created = self.client.post(
                    "/v1/corrections/proposals",
                    headers={**self.headers["technician"], "Content-Type": "application/json"},
                    content=json.dumps(payload, allow_nan=True),
                )
                self.assertEqual(created.status_code, 422, created.text)
        with main.db() as db:
            count = db.execute(
                "SELECT COUNT(*) FROM correction_proposals WHERE target_record_id=?",
                (self.fuse_id,),
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_required_text_correction_cannot_be_empty(self):
        response = self.client.post("/v1/corrections/proposals", headers=self.headers["technician"], json={
            "target_table": "fuse_positions", "target_record_id": self.fuse_id,
            "field_path": "function_text", "old_value": "Fuel system", "proposed_new_value": "   ",
            "source_id": self.source2, "reason": "Corrected description from matching manual"
        })
        self.assertEqual(response.status_code, 422, response.text)

    def test_nullable_text_correction_accepts_null(self):
        with main.db() as db:
            db.execute("UPDATE fuse_positions SET physical_note='Check cover label' WHERE fuse_position_id=?", (self.fuse_id,))
        response = self.client.post("/v1/corrections/proposals", headers=self.headers["technician"], json={
            "target_table": "fuse_positions", "target_record_id": self.fuse_id,
            "field_path": "physical_note", "old_value": "Check cover label", "proposed_new_value": None,
            "source_id": self.source2, "reason": "Remove note absent from revised OEM manual"
        })
        self.assertEqual(response.status_code, 200, response.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
