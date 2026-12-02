import sqlite3
import unittest

from backend.app.provenance_gate import filter_publishable_records


class ProvenanceFilterV083Tests(unittest.TestCase):
    def test_missing_registry_migration_fails_closed(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            visible, withheld = filter_publishable_records(
                conn, [{"dtc_id": 77, "code": "P0101"}], "dtc_catalog", "dtc_id"
            )
            self.assertEqual(visible, [])
            self.assertEqual(withheld, 1)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
