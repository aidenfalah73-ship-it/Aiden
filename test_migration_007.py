import sqlite3
import tempfile
import unittest
from pathlib import Path


class AuthMigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "auth-migration.sqlite"
        self.root = Path(__file__).resolve().parent
        conn = sqlite3.connect(self.db)
        conn.executescript((self.root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        migration = (self.root / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8")
        conn.executescript(migration)
        conn.executescript(migration)  # idempotency
        conn.close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_records_migration_version(self):
        conn = sqlite3.connect(self.db)
        self.assertEqual(
            conn.execute("SELECT name FROM schema_migrations WHERE version=7").fetchone()[0],
            "user accounts, role-based access and rotating refresh sessions",
        )
        conn.close()

    def test_tables_and_indexes_exist_idempotently(self):
        conn = sqlite3.connect(self.db)
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        indexes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        self.assertTrue({"app_users", "auth_refresh_sessions", "auth_audit_events"}.issubset(tables))
        self.assertIn("idx_auth_refresh_user_active", indexes)
        self.assertIn("idx_auth_audit_user_time", indexes)
        self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        conn.close()

    def test_invalid_role_and_status_are_rejected(self):
        conn = sqlite3.connect(self.db)
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES('x@example.test','X','hash','owner','active',1,1)")
        conn.rollback()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES('x@example.test','X','hash','standard_user','approved',1,1)")
        conn.close()

    def test_unique_email_and_username(self):
        conn = sqlite3.connect(self.db)
        base = "INSERT INTO app_users(email_normalized,username_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,'hash','standard_user','pending_approval',1,1)"
        conn.execute(base, ("x@example.test", "xuser", "X"))
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(base, ("x@example.test", "another", "X2"))
        conn.rollback()
        conn.execute(base, ("x@example.test", "xuser", "X"))
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(base, ("y@example.test", "xuser", "Y"))
        conn.close()


if __name__ == "__main__":
    unittest.main()
