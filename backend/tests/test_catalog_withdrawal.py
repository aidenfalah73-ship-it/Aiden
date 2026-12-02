import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from app import main


class CatalogWithdrawalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "withdrawal.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_015_vehicle_fitment_evidence_registry.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_016_vehicle_fitment_evidence_withdrawal.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_017_technical_evidence_links.sql").read_text(encoding="utf-8"))
        now = int(time.time())
        for email, role in (("admin@example.test", "admin"), ("tech@example.test", "technician"),
                            ("user@example.test", "standard_user")):
            conn.execute(
                """INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at)
                   VALUES(?,?,?,?, 'active',?,?)""",
                (email, role.title(), "not-used", role, now, now),
            )
        conn.commit()
        conn.close()

        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = "catalog-withdrawal-test-secret-32-bytes!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        main._hits.clear()
        cls.client = TestClient(main.app)
        cls.headers = {}
        with main.db() as auth_conn:
            for role, email in (("admin", "admin@example.test"), ("technician", "tech@example.test"),
                                ("standard_user", "user@example.test")):
                user = dict(auth_conn.execute(
                    "SELECT * FROM app_users WHERE email_normalized=?", (email,)
                ).fetchone())
                token = main._issue_session(auth_conn, user, "withdrawal tests")["access_token"]
                cls.headers[role] = {"Authorization": "Bearer " + token}

    def setUp(self):
        main._hits.clear()
        with main.db() as conn:
            conn.execute("INSERT INTO source_documents(title,publisher,source_type) VALUES(?,?, 'oem_manual')",
                         (f"Test OEM Manual {self._testMethodName}", "Test OEM"))
            self.source_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            self.initial_cursor = int(conn.execute("SELECT COALESCE(MAX(cursor),0) FROM catalog_withdrawal_events").fetchone()[0])
        self.vehicle_payload = None

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_feed_requires_authentication(self):
        response = self.client.get("/v1/catalog/withdrawals")
        self.assertEqual(response.status_code, 401)

    def test_non_admin_cannot_withdraw_source(self):
        response = self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "Source review failed"},
            headers=self.headers["technician"],
        )
        self.assertEqual(response.status_code, 403)
        with main.db() as conn:
            state = conn.execute("SELECT source_state FROM source_documents WHERE source_id=?", (self.source_id,)).fetchone()[0]
            count = conn.execute("SELECT COUNT(*) FROM catalog_withdrawal_events").fetchone()[0]
        self.assertEqual(state, "active")
        self.assertEqual(count, self.initial_cursor)

    def test_admin_withdrawal_hides_source_backed_vehicle_and_dtc(self):
        with main.db() as conn:
            make = f"TestMake_{self._testMethodName}"
            model = f"TestModel_{self._testMethodName}"
            conn.execute("INSERT INTO vehicle_makes(make_name) VALUES(?)", (make,))
            make_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("INSERT INTO vehicle_models(make_id,model_name,platform_code) VALUES(?,?,?)", (make_id, model, "TM1"))
            model_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,record_state,source_id)
                           VALUES(?,2020,'US','TEST-ENG','approved',?)""", (model_id, self.source_id))
            dtc_id = conn.execute("""INSERT INTO dtc_catalog(code,code_scope,system_name,title,interpretation,confidence,review_state,source_id)
                           VALUES('P0101','generic',?,'Test DTC','Test description','high','approved',?)""",
                         (self._testMethodName, self.source_id)).lastrowid
            admin_id = conn.execute("SELECT user_id FROM app_users WHERE email_normalized='admin@example.test'").fetchone()[0]
            evidence_id = conn.execute("""INSERT INTO vehicle_fitment_evidence(
                make_name,model_name,model_year,engine_code,market_code,chassis_code,diagram_ref,
                diagram_revision,source_id,source_page_ref,evidence_summary,review_state,
                submitted_by,reviewed_by,reviewed_at,review_reason,created_at
            ) VALUES(?,?,2020,'TEST-ENG','US','TM1-2020','OEM-DTC','A',?,'p. 2',
                     'Exact test vehicle DTC definition scope supported by source','approved',?,?,?,?,?)""",
                (make, model, self.source_id, admin_id, admin_id, int(time.time()), "Fixture approval", int(time.time()))).lastrowid
            conn.execute("""INSERT INTO technical_evidence_links(
                technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
            ) VALUES('dtc_catalog',?,?,?,?,?,'Exact DTC catalog record evidence')""",
                (dtc_id, evidence_id, self.source_id, admin_id, int(time.time())))
        self.vehicle_payload = {"make": make, "model": model, "year": 2020,
                                "engine_code": "TEST-ENG", "market_code": "US"}
        before_vehicle = self.client.post("/v1/vehicle/resolve", json=self.vehicle_payload, headers=self.headers["standard_user"])
        before_dtc = self.client.get("/v1/dtc/catalog?code=P0101", headers=self.headers["standard_user"])
        self.assertEqual(before_vehicle.json()["status"], "resolved")
        self.assertEqual(before_dtc.json()["status"], "matched")

        withdrawn = self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "OEM source superseded and withdrawn"},
            headers=self.headers["admin"],
        )
        self.assertEqual(withdrawn.status_code, 200, withdrawn.text)
        self.assertEqual(withdrawn.json()["status"], "withdrawn")
        self.assertTrue(withdrawn.json()["new_event_created"])

        after_vehicle = self.client.post("/v1/vehicle/resolve", json=self.vehicle_payload, headers=self.headers["standard_user"])
        after_dtc = self.client.get("/v1/dtc/catalog?code=P0101", headers=self.headers["standard_user"])
        self.assertEqual(after_vehicle.json()["status"], "not_found")
        self.assertEqual(after_dtc.json()["status"], "no_approved_catalog_entry")

    def test_withdrawal_suppresses_all_published_catalog_views(self):
        with main.db() as conn:
            conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('ViewTestMake')")
            make_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("INSERT INTO vehicle_models(make_id,model_name,platform_code) VALUES(?,?,?)", (make_id, "ViewTestModel", "VTM"))
            model_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,record_state,source_id)
                           VALUES(?,2021,'US','VIEW-ENG','approved',?)""", (model_id, self.source_id))
            config_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO dtc_catalog(code,code_scope,system_name,title,interpretation,confidence,review_state,source_id)
                           VALUES('P0102','generic','ViewTestEngine','View test DTC','Test only','high','approved',?)""", (self.source_id,))
            dtc_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO dtc_fitments(dtc_id,configuration_id,symptoms_note,confidence,review_state,source_id)
                           VALUES(?,?, 'fixture only','high','approved',?)""", (dtc_id, config_id, self.source_id))
            conn.execute("""INSERT INTO fuse_boxes(configuration_id,box_name,location_type,confidence,review_state,source_id)
                           VALUES(?, 'Test box','interior','high','approved',?)""", (config_id, self.source_id))
            box_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO fuse_positions(fuse_box_id,slot_label,function_text,confidence,review_state,source_id)
                           VALUES(?, 'F-test','Fixture only','high','approved',?)""", (box_id, self.source_id))
            conn.execute("""INSERT INTO relay_positions(fuse_box_id,position_label,relay_function,confidence,review_state,source_id)
                           VALUES(?, 'R-test','Fixture only','high','approved',?)""", (box_id, self.source_id))
            conn.execute("INSERT INTO component_catalog(component_name,component_type) VALUES('View test sensor','sensor')")
            component_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO component_fitments(component_id,configuration_id,location_description,confidence,review_state,source_id)
                           VALUES(?,?,'Fixture only','high','approved',?)""", (component_id, config_id, self.source_id))
            fitment_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO component_tests(component_fitment_id,test_name,procedure_text,confidence,review_state,source_id)
                           VALUES(?, 'Fixture test','Fixture only','high','approved',?)""", (fitment_id, self.source_id))
            conn.execute("""INSERT INTO wiring_diagrams(configuration_id,system_name,diagram_title,confidence,review_state,source_id)
                           VALUES(?, 'Fixture system','Fixture diagram','high','approved',?)""", (config_id, self.source_id))
            diagram_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.execute("""INSERT INTO connector_pinouts(diagram_id,connector_ref,pin_label,terminal_function,confidence,review_state,source_id)
                           VALUES(?, 'X-test','1','Fixture only','high','approved',?)""", (diagram_id, self.source_id))
            views = ["v_published_dtc", "v_published_dtc_fitments", "v_published_fuse_positions",
                     "v_published_relay_positions", "v_published_component_fitments",
                     "v_published_component_tests", "v_published_connector_pinouts"]
            for view in views:
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0], 1, view)

        response = self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "Source revoked for test fixture"},
            headers=self.headers["admin"],
        )
        self.assertEqual(response.status_code, 200, response.text)
        with main.db() as conn:
            for view in views:
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0], 0, view)

    def test_repeated_withdrawal_is_idempotent(self):
        first = self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "OEM source superseded and withdrawn"},
            headers=self.headers["admin"],
        )
        second = self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "Repeated request for same source"},
            headers=self.headers["admin"],
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["status"], "already_withdrawn")
        self.assertEqual(first.json()["event_id"], second.json()["event_id"])
        with main.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM catalog_withdrawal_events").fetchone()[0], self.initial_cursor + 1)

    def test_feed_paginates_and_keeps_cursor_when_empty(self):
        with main.db() as conn:
            conn.execute("INSERT INTO source_documents(title,publisher,source_type) VALUES('Second Manual','Test OEM','oem_manual')")
            second_id = int(conn.execute("SELECT source_id FROM source_documents WHERE title='Second Manual'").fetchone()[0])
        for source_id, reason in ((self.source_id, "First source withdrawn"), (second_id, "Second source withdrawn")):
            response = self.client.post(
                f"/v1/admin/sources/{source_id}/withdraw", json={"reason": reason}, headers=self.headers["admin"]
            )
            self.assertEqual(response.status_code, 200, response.text)

        page1 = self.client.get(f"/v1/catalog/withdrawals?after_cursor={self.initial_cursor}&limit=1", headers=self.headers["standard_user"])
        self.assertEqual(page1.status_code, 200, page1.text)
        self.assertEqual(len(page1.json()["events"]), 1)
        self.assertEqual(page1.json()["next_cursor"], self.initial_cursor + 1)
        self.assertTrue(page1.json()["has_more"])

        page2 = self.client.get(f"/v1/catalog/withdrawals?after_cursor={self.initial_cursor + 1}&limit=1", headers=self.headers["standard_user"])
        self.assertEqual(page2.json()["next_cursor"], self.initial_cursor + 2)
        self.assertFalse(page2.json()["has_more"])

        empty = self.client.get(f"/v1/catalog/withdrawals?after_cursor={self.initial_cursor + 2}", headers=self.headers["standard_user"])
        self.assertEqual(empty.json()["events"], [])
        self.assertEqual(empty.json()["next_cursor"], self.initial_cursor + 2)

    def test_future_cursor_is_rejected(self):
        response = self.client.get(f"/v1/catalog/withdrawals?after_cursor={self.initial_cursor + 99}", headers=self.headers["standard_user"])
        self.assertEqual(response.status_code, 409)

    def test_event_log_is_append_only(self):
        self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "OEM source superseded and withdrawn"},
            headers=self.headers["admin"],
        )
        with main.db() as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE catalog_withdrawal_events SET reason='tampered reason' WHERE source_id=?", (self.source_id,))
            conn.rollback()
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM catalog_withdrawal_events WHERE source_id=?", (self.source_id,))

    def test_withdrawal_creates_audit_event_and_source_cannot_be_reactivated(self):
        response = self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "OEM source no longer valid"},
            headers=self.headers["admin"],
        )
        self.assertEqual(response.status_code, 200)
        with main.db() as conn:
            audit = conn.execute(
                "SELECT event_type,metadata_json FROM auth_audit_events WHERE event_type='catalog_source_withdrawn' ORDER BY event_id DESC LIMIT 1"
            ).fetchone()
            self.assertIsNotNone(audit)
            self.assertIn(str(self.source_id), audit["metadata_json"])
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE source_documents SET source_state='active' WHERE source_id=?", (self.source_id,))
            conn.rollback()

    def test_source_list_excludes_withdrawn_documents(self):
        self.client.post(
            f"/v1/admin/sources/{self.source_id}/withdraw",
            json={"reason": "OEM source superseded and withdrawn"},
            headers=self.headers["admin"],
        )
        response = self.client.get("/v1/sources", headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.source_id, [item["source_id"] for item in response.json()["items"]])


if __name__ == "__main__":
    unittest.main()
