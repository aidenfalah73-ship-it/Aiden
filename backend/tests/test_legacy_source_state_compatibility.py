import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import main


class LegacySourceStateCompatibilityTests(unittest.TestCase):
    def test_legacy_database_gets_active_source_state_without_losing_rows(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "legacy.sqlite"
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
            conn.execute(
                "INSERT INTO source_documents(title,publisher,source_type) VALUES(?,?,?)",
                ("Legacy source", "AIDEN test", "other"),
            )
            main._ensure_source_state_schema(conn)
            row = conn.execute(
                "SELECT source_id,title,source_state FROM source_documents"
            ).fetchone()
            self.assertEqual(row["title"], "Legacy source")
            self.assertEqual(row["source_state"], "active")
            self.assertEqual(
                [column["name"] for column in conn.execute("PRAGMA table_info(source_documents)")].count("source_state"),
                1,
            )

            # The repair is safe to run on every connection and never duplicates the column.
            main._ensure_source_state_schema(conn)
            self.assertEqual(
                [column["name"] for column in conn.execute("PRAGMA table_info(source_documents)")].count("source_state"),
                1,
            )
            conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
