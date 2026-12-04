import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


class VehicleOptionsApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "vehicles.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_002_evidence_corrections.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        now = int(time.time())
        conn.execute("INSERT INTO source_documents(title,publisher,source_type) VALUES(?,?,?)",
                     ("Test source", "AIDEN test fixture", "other"))
        source_id = conn.execute("SELECT source_id FROM source_documents").fetchone()[0]
        for role, email in (("admin", "admin@aiden.test"), ("technician", "tech@aiden.test"),
                            ("standard_user", "user@aiden.test")):
            conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                         (email, role, "not-used", role, "active", now, now))
        toyota = conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('Toyota')").lastrowid
        honda = conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('Honda')").lastrowid
        corolla = conn.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?, 'Corolla')", (toyota,)).lastrowid
        civic = conn.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?, 'Civic')", (honda,)).lastrowid
        rows = [
            (corolla, 2018, "USA", "LE", "2ZR", "approved"),
            (corolla, 2018, "USA", "SE", "2ZR", "approved"),
            (corolla, 2019, "USA", "LE", "M20", "pending_review"),
            (civic, 2018, "USA", "LX", "R18A", "approved"),
        ]
        for model_id, year, market, trim, engine, state in rows:
            conn.execute("""INSERT INTO vehicle_configurations
                (model_id,model_year,market_code,trim_name,engine_code,record_state,source_id)
                VALUES(?,?,?,?,?,?,?)""", (model_id, year, market, trim, engine, state, source_id))
        corolla_config = conn.execute("""SELECT configuration_id FROM vehicle_configurations
            WHERE model_id=? AND model_year=2018 AND engine_code='2ZR' AND trim_name='LE'""",
            (corolla,)).fetchone()[0]
        honda_config = conn.execute("""SELECT configuration_id FROM vehicle_configurations
            WHERE model_id=? AND model_year=2018""", (civic,)).fetchone()[0]
        conn.execute("""INSERT INTO ecu_modules(configuration_id,system_name,module_name,manufacturer,
            part_number,hardware_number,software_number,confidence,review_state,source_id)
            VALUES(?,?,?,?,?,?,?,?,?,?)""", (corolla_config, "Engine management", "ECM",
            "Test OEM", "ECM-LE-001", "HW-LE-01", "SW-LE-01", "high", "approved", source_id))
        cls_ecu_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute("""INSERT INTO ecu_modules(configuration_id,system_name,module_name,part_number,
            confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)""",
            (honda_config, "Engine management", "ECM", "ECM-CIVIC-001", "high", "approved", source_id))
        conn.execute("""INSERT INTO ecu_modules(configuration_id,system_name,module_name,part_number,
            confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)""",
            (corolla_config, "Engine management", "Pending ECM", "ECM-PENDING", "medium", "pending_review", source_id))
        cls_pending_ecu_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        cls.ecu_id = cls_ecu_id
        cls.pending_ecu_id = cls_pending_ecu_id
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
            for row in db.execute("SELECT * FROM app_users"):
                user = dict(row)
                token = main._issue_session(db, user, "vehicle options tests")["access_token"]
                cls.headers[user["role"]] = {"Authorization": "Bearer " + token}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_vehicle_options_are_public_and_approved_only(self):
        response = self.client.get("/v1/vehicle/options")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["review_scope"], "approved_only")

    def test_regular_user_only_sees_approved_configurations(self):
        response = self.client.get("/v1/vehicle/options", headers=self.headers["standard_user"])
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["review_scope"], "approved_only")
        self.assertEqual(body["options"]["makes"], ["Honda", "Toyota"])
        self.assertEqual(body["options"]["years"], [2018])
        self.assertIsNone(body["review_state_counts"])

    def test_cascading_options_and_trim_ambiguity(self):
        response = self.client.get("/v1/vehicle/options?make=Toyota&model=Corolla&year=2018",
                                   headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["options"]["engines"], ["2ZR"])
        self.assertEqual(body["options"]["markets"], ["USA"])
        self.assertEqual(body["options"]["trims"], ["LE", "SE"])
        self.assertEqual(body["candidate_count"], 2)
        self.assertTrue(body["requires_trim_choice"])
        self.assertFalse(body["technical_data_allowed"])

    def test_pending_records_are_admin_only(self):
        denied = self.client.get("/v1/vehicle/options?include_pending=true",
                                 headers=self.headers["technician"])
        self.assertEqual(denied.status_code, 403)
        allowed = self.client.get("/v1/vehicle/options?make=Toyota&include_pending=true",
                                  headers=self.headers["admin"])
        self.assertEqual(allowed.status_code, 200)
        body = allowed.json()
        self.assertEqual(body["review_scope"], "admin_review")
        self.assertEqual(body["options"]["years"], [2018, 2019])
        self.assertEqual(body["review_state_counts"], {"approved": 2, "pending_review": 1})

    def test_query_values_are_bound_not_interpolated(self):
        response = self.client.get("/v1/vehicle/options?make=Toyota%27%20OR%201%3D1%20--",
                                   headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["candidate_count"], 0)

    def test_year_validation(self):
        response = self.client.get("/v1/vehicle/options?year=1940", headers=self.headers["technician"])
        self.assertEqual(response.status_code, 422)

    def test_vehicle_resolve_normalizes_surrounding_identifier_whitespace(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": " Toyota ", "model": " Corolla ", "year": 2018,
            "engine_code": " 2ZR ", "market_code": " USA ", "trim_name": "  "
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ambiguous")
        self.assertFalse(response.json()["technical_data_allowed"])
        self.assertEqual(len(response.json()["configurations"]), 2)

    def test_vehicle_resolve_rejects_blank_required_identifiers(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "   ", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA"
        })
        self.assertEqual(response.status_code, 422)

    def test_vehicle_resolve_rejects_non_positive_ecu_id(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "Toyota", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA", "ecu_id": 0
        })
        self.assertEqual(response.status_code, 422)



    def test_resolve_returns_approved_ecu_options_for_exact_configuration(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "Toyota", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA", "trim_name": "LE"
        })
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "resolved")
        self.assertTrue(body["requires_ecu_choice"])
        self.assertEqual([ecu["part_number"] for ecu in body["ecu_options"]], ["ECM-LE-001"])
        self.assertEqual(body["ecu_options"][0]["hardware_number"], "HW-LE-01")
        self.assertEqual(body["ecu_options"][0]["software_number"], "SW-LE-01")

    def test_resolve_accepts_only_approved_ecu_for_matched_configuration(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "Toyota", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA", "trim_name": "LE",
            "ecu_id": self.ecu_id
        })
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "resolved")
        self.assertEqual(body["ecu"]["ecu_id"], self.ecu_id)
        self.assertFalse(body["requires_ecu_choice"])

    def test_resolve_rejects_ecu_from_another_vehicle_configuration(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "Toyota", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA", "trim_name": "LE",
            "ecu_id": self.ecu_id + 1
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ecu_configuration_mismatch")
        self.assertFalse(response.json()["technical_data_allowed"])

    def test_resolve_rejects_pending_ecu(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "Toyota", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA", "trim_name": "LE",
            "ecu_id": self.pending_ecu_id
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ecu_not_approved")
        self.assertFalse(response.json()["technical_data_allowed"])

    def test_resolve_rejects_unknown_ecu_id(self):
        response = self.client.post("/v1/vehicle/resolve", headers=self.headers["technician"], json={
            "make": "Toyota", "model": "Corolla", "year": 2018,
            "engine_code": "2ZR", "market_code": "USA", "trim_name": "LE",
            "ecu_id": 999999
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ecu_not_found")
        self.assertFalse(response.json()["technical_data_allowed"])

    def test_chinese_make_directory_is_public(self):
        response = self.client.get("/v1/vehicle/chinese-makes")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "directory_available")
        self.assertTrue(all(x["technical_data_claimed"] is False for x in response.json()["results"]))

    def test_chinese_make_directory_does_not_claim_technical_coverage(self):
        response = self.client.get("/v1/vehicle/chinese-makes", headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "directory_available")
        self.assertEqual(len(body["results"]), 5)
        self.assertTrue(all(x["technical_data_claimed"] is False for x in body["results"]))
        self.assertTrue(all(x["approved_configurations"] == 0 for x in body["results"]))

    def test_chinese_make_directory_searches_english_name_case_insensitively(self):
        response = self.client.get("/v1/vehicle/chinese-makes?q=bYd",
                                   headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["result_count"], 1)
        self.assertEqual(body["results"][0]["make"], "BYD")
        self.assertFalse(body["results"][0]["technical_data_claimed"])

    def test_chinese_make_directory_searches_chinese_alias(self):
        response = self.client.get("/v1/vehicle/chinese-makes?q=%E6%AF%94%E4%BA%9A%E8%BF%AA",
                                   headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["make"], "BYD")

    def test_chinese_make_directory_returns_explicit_empty_result(self):
        response = self.client.get("/v1/vehicle/chinese-makes?q=not-a-make",
                                   headers=self.headers["technician"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "no_matching_make")
        self.assertEqual(response.json()["result_count"], 0)

    def test_chinese_make_directory_rejects_blank_query(self):
        response = self.client.get("/v1/vehicle/chinese-makes?q=%20%20",
                                   headers=self.headers["technician"])
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
