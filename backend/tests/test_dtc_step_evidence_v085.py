import sqlite3
import tempfile
import unittest
from pathlib import Path


class DTCStepEvidenceMigrationV085Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "migration.sqlite"
        root = Path(__file__).resolve().parents[2]
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript((root / "database_schema_v0_1.sql").read_text())
        self.conn.executescript((root / "migrations_007_auth_accounts.sql").read_text())
        self.conn.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text())
        self.conn.executescript((root / "migrations_015_vehicle_fitment_evidence_registry.sql").read_text())
        self.conn.executescript((root / "migrations_016_vehicle_fitment_evidence_withdrawal.sql").read_text())
        self.conn.executescript((root / "migrations_017_technical_evidence_links.sql").read_text())
        now = 1800000000
        self.user_id = self.conn.execute(
            "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES('migration@test','Reviewer','unused','admin','active',?,?)",
            (now, now),
        ).lastrowid
        self.source_id = self.conn.execute(
            "INSERT INTO source_documents(title,publisher,source_type,url) VALUES('OEM manual','OEM','oem_manual','https://example.invalid/manual')"
        ).lastrowid
        self.evidence_id = self.conn.execute(
            """INSERT INTO vehicle_fitment_evidence(
                make_name,model_name,model_year,engine_code,market_code,chassis_code,
                diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,
                review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at
            ) VALUES('Toyota','Corolla',2005,'1ZZ-FE','GCC','ZZE121','EWD-2005','A',
                     ?,'p. 12','Exact vehicle applicability evidence for migration test',
                     'approved',?,?,?,?,?)""",
            (self.source_id, self.user_id, self.user_id + 1, now, "Independent test review", now),
        ).lastrowid
        self.conn.execute(
            """INSERT INTO technical_evidence_links(
                technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
            ) VALUES('dtc_fitments',5,?,?,?,?,'Existing link preserved through migration')""",
            (self.evidence_id, self.source_id, self.user_id, now),
        )
        self.conn.commit()
        self.root = root

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_migration_preserves_existing_links_and_adds_step_type(self):
        self.conn.executescript((self.root / "migrations_018_dtc_diagnostic_step_evidence.sql").read_text())
        old_link = self.conn.execute(
            "SELECT * FROM technical_evidence_links WHERE technical_record_type='dtc_fitments' AND technical_record_id=5"
        ).fetchone()
        self.assertIsNotNone(old_link)
        self.conn.execute(
            """INSERT INTO technical_evidence_links(
                technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
            ) VALUES('dtc_diagnostic_steps',7,?,?,?,?,?)""",
            (self.evidence_id, self.source_id, self.user_id, 1800000001, "Direct step evidence link"),
        )
        row = self.conn.execute(
            "SELECT * FROM eligible_technical_evidence_links WHERE technical_record_type='dtc_diagnostic_steps' AND technical_record_id=7"
        ).fetchone()
        self.assertIsNotNone(row)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "technical_evidence_links_are_immutable"):
            self.conn.execute("DELETE FROM technical_evidence_links WHERE link_id=?", (row["link_id"],))

    def test_migration_rejects_unlisted_record_type(self):
        self.conn.executescript((self.root / "migrations_018_dtc_diagnostic_step_evidence.sql").read_text())
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                """INSERT INTO technical_evidence_links(
                    technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
                ) VALUES('unknown_table',1,?,?,?,?,?)""",
                (self.evidence_id, self.source_id, self.user_id, 1800000001, "Invalid type test"),
            )


    def test_withdrawn_source_is_removed_from_eligible_step_evidence(self):
        self.conn.executescript((self.root / "migrations_018_dtc_diagnostic_step_evidence.sql").read_text())
        self.conn.execute(
            """INSERT INTO technical_evidence_links(
                technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
            ) VALUES('dtc_diagnostic_steps',8,?,?,?,?,?)""",
            (self.evidence_id, self.source_id, self.user_id, 1800000002, "Verify withdrawn source filtering"),
        )
        before = self.conn.execute(
            """SELECT link_id FROM eligible_technical_evidence_links
               WHERE technical_record_type='dtc_diagnostic_steps' AND technical_record_id=8"""
        ).fetchone()
        self.assertIsNotNone(before)

        self.conn.execute(
            "UPDATE source_documents SET source_state='withdrawn', withdrawn_at=?, withdrawn_by=?, withdrawal_reason=? WHERE source_id=?",
            (1800000003, self.user_id, "Source withdrawn for visibility regression test", self.source_id),
        )
        after = self.conn.execute(
            """SELECT link_id FROM eligible_technical_evidence_links
               WHERE technical_record_type='dtc_diagnostic_steps' AND technical_record_id=8"""
        ).fetchone()
        self.assertIsNone(after)


if __name__ == "__main__":
    unittest.main()
