from pathlib import Path
import sqlite3, tempfile, unittest, json
ROOT=Path(__file__).resolve().parent
class PriusFuseSeedTests(unittest.TestCase):
    def build(self, td):
        db=Path(td)/'aiden.sqlite'
        c=sqlite3.connect(db)
        c.execute('PRAGMA foreign_keys=ON')
        for name in ['database_schema_v0_1.sql','migrations_002_evidence_corrections.sql','migrations_003_oem_bulletin_seed.sql','migrations_004_toyota_corolla_seed.sql','migrations_005_vehicle_identification.sql','migrations_006_toyota_prius_2007_fuses.sql']:
            c.executescript((ROOT/name).read_text(encoding='utf-8'))
        return c
    def test_scope_counts_and_pending_gate(self):
        with tempfile.TemporaryDirectory() as td:
            c=self.build(td)
            cfg=c.execute("SELECT configuration_id FROM vehicle_configurations WHERE model_year=2007 AND market_code='USA' AND engine_code='1NZ-FXE'").fetchone()
            self.assertIsNotNone(cfg)
            cid=cfg[0]
            self.assertEqual(c.execute('SELECT COUNT(*) FROM fuse_boxes WHERE configuration_id=?',(cid,)).fetchone()[0],4)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM fuse_positions p JOIN fuse_boxes b USING(fuse_box_id) WHERE b.configuration_id=?',(cid,)).fetchone()[0],52)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM fuse_positions p JOIN fuse_boxes b USING(fuse_box_id) WHERE b.configuration_id=? AND p.review_state='pending_review'",(cid,)).fetchone()[0],52)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM v_published_fuse_positions WHERE configuration_id=?',(cid,)).fetchone()[0],0)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM relay_positions r JOIN fuse_boxes b USING(fuse_box_id) WHERE b.configuration_id=?',(cid,)).fetchone()[0],0)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM technical_evidence e JOIN fuse_positions p ON e.target_record_id=p.fuse_position_id JOIN fuse_boxes b USING(fuse_box_id) WHERE e.target_table=\'fuse_positions\' AND b.configuration_id=?',(cid,)).fetchone()[0],52)
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            c.close()
    def test_headlamp_variants_and_unresolved_location(self):
        with tempfile.TemporaryDirectory() as td:
            c=self.build(td)
            rows=c.execute("SELECT p.slot_label,p.amperage_a,p.physical_note FROM fuse_positions p JOIN fuse_boxes b USING(fuse_box_id) WHERE b.configuration_id=(SELECT configuration_id FROM vehicle_configurations WHERE model_year=2007 AND market_code='USA' AND engine_code='1NZ-FXE') AND p.fuse_number='H-LP LO RH' ORDER BY p.slot_label").fetchall()
            self.assertEqual({(r[1], 'HID' in r[0] or 'HALOGEN' in r[0]) for r in rows},{(15.0,True),(10.0,True)})
            self.assertTrue(all('Applicability:' in r[2] for r in rows))
            box=c.execute("SELECT location_type,confidence,location_detail FROM fuse_boxes WHERE box_name LIKE 'Unresolved fuse schedule group%'").fetchone()
            self.assertEqual(box[0],'other'); self.assertEqual(box[1],'unknown'); self.assertIn('unassigned',box[2])
            c.close()
    def test_json_matches_seed_and_covers_positions(self):
        with tempfile.TemporaryDirectory() as td:
            c=self.build(td)
            data=json.loads((ROOT/'data/toyota_prius_2007_usa_fuses_v0_8.json').read_text(encoding='utf-8'))
            self.assertEqual(len(data['fuse_positions']),52)
            self.assertEqual(set(x['slot_number'] for x in data['fuse_positions']),set(range(1,51)))
            self.assertEqual(data['vehicle_scope']['market'],'USA')
            self.assertEqual(data['relay_data']['status'],'not_provided_by_this_source')
            self.assertEqual(data['data_state'],'pending_review')
            cid=c.execute("SELECT configuration_id FROM vehicle_configurations WHERE model_year=2007 AND market_code='USA' AND engine_code='1NZ-FXE'").fetchone()[0]
            dbrows=c.execute('SELECT p.slot_label,p.fuse_number,p.amperage_a FROM fuse_positions p JOIN fuse_boxes b USING(fuse_box_id) WHERE b.configuration_id=?',(cid,)).fetchall()
            self.assertEqual(len(dbrows),52)
            self.assertTrue(all(x['review_state']=='pending_review' for x in data['fuse_positions']))
            self.assertEqual(c.execute('SELECT COUNT(*) FROM technical_evidence e JOIN fuse_positions p ON e.target_record_id=p.fuse_position_id JOIN fuse_boxes b USING(fuse_box_id) WHERE e.target_table=\'fuse_positions\' AND b.configuration_id=?',(cid,)).fetchone()[0],52)
            c.close()
    def test_critical_values_and_source(self):
        with tempfile.TemporaryDirectory() as td:
            c=self.build(td)
            src=c.execute("SELECT source_id,url FROM source_documents WHERE document_number='OM47568U'").fetchone()
            self.assertIsNotNone(src); self.assertIn('techinfo.toyota.com',src[1])
            cid=c.execute("SELECT configuration_id FROM vehicle_configurations WHERE model_year=2007 AND market_code='USA' AND engine_code='1NZ-FXE'").fetchone()[0]
            def fuse(slot, code):
                return c.execute("SELECT p.amperage_a FROM fuse_positions p JOIN fuse_boxes b USING(fuse_box_id) WHERE b.configuration_id=? AND p.slot_label=? AND p.fuse_number=?",(cid,slot,code)).fetchone()[0]
            self.assertEqual(fuse('50','MAIN'),120.0)
            self.assertEqual(fuse('49','DC/DS-5'),5.0)
            self.assertEqual(fuse('44','CHS W/P'),10.0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=6").fetchone()[0],1)
            c.close()
if __name__=='__main__': unittest.main(verbosity=2)
