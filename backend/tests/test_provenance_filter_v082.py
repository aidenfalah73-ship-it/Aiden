import sqlite3
import unittest
from pathlib import Path

from backend.app.provenance_gate import filter_publishable_records


class ProvenanceFilterV082Tests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[2]
        self.conn = sqlite3.connect(':memory:')
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript((root / 'database_schema_v0_1.sql').read_text())
        for name in ('migrations_007_auth_accounts.sql', 'migrations_013_catalog_withdrawal_feed.sql',
                     'migrations_015_vehicle_fitment_evidence_registry.sql',
                     'migrations_016_vehicle_fitment_evidence_withdrawal.sql',
                     'migrations_017_technical_evidence_links.sql'):
            self.conn.executescript((root / name).read_text())
        now = 1800000000
        self.user = self.conn.execute(
            "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES('filter@v082.test','filter','unused','admin','active',?,?)",
            (now, now)).lastrowid
        self.source = self.conn.execute(
            "INSERT INTO source_documents(title,publisher,source_type,url) VALUES('OEM manual','OEM','oem_manual','https://example.invalid/manual')").lastrowid
        self.evidence = self.conn.execute(
            """INSERT INTO vehicle_fitment_evidence(make_name,model_name,model_year,engine_code,market_code,chassis_code,diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at)
            VALUES('Toyota','Corolla',2005,'1ZZ-FE','GCC','ZZE121','EWD','A',?,'p. 12','Exact vehicle scope supported by source','approved',?,?,?,'Independent review',?)""",
            (self.source, self.user, self.user + 1, now, now)).lastrowid
        self.conn.execute(
            """INSERT INTO technical_evidence_links(technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
            VALUES('fuse_positions',10,?,?,?,?,'Exact fuse record link')""",
            (self.evidence, self.source, self.user, now))
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_only_exactly_linked_records_are_returned(self):
        records = [{'fuse_position_id': 10, 'fuse_number': 'F1'}, {'fuse_position_id': 11, 'fuse_number': 'F2'}]
        visible, withheld = filter_publishable_records(self.conn, records, 'fuse_positions', 'fuse_position_id')
        self.assertEqual([r['fuse_position_id'] for r in visible], [10])
        self.assertEqual(len(visible[0]['evidence_links']), 1)
        self.assertEqual(withheld, 1)

    def test_withdrawn_or_deactivated_evidence_fails_closed(self):
        self.conn.execute("UPDATE source_documents SET source_state='withdrawn' WHERE source_id=?", (self.source,))
        self.conn.commit()
        visible, withheld = filter_publishable_records(self.conn, [{'relay_position_id': 10}], 'relay_positions', 'relay_position_id')
        self.assertEqual(visible, [])
        self.assertEqual(withheld, 1)

    def test_missing_primary_key_fails_closed(self):
        visible, withheld = filter_publishable_records(self.conn, [{'position_label': 'R1'}], 'relay_positions', 'relay_position_id')
        self.assertEqual(visible, [])
        self.assertEqual(withheld, 1)


if __name__ == '__main__':
    unittest.main()
