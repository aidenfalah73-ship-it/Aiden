import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


class AccountAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "auth.sqlite"
        root = Path(__file__).resolve().parents[2]
        conn = sqlite3.connect(cls.db_path)
        conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        conn.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        conn.close()
        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = "test-only-jwt-secret-32-bytes-minimum!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        main._auth_hits.clear()
        cls.client = TestClient(main.app)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def register(self, email="new@example.test", username="newtech"):
        return self.client.post("/v1/auth/register", json={
            "email": email, "username": username, "display_name": "New Technician",
            "password": "Correct-Horse-Battery-42!"
        })

    def issue_access_token(self, user):
        with main.db() as conn:
            return main._issue_session(conn, user, "auth test suite")["access_token"]

    def test_registration_is_pending_and_cannot_login(self):
        r = self.register()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["status"], "pending_approval")
        login = self.client.post("/v1/auth/login", json={
            "identifier": "newtech", "password": "Correct-Horse-Battery-42!"
        })
        self.assertEqual(login.status_code, 403)

    def test_admin_activates_user_then_login_and_me(self):
        r = self.register("second@example.test", "secondtech")
        user_id = r.json()["user_id"]
        now = int(time.time())
        with main.db() as conn:
            conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                         ("admin@example.test", "Admin", main._password_hasher.hash("Admin-Password-Only-For-Test-44!"), "admin", "active", now, now))
            admin = dict(conn.execute("SELECT * FROM app_users WHERE email_normalized='admin@example.test'").fetchone())
        admin_token = self.issue_access_token(admin)
        headers = {"Authorization": "Bearer " + admin_token}
        activated = self.client.post(f"/v1/admin/users/{user_id}/activate", headers=headers)
        self.assertEqual(activated.status_code, 200)
        login = self.client.post("/v1/auth/login", json={
            "identifier": "second@example.test", "password": "Correct-Horse-Battery-42!", "device_label": "test handset"
        })
        self.assertEqual(login.status_code, 200)
        tokens = login.json()
        self.assertNotIn("password", tokens)
        me = self.client.get("/v1/auth/me", headers={"Authorization": "Bearer " + tokens["access_token"]})
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["role"], "standard_user")

    def test_refresh_rotation_and_replay_revokes_sessions(self):
        r = self.register("rotate@example.test", "rotateuser")
        user_id = r.json()["user_id"]
        with main.db() as conn:
            conn.execute("UPDATE app_users SET account_status='active' WHERE user_id=?", (user_id,))
        login = self.client.post("/v1/auth/login", json={
            "identifier": "rotateuser", "password": "Correct-Horse-Battery-42!"
        }).json()
        old_refresh = login["refresh_token"]
        rotated = self.client.post("/v1/auth/refresh", json={"refresh_token": old_refresh})
        self.assertEqual(rotated.status_code, 200)
        new_refresh = rotated.json()["refresh_token"]
        self.assertNotEqual(old_refresh, new_refresh)
        replay = self.client.post("/v1/auth/refresh", json={"refresh_token": old_refresh})
        self.assertEqual(replay.status_code, 401)
        current = self.client.post("/v1/auth/refresh", json={"refresh_token": new_refresh})
        self.assertEqual(current.status_code, 401)

    def test_refresh_retry_recovers_identical_response_after_lost_reply(self):
        self.register("recover@example.test", "recoveruser")
        with main.db() as conn:
            user_id = conn.execute("SELECT user_id FROM app_users WHERE email_normalized=?", ("recover@example.test",)).fetchone()[0]
            conn.execute("UPDATE app_users SET account_status='active' WHERE user_id=?", (user_id,))
        login = self.client.post("/v1/auth/login", json={
            "identifier": "recoveruser", "password": "Correct-Horse-Battery-42!"
        }).json()
        old_refresh = login["refresh_token"]
        idem = "a" * 64
        payload = {"refresh_token": old_refresh, "idempotency_key": idem}
        first = self.client.post("/v1/auth/refresh", json=payload)
        self.assertEqual(first.status_code, 200)
        # Simulate the first response being lost: retry with identical token/key.
        recovered = self.client.post("/v1/auth/refresh", json=payload)
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(recovered.json(), first.json())
        # The successor remains usable and is not revoked by the recovery retry.
        successor = self.client.post("/v1/auth/refresh", json={
            "refresh_token": first.json()["refresh_token"], "idempotency_key": "b" * 64
        })
        self.assertEqual(successor.status_code, 200)

    def test_user_cannot_activate_another_account(self):
        r = self.register("regular@example.test", "regularuser")
        user_id = r.json()["user_id"]
        with main.db() as conn:
            conn.execute("UPDATE app_users SET account_status='active' WHERE user_id=?", (user_id,))
            user = dict(conn.execute("SELECT * FROM app_users WHERE user_id=?", (user_id,)).fetchone())
        token = self.issue_access_token(user)
        response = self.client.post(f"/v1/admin/users/{user_id}/activate", headers={"Authorization": "Bearer " + token})
        self.assertEqual(response.status_code, 403)


    def test_standard_user_cannot_submit_technical_correction(self):
        r = self.register("novice@example.test", "noviceuser")
        user_id = r.json()["user_id"]
        with main.db() as conn:
            conn.execute("UPDATE app_users SET account_status='active' WHERE user_id=?", (user_id,))
            user = dict(conn.execute("SELECT * FROM app_users WHERE user_id=?", (user_id,)).fetchone())
        token = self.issue_access_token(user)
        payload = {"target_table":"fuse_positions", "target_record_id":1,
                   "field_path":"amperage_a", "old_value":10, "proposed_new_value":15,
                   "source_id":1, "reason":"test-only correction proposal"}
        response = self.client.post("/v1/corrections/proposals", json=payload,
                                    headers={"Authorization": "Bearer " + token})
        self.assertEqual(response.status_code, 403)

    def test_suspended_account_access_token_is_rejected(self):
        r = self.register("suspended@example.test", "suspendeduser")
        user_id = r.json()["user_id"]
        with main.db() as conn:
            conn.execute("UPDATE app_users SET account_status='active' WHERE user_id=?", (user_id,))
            user = dict(conn.execute("SELECT * FROM app_users WHERE user_id=?", (user_id,)).fetchone())
        token = self.issue_access_token(user)
        with main.db() as conn:
            conn.execute("UPDATE app_users SET account_status='suspended' WHERE user_id=?", (user_id,))
        response = self.client.get("/v1/auth/me", headers={"Authorization": "Bearer " + token})
        self.assertEqual(response.status_code, 401)


    def test_logout_revokes_access_and_refresh_for_that_session(self):
        r = self.register("logout@example.test", "logoutuser")
        user_id = r.json()["user_id"]
        with main.db() as conn:
            conn.execute("UPDATE app_users SET account_status='active' WHERE user_id=?", (user_id,))
        tokens = self.client.post("/v1/auth/login", json={
            "identifier": "logoutuser", "password": "Correct-Horse-Battery-42!"
        }).json()
        headers = {"Authorization": "Bearer " + tokens["access_token"]}
        self.assertEqual(self.client.get("/v1/auth/me", headers=headers).status_code, 200)
        logged_out = self.client.post("/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
        self.assertEqual(logged_out.status_code, 200)
        self.assertEqual(self.client.get("/v1/auth/me", headers=headers).status_code, 401)


    def test_guest_token_is_short_lived_and_read_only(self):
        response = self.client.post("/v1/auth/guest")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["user"]["role"], "guest")
        self.assertNotIn("refresh_token", payload)
        headers = {"Authorization": "Bearer " + payload["access_token"]}

        # Guest can access approved vehicle catalogue reads.
        catalogue = self.client.get("/v1/vehicle/options", headers=headers)
        self.assertEqual(catalogue.status_code, 200)

        # Guest cannot use account identity, admin or mutation endpoints.
        identity = self.client.get("/v1/auth/me", headers=headers)
        self.assertEqual(identity.status_code, 403)
        admin = self.client.post("/v1/admin/users/1/activate", headers=headers)
        self.assertEqual(admin.status_code, 403)
        correction = self.client.post("/v1/corrections/proposals", json={
            "target_table":"fuse_positions", "target_record_id":1,
            "field_path":"amperage_a", "old_value":10, "proposed_new_value":15,
            "source_id":1, "reason":"guest must not submit changes"
        }, headers=headers)
        self.assertEqual(correction.status_code, 403)

    def test_missing_jwt_secret_fails_closed(self):
        previous = main.JWT_SECRET
        try:
            main.JWT_SECRET = ""
            response = self.client.post("/v1/auth/login", json={"identifier":"x@example.test", "password":"anything"})
            self.assertEqual(response.status_code, 503)
        finally:
            main.JWT_SECRET = previous


if __name__ == "__main__":
    unittest.main()
