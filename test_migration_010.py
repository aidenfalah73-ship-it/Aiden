import sqlite3
import tempfile
import unittest
from pathlib import Path


class EcuConfigurationIntegrityMigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "integrity.sqlite"
        root = Path(__file__).resolve().parent
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript((root / "database_schema_v0_1.sql").read_text(encoding="utf-8"))
        self.conn.executescript((root / "migrations_011_ecu_configuration_integrity.sql").read_text(encoding="utf-8"))
        self.source = self.conn.execute(
            "INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
            ("OEM test manual", "Test OEM", "oem_manual", "https://example.invalid/oem")
        ).lastrowid
        make = self.conn.execute("INSERT INTO vehicle_makes(make_name) VALUES('Test Make')").lastrowid
        model = self.conn.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?, 'Test Model')", (make,)).lastrowid
        self.config_a = self.conn.execute(
            "INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (model, 2020, "US", "Base", "E20", "approved", self.source)
        ).lastrowid
        self.config_b = self.conn.execute(
            "INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (model, 2021, "US", "Base", "E21", "approved", self.source)
        ).lastrowid
        self.ecu_a = self.conn.execute(
            "INSERT INTO ecu_modules(configuration_id,system_name,module_name,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.config_a, "Engine", "ECU A", "high", "approved", self.source)
        ).lastrowid
        self.ecu_b = self.conn.execute(
            "INSERT INTO ecu_modules(configuration_id,system_name,module_name,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.config_b, "Engine", "ECU B", "high", "approved", self.source)
        ).lastrowid
        self.dtc = self.conn.execute(
            "INSERT INTO dtc_catalog(code,code_scope,title,interpretation,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            ("P0001", "generic", "Test code", "Test interpretation", "high", "approved", self.source)
        ).lastrowid
        self.component = self.conn.execute(
            "INSERT INTO component_catalog(component_name,component_type) VALUES('Test sensor','sensor')"
        ).lastrowid
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_rejects_cross_configuration_dtc_fitment_insert_and_update(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "dtc_fitment_ecu_configuration_mismatch"):
            self.conn.execute(
                "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
                (self.dtc, self.config_a, self.ecu_b, "high", "approved", self.source)
            )
        fitment = self.conn.execute(
            "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.dtc, self.config_a, self.ecu_a, "high", "approved", self.source)
        ).lastrowid
        with self.assertRaisesRegex(sqlite3.IntegrityError, "dtc_fitment_ecu_configuration_mismatch"):
            self.conn.execute("UPDATE dtc_fitments SET ecu_id=? WHERE dtc_fitment_id=?", (self.ecu_b, fitment))

    def test_rejects_cross_configuration_component_fitment_insert_and_update(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "component_fitment_ecu_configuration_mismatch"):
            self.conn.execute(
                "INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
                (self.component, self.config_a, self.ecu_b, "Test location", "high", "approved", self.source)
            )
        fitment = self.conn.execute(
            "INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (self.component, self.config_a, self.ecu_a, "Test location", "high", "approved", self.source)
        ).lastrowid
        with self.assertRaisesRegex(sqlite3.IntegrityError, "component_fitment_ecu_configuration_mismatch"):
            self.conn.execute("UPDATE component_fitments SET configuration_id=? WHERE component_fitment_id=?", (self.config_b, fitment))

    def test_rejects_cross_configuration_wiring_insert_and_update(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "wiring_diagram_ecu_configuration_mismatch"):
            self.conn.execute(
                "INSERT INTO wiring_diagrams(configuration_id,ecu_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
                (self.config_a, self.ecu_b, "Engine", "Test diagram", "high", "approved", self.source)
            )
        diagram = self.conn.execute(
            "INSERT INTO wiring_diagrams(configuration_id,ecu_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (self.config_a, self.ecu_a, "Engine", "Test diagram", "high", "approved", self.source)
        ).lastrowid
        with self.assertRaisesRegex(sqlite3.IntegrityError, "wiring_diagram_ecu_configuration_mismatch"):
            self.conn.execute("UPDATE wiring_diagrams SET ecu_id=? WHERE diagram_id=?", (self.ecu_b, diagram))

    def test_allows_generic_records_without_ecu(self):
        self.conn.execute(
            "INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (self.dtc, self.config_a, None, "high", "approved", self.source)
        )
        self.conn.execute(
            "INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (self.component, self.config_a, None, "Generic location", "high", "approved", self.source)
        )
        self.conn.execute(
            "INSERT INTO wiring_diagrams(configuration_id,ecu_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (self.config_a, None, "Engine", "Generic diagram", "high", "approved", self.source)
        )

    def test_records_migration_version(self):
        row = self.conn.execute("SELECT name FROM schema_migrations WHERE version=11").fetchone()
        self.assertIsNotNone(row)


if __name__ == "__main__":
    unittest.main()
