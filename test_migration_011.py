import sqlite3
import tempfile
import unittest
from pathlib import Path


class EcuReassignmentIntegrityMigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(__file__).resolve().parent
        self.conn = sqlite3.connect(Path(self.tmp.name) / 'integrity.sqlite')
        self.conn.execute('PRAGMA foreign_keys=ON')
        self.conn.executescript((root / 'database_schema_v0_1.sql').read_text(encoding='utf-8'))
        self.conn.executescript((root / 'migrations_011_ecu_configuration_integrity.sql').read_text(encoding='utf-8'))
        self.conn.executescript((root / 'migrations_012_prevent_ecu_reassignment.sql').read_text(encoding='utf-8'))
        self.source = self.conn.execute(
            "INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
            ('OEM test manual', 'Test OEM', 'oem_manual', 'https://example.invalid/oem')
        ).lastrowid
        make = self.conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('Test Make')").lastrowid
        model = self.conn.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?, 'Test Model')", (make,)).lastrowid
        self.config_a = self._config(model, 2020, 'E20')
        self.config_b = self._config(model, 2021, 'E21')
        self.ecu = self.conn.execute(
            "INSERT INTO ecu_modules(configuration_id,system_name,module_name,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.config_a, 'Engine', 'ECU A', 'high', 'approved', self.source)
        ).lastrowid
        self.dtc = self.conn.execute(
            "INSERT INTO dtc_catalog(code,code_scope,title,interpretation,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            ('P0001', 'generic', 'Test code', 'Test interpretation', 'high', 'approved', self.source)
        ).lastrowid
        self.component = self.conn.execute(
            "INSERT INTO component_catalog(component_name,component_type) VALUES('Test sensor','sensor')"
        ).lastrowid

    def _config(self, model, year, engine):
        return self.conn.execute(
            "INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (model, year, 'US', 'Base', engine, 'approved', self.source)
        ).lastrowid

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def _assert_reassignment_blocked(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'ecu_module_configuration_reassignment_conflict'):
            self.conn.execute('UPDATE ecu_modules SET configuration_id=? WHERE ecu_id=?', (self.config_b, self.ecu))
        self.conn.rollback()

    def test_blocks_reassignment_when_dtc_fitment_references_ecu(self):
        self.conn.execute(
            "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.dtc, self.config_a, self.ecu, 'high', 'approved', self.source)
        )
        self._assert_reassignment_blocked()

    def test_blocks_reassignment_when_component_fitment_references_ecu(self):
        self.conn.execute(
            "INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (self.component, self.config_a, self.ecu, 'Test location', 'high', 'approved', self.source)
        )
        self._assert_reassignment_blocked()

    def test_blocks_reassignment_when_wiring_diagram_references_ecu(self):
        self.conn.execute(
            "INSERT INTO wiring_diagrams(configuration_id,ecu_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (self.config_a, self.ecu, 'Engine', 'Test diagram', 'high', 'approved', self.source)
        )
        self._assert_reassignment_blocked()

    def test_allows_reassignment_when_no_linked_records_exist(self):
        self.conn.execute('UPDATE ecu_modules SET configuration_id=? WHERE ecu_id=?', (self.config_b, self.ecu))
        self.assertEqual(self.config_b, self.conn.execute('SELECT configuration_id FROM ecu_modules WHERE ecu_id=?', (self.ecu,)).fetchone()[0])

    def test_allows_noop_configuration_update_with_linked_records(self):
        self.conn.execute(
            "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.dtc, self.config_a, self.ecu, 'high', 'approved', self.source)
        )
        self.conn.execute('UPDATE ecu_modules SET configuration_id=? WHERE ecu_id=?', (self.config_a, self.ecu))
        self.assertEqual(self.config_a, self.conn.execute(
            'SELECT configuration_id FROM ecu_modules WHERE ecu_id=?', (self.ecu,)
        ).fetchone()[0])

    def test_generic_records_do_not_block_unreferenced_ecu_reassignment(self):
        self.conn.execute(
            "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.dtc, self.config_a, None, 'high', 'approved', self.source)
        )
        self.conn.execute('UPDATE ecu_modules SET configuration_id=? WHERE ecu_id=?', (self.config_b, self.ecu))
        self.assertEqual(self.config_b, self.conn.execute(
            'SELECT configuration_id FROM ecu_modules WHERE ecu_id=?', (self.ecu,)
        ).fetchone()[0])

    def test_foreign_key_restricts_deleting_referenced_ecu(self):
        self.conn.execute(
            "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.dtc, self.config_a, self.ecu, 'high', 'approved', self.source)
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute('DELETE FROM ecu_modules WHERE ecu_id=?', (self.ecu,))

    def test_records_migration_version(self):
        row = self.conn.execute('SELECT name FROM schema_migrations WHERE version=12').fetchone()
        self.assertEqual('Prevent ECU reassignment that invalidates linked technical records', row[0])


if __name__ == '__main__':
    unittest.main()
