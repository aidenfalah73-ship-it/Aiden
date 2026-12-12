import sqlite3
import tempfile
import unittest
from pathlib import Path

from backend.app.provenance_gate import eligible_evidence_for_record, record_is_publishable, filter_publishable_records


class ProvenanceGateV081Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = sqlite3.connect(Path(self.tmp.name) / 'v081.sqlite')
        self.conn.row_factory = sqlite3.Row
        root = Path(__file__).resolve().parents[2]
        self.conn.executescript((root / 'database_schema_v0_1.sql').read_text())
        for name in ('migrations_007_auth_accounts.sql', 'migrations_013_catalog_withdrawal_feed.sql',
                     'migrations_015_vehicle_fitment_evidence_registry.sql',
                     'migrations_016_vehicle_fitment_evidence_withdrawal.sql',
                     'migrations_017_technical_evidence_links.sql', 'migrations_018_dtc_diagnostic_step_evidence_links.sql'):
            self.conn.executescript((root / name).read_text())
        now = 1800000000
        self.user = self.conn.execute(
            """INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at)
               VALUES('gate@v081.test','gate','unused','admin','active',?,?)""", (now, now)).lastrowid
        self.source = self.conn.execute(
            "INSERT INTO source_documents(title,publisher,source_type,url) VALUES('OEM EWD','OEM','oem_wiring','https://example.invalid/ewd')").lastrowid
        self.evidence = self.conn.execute(
            """INSERT INTO vehicle_fitment_evidence(make_name,model_name,model_year,engine_code,market_code,chassis_code,
               diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,review_state,submitted_by,reviewed_by,
               reviewed_at,review_reason,created_at)
               VALUES('Toyota','Corolla',2005,'1ZZ-FE','GCC','ZZE121','EWD','A',?,'p. 12',
               'Exact scope documented in OEM source','approved',?,?,?,'Reviewed independently',?)""",
            (self.source, self.user, self.user + 1, now, now)).lastrowid
        self.conn.execute(
            """INSERT INTO technical_evidence_links(technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
               VALUES('fuse_positions',42,?,?,?,?,'Exact technical record provenance')""",
            (self.evidence, self.source, self.user, now))
        self.conn.commit()

    def tearDown(self):
        self.conn.close(); self.tmp.cleanup()

    def test_exact_link_is_publishable(self):
        self.assertTrue(record_is_publishable(self.conn, 'fuse_positions', 42))
        self.assertEqual(eligible_evidence_for_record(self.conn, 'fuse_positions', 42)[0]['evidence_id'], self.evidence)

    def test_missing_link_fails_closed(self):
        self.assertFalse(record_is_publishable(self.conn, 'fuse_positions', 43))

    def test_unknown_type_and_invalid_ids_fail_closed(self):
        self.assertEqual(eligible_evidence_for_record(self.conn, 'arbitrary_table', 42), [])
        self.assertEqual(eligible_evidence_for_record(self.conn, 'fuse_positions', -1), [])
        self.assertEqual(eligible_evidence_for_record(self.conn, 'fuse_positions', True), [])

    def test_dtc_diagnostic_step_type_is_supported_by_forward_migration(self):
        now = 1800000001
        self.conn.execute(
            """INSERT INTO technical_evidence_links
               (technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
               VALUES('dtc_diagnostic_steps',42,?,?,?,?,'Approved exact-scope diagnostic step evidence')""",
            (self.evidence, self.source, self.user, now))
        self.conn.commit()
        self.assertTrue(record_is_publishable(self.conn, 'dtc_diagnostic_steps', 42))
        self.assertEqual(eligible_evidence_for_record(self.conn, 'dtc_diagnostic_steps', 42)[0]['evidence_id'], self.evidence)

    def test_filter_returns_only_exactly_linked_records_and_withheld_count(self):
        records = [
            {"fuse_position_id": 42, "label": "record with approved evidence"},
            {"fuse_position_id": 43, "label": "record without evidence"},
            {"label": "record without identifier"},
        ]
        visible, withheld = filter_publishable_records(
            self.conn, records, "fuse_positions", "fuse_position_id"
        )
        self.assertEqual(withheld, 2)
        self.assertEqual(len(visible), 1)
        self.assertEqual(visible[0]["fuse_position_id"], 42)
        self.assertEqual(visible[0]["evidence_links"][0]["evidence_id"], self.evidence)
        self.assertNotIn("evidence_links", records[0])

    def test_source_deactivation_removes_publication_eligibility(self):
        self.conn.execute("UPDATE source_documents SET source_state='withdrawn' WHERE source_id=?", (self.source,))
        self.conn.commit()
        self.assertFalse(record_is_publishable(self.conn, 'fuse_positions', 42))

    def test_withdrawal_removes_publication_eligibility_but_preserves_link(self):
        now = 1800000001
        self.conn.execute("INSERT INTO vehicle_fitment_evidence_withdrawals(evidence_id,withdrawn_by,withdrawn_at,withdrawal_reason) VALUES(?,?,?,'Superseded OEM evidence')", (self.evidence, self.user, now))
        self.conn.execute("UPDATE vehicle_fitment_evidence SET review_state='withdrawn' WHERE evidence_id=?", (self.evidence,))
        self.conn.commit()
        self.assertFalse(record_is_publishable(self.conn, 'fuse_positions', 42))
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM technical_evidence_links').fetchone()[0], 1)

if __name__ == '__main__':
    unittest.main()
