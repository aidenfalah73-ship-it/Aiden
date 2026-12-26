import sqlite3
import unittest

from app.provenance_gate import (
    eligible_evidence_for_record,
    filter_publishable_records,
    record_is_publishable,
)


class ProvenanceGateUnitTests(unittest.TestCase):
    def connection(self, with_view=True):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        if with_view:
            conn.executescript("""
                CREATE TABLE eligible_technical_evidence_links (
                    link_id INTEGER PRIMARY KEY,
                    technical_record_type TEXT NOT NULL,
                    technical_record_id INTEGER NOT NULL,
                    evidence_id INTEGER NOT NULL,
                    source_id INTEGER NOT NULL,
                    linked_at INTEGER NOT NULL,
                    link_reason TEXT NOT NULL
                );
                INSERT INTO eligible_technical_evidence_links VALUES
                    (1, 'fuse_positions', 10, 100, 5, 1700000000, 'reviewed evidence'),
                    (2, 'fuse_positions', 11, 101, 5, 1700000001, 'reviewed evidence'),
                    (3, 'component_tests', 10, 102, 6, 1700000002, 'reviewed evidence');
            """)
        return conn

    def test_unknown_record_type_fails_closed(self):
        conn = self.connection()
        self.assertEqual(eligible_evidence_for_record(conn, "arbitrary_table", 10), [])
        conn.close()

    def test_invalid_record_ids_fail_closed(self):
        conn = self.connection()
        for invalid_id in (0, -1, True, "10", None):
            with self.subTest(record_id=invalid_id):
                self.assertEqual(
                    eligible_evidence_for_record(conn, "fuse_positions", invalid_id),
                    [],
                )
        conn.close()

    def test_missing_evidence_registry_view_fails_closed(self):
        conn = self.connection(with_view=False)
        self.assertFalse(record_is_publishable(conn, "fuse_positions", 10))
        conn.close()

    def test_evidence_is_scoped_to_exact_record_type_and_id(self):
        conn = self.connection()
        self.assertEqual(
            [row["evidence_id"] for row in eligible_evidence_for_record(
                conn, "fuse_positions", 10
            )],
            [100],
        )
        self.assertFalse(record_is_publishable(conn, "relay_positions", 10))
        conn.close()

    def test_filter_withholds_records_without_exact_evidence(self):
        conn = self.connection()
        records = [
            {"fuse_position_id": 10, "fuse_number": "TEST-ONLY-1"},
            {"fuse_position_id": 12, "fuse_number": "TEST-ONLY-2"},
            {"fuse_position_id": None, "fuse_number": "TEST-ONLY-3"},
        ]
        visible, withheld = filter_publishable_records(
            conn, records, "fuse_positions", "fuse_position_id"
        )
        self.assertEqual([item["fuse_position_id"] for item in visible], [10])
        self.assertEqual(visible[0]["evidence_links"][0]["evidence_id"], 100)
        self.assertEqual(withheld, 2)
        conn.close()


if __name__ == "__main__":
    unittest.main()
