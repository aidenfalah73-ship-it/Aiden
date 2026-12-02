import sqlite3, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class VehicleIdentificationMigrationTests(unittest.TestCase):
    def test_vds_scope_and_non_approval(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'aiden.sqlite'
            c=sqlite3.connect(db)
            c.executescript((ROOT/'database_schema_v0_1.sql').read_text(encoding='utf-8'))
            for name in ['migrations_002_evidence_corrections.sql','migrations_003_oem_bulletin_seed.sql','migrations_004_toyota_corolla_seed.sql','migrations_005_vehicle_identification.sql']:
                c.executescript((ROOT/name).read_text(encoding='utf-8'))
            rows=c.execute("SELECT model_year,market_code,engine_code,vds_codes_json,drivetrain_code,record_state FROM vehicle_configurations WHERE model_id=(SELECT model_id FROM vehicle_models WHERE model_name='Corolla') ORDER BY model_year").fetchall()
            self.assertEqual(len(rows),3)
            self.assertEqual(rows[0][3],'["BURHE"]')
            self.assertEqual(rows[0][4],'FWD')
            self.assertEqual(rows[2][3],'["B4RBE","M4RCE","P4RCE","S4RCE","T4RCE"]')
            self.assertEqual(rows[2][4],'2WD')
            self.assertTrue(all(r[1]=='USA' for r in rows))
            self.assertTrue(all(r[5]=='pending_review' for r in rows))
            self.assertEqual(c.execute('SELECT count(*) FROM schema_migrations WHERE version=5').fetchone()[0],1)
            # Re-applying migration is not expected because SQLite ALTER TABLE is not idempotent;
            # the migration runner must skip already-recorded versions.
            c.close()
    def test_json_array_constraint(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'aiden.sqlite'; c=sqlite3.connect(db)
            c.executescript((ROOT/'database_schema_v0_1.sql').read_text(encoding='utf-8'))
            for name in ['migrations_002_evidence_corrections.sql','migrations_003_oem_bulletin_seed.sql','migrations_004_toyota_corolla_seed.sql','migrations_005_vehicle_identification.sql']:
                c.executescript((ROOT/name).read_text(encoding='utf-8'))
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("UPDATE vehicle_configurations SET vds_codes_json='not-json' WHERE configuration_id=8")
            c.close()
if __name__=='__main__': unittest.main(verbosity=2)
