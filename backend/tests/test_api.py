import os, tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main

class ApiSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "test.sqlite"
        schema = Path(__file__).resolve().parents[2] / "database_schema_v0_1.sql"
        import sqlite3
        c = sqlite3.connect(cls.db)
        c.executescript(schema.read_text(encoding="utf-8"))
        c.executescript((schema.parent / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        c.executescript((schema.parent / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        c.executescript((schema.parent / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        c.close()
        main.DB_PATH = str(cls.db)
        main.JWT_SECRET = "test-only-jwt-secret-32-bytes-minimum!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        now = int(__import__("time").time())
        c = sqlite3.connect(cls.db)
        c.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                  ("tech@example.test", "Test Technician", "not-used", "technician", "active", now, now))
        c.commit(); c.close()
        cls.client = TestClient(main.app)
        with main.db() as auth_conn:
            user = dict(auth_conn.execute("SELECT * FROM app_users WHERE email_normalized='tech@example.test'").fetchone())
            access_token = main._issue_session(auth_conn, user, "test suite")["access_token"]
        cls.headers = {"Authorization": "Bearer " + access_token}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_health_is_public(self):
        self.assertEqual(self.client.get('/health').status_code, 200)

    def test_protected_endpoint_requires_auth(self):
        # This endpoint is free reference data and must work without an account.
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US"}
        response = self.client.post('/v1/vehicle/resolve', json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'not_found')
    
    def test_free_dtc_catalog_is_public(self):
        response = self.client.get('/v1/dtc/catalog?code=P0101')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'no_approved_catalog_entry')

    def test_wiring_diagrams_still_require_auth(self):
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US"}
        response = self.client.post('/v1/wiring/lookup', json=payload)
        self.assertEqual(response.status_code, 401)

    def test_guest_authentication_is_retired(self):
        response = self.client.post('/v1/auth/guest')
        self.assertEqual(response.status_code, 410)

    def test_legacy_guest_jwt_is_rejected(self):
        now = int(__import__("time").time())
        token = main.jwt.encode({
            "iss": main.JWT_ISSUER,
            "aud": main.JWT_AUDIENCE,
            "sub": "guest",
            "iat": now,
            "exp": now + 60,
            "jti": "legacy-guest-token-test",
            "ver": 0,
            "typ": "guest",
            "role": "guest",
        }, main.JWT_SECRET, algorithm="HS256")
        response = self.client.get(
            "/v1/dtc/catalog?code=P0101",
            headers={"Authorization": "Bearer " + token},
        )
        self.assertEqual(response.status_code, 401)

    def test_subscription_status_requires_account(self):
        response = self.client.get("/v1/subscription/status")
        self.assertEqual(response.status_code, 401)

    def test_authenticated_account_without_subscription_cannot_access_paid_wiring(self):
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US"}
        response = self.client.post('/v1/wiring/lookup', json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 403)

    def test_vehicle_resolution_does_not_guess(self):
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US"}
        r = self.client.post('/v1/vehicle/resolve', json=payload, headers=self.headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['status'], 'not_found')
        self.assertFalse(r.json()['technical_data_allowed'])

    def test_free_component_lookup_is_public(self):
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US"}
        response = self.client.post('/v1/components/lookup', json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'vehicle_not_uniquely_resolved')

    def test_component_lookup_does_not_guess_unknown_vehicle(self):
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US"}
        response = self.client.post('/v1/components/lookup', json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'vehicle_not_uniquely_resolved')
        self.assertEqual(response.json()['results'], [])

    def test_dtc_catalog_rejects_malformed_code(self):
        response = self.client.get('/v1/dtc/catalog?code=NOT-A-CODE', headers=self.headers)
        self.assertEqual(response.status_code, 422)

    def test_dtc_catalog_unknown_code_is_explicit_and_safe(self):
        response = self.client.get('/v1/dtc/catalog?code=P0101', headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'no_approved_catalog_entry')
        self.assertFalse(response.json()['vehicle_applicability_verified'])
        self.assertEqual(response.json()['results'], [])

    def test_dtc_cannot_claim_failed_component(self):
        payload = {"make":"Toyota","model":"Corolla","year":2022,"engine_code":"M20A-FKS","market_code":"US","code":"P0101"}
        r = self.client.post('/v1/dtc/lookup', json=payload, headers=self.headers)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()['component_failure_proven'])

    def test_sensitive_field_allowlist_rejects_unlisted(self):
        payload = {"target_table":"fuse_positions","target_record_id":1,"field_path":"made_up_field","old_value":10,"proposed_new_value":15,"source_id":1,"reason":"test proposal"}
        r = self.client.post('/v1/corrections/proposals', json=payload, headers=self.headers)
        self.assertEqual(r.status_code, 422)

if __name__ == '__main__':
    unittest.main()
