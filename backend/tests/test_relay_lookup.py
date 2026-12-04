import sqlite3, tempfile, time, unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main

class RelayLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.db_path=Path(cls.tmp.name)/'relay.sqlite'
        root=Path(__file__).resolve().parents[2]
        c=sqlite3.connect(cls.db_path)
        c.executescript((root/'database_schema_v0_1.sql').read_text())
        c.executescript((root/'migrations_002_evidence_corrections.sql').read_text())
        c.executescript((root/'migrations_007_auth_accounts.sql').read_text())
        c.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        c.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        c.executescript((root / "migrations_015_vehicle_fitment_evidence_registry.sql").read_text(encoding="utf-8"))
        c.executescript((root / "migrations_016_vehicle_fitment_evidence_withdrawal.sql").read_text(encoding="utf-8"))
        c.executescript((root / "migrations_017_technical_evidence_links.sql").read_text(encoding="utf-8"))
        now=int(time.time())
        uid=c.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",('relay-admin@test.invalid','Relay Admin','unused','admin','active',now,now)).lastrowid
        src=c.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",('OEM Fuse Box Manual','Test OEM','oem_manual','https://example.invalid/relay-manual')).lastrowid
        mk=c.execute("INSERT INTO vehicle_makes(make_name) VALUES('Relay Motors')").lastrowid
        mo=c.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?,?)",(mk,'R1')).lastrowid
        cfg=c.execute("INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",(mo,2021,'EU','Sport','R20','approved',src)).lastrowid
        box=c.execute("INSERT INTO fuse_boxes(configuration_id,box_name,location_type,location_detail,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",(cfg,'Engine compartment fuse box','engine_bay','Left side of engine compartment','high','approved',src)).lastrowid
        relay_id=c.execute("INSERT INTO relay_positions(fuse_box_id,position_label,relay_number,relay_function,physical_note,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",(box,'R3','K3','Cooling fan relay','Behind upper cover','high','approved',src)).lastrowid
        evidence_id=c.execute(
            """INSERT INTO vehicle_fitment_evidence(make_name,model_name,model_year,engine_code,market_code,chassis_code,diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at)
            VALUES('Relay Motors','R1',2021,'R20','EU','R1-2021','OEM-RELAY-MANUAL','A',?,'p. 3','Exact vehicle and relay box scope supported by source','approved',?,?,?,'Independent test fixture review',?)""",
            (src,uid,uid+1,now,now)).lastrowid
        c.execute(
            """INSERT INTO technical_evidence_links(technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
            VALUES('relay_positions',?,?,?,?,?,'Exact relay record evidence link')""",
            (relay_id,evidence_id,src,uid,now))
        c.execute("INSERT INTO relay_positions(fuse_box_id,position_label,relay_number,relay_function,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",(box,'R4','K4','Unreviewed horn relay','unknown','pending_review',src))
        c.commit(); c.close()
        main.DB_PATH=str(cls.db_path); main.JWT_SECRET='relay-test-secret-32-bytes-minimum!!'; main.JWT_ISSUER='https://test.aiden.invalid'; main.JWT_AUDIENCE='aiden-test'; main.ALLOW_SERVICE_TOKEN=False; main._hits.clear()
        cls.client=TestClient(main.app)
        with main.db() as db:
            user=dict(db.execute('SELECT * FROM app_users WHERE user_id=?',(uid,)).fetchone())
            token=main._issue_session(db,user,'relay tests')['access_token']
        cls.headers={'Authorization':'Bearer '+token}
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def payload(self): return {'make':'Relay Motors','model':'R1','year':2021,'engine_code':'R20','market_code':'EU','trim_name':'Sport'}
    def test_returns_approved_relay_with_source(self):
        r=self.client.post('/v1/relays/lookup',headers=self.headers,json=self.payload())
        self.assertEqual(r.status_code,200,r.text); b=r.json()
        self.assertEqual(b['status'],'matched'); self.assertEqual(len(b['results']),1)
        self.assertEqual(b['results'][0]['relay_number'],'K3')
        self.assertEqual(b['results'][0]['source_title'],'OEM Fuse Box Manual')
    def test_pending_relay_is_not_exposed(self):
        b=self.client.post('/v1/relays/lookup',headers=self.headers,json=self.payload()).json()
        self.assertNotIn('Unreviewed horn relay',str(b))
    def test_relay_lookup_is_public_without_authentication(self):
        response = self.client.post('/v1/relays/lookup', json=self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'matched')
    def test_unmatched_vehicle_returns_no_data(self):
        p=self.payload(); p['year']=2020
        b=self.client.post('/v1/relays/lookup',headers=self.headers,json=p).json()
        self.assertEqual(b['status'],'vehicle_not_uniquely_resolved'); self.assertEqual(b['results'],[])
    def test_location_filter(self):
        p=self.payload(); p['location_type']='interior'
        b=self.client.post('/v1/relays/lookup',headers=self.headers,json=p).json()
        self.assertEqual(b['status'],'no_approved_data')

if __name__=='__main__': unittest.main()
