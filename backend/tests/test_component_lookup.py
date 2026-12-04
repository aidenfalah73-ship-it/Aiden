import sqlite3, tempfile, time, unittest, uuid
from pathlib import Path
from fastapi.testclient import TestClient
from app import main


def _link_evidence(conn, user_id, source_id, record_type, record_id, now):
    evidence_id = conn.execute("""INSERT INTO vehicle_fitment_evidence(
        make_name,model_name,model_year,engine_code,market_code,chassis_code,
        diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,
        review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at)
        VALUES('Component Motors','C1',2021,'C21','EU','C1-2021',
        'COMPONENT-TEST','A',?,?, 'Exact vehicle and technical record applicability verified',
        'approved',?,?,?,'Independent test approval',?)""",
        (source_id, f'p. 4/{record_type}/{record_id}/{uuid.uuid4().hex}', user_id, user_id + 1, now, now)).lastrowid
    conn.execute("""INSERT INTO technical_evidence_links(
        technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
        VALUES(?,?,?,?,?,?,?)""",
        (record_type, record_id, evidence_id, source_id, user_id, now,
         'Exact record evidence link reviewed'))


class ComponentLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / 'components.sqlite'
        root = Path(__file__).resolve().parents[2]
        c = sqlite3.connect(cls.db_path)
        c.executescript((root / 'database_schema_v0_1.sql').read_text())
        c.executescript((root / 'migrations_002_evidence_corrections.sql').read_text())
        c.executescript((root / 'migrations_007_auth_accounts.sql').read_text())
        c.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        c.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        for migration in ('migrations_015_vehicle_fitment_evidence_registry.sql', 'migrations_016_vehicle_fitment_evidence_withdrawal.sql', 'migrations_017_technical_evidence_links.sql'):
            c.executescript((root / migration).read_text(encoding='utf-8'))
        now = int(time.time())
        uid = c.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
            ('component-admin@test.invalid', 'Component Admin', 'unused', 'admin', 'active', now, now)).lastrowid
        src = c.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES(?,?,?,?)",
            ('OEM Engine Management Manual', 'Test OEM', 'oem_manual', 'https://example.invalid/engine-manual')).lastrowid
        mk = c.execute("INSERT INTO vehicle_makes(make_name) VALUES('Component Motors')").lastrowid
        mo = c.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?,?)", (mk, 'C1')).lastrowid
        cls.config = c.execute("INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (mo, 2021, 'EU', 'Base', 'C21', 'approved', src)).lastrowid
        cls.component = c.execute("INSERT INTO component_catalog(component_name,component_type,general_note) VALUES(?,?,?)",
            ('Crankshaft position sensor', 'sensor', 'Engine speed/position input')).lastrowid
        cls.fitment = c.execute("INSERT INTO component_fitments(component_id,configuration_id,location_description,access_note,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",
            (cls.component, cls.config, 'Near the crankshaft pulley', 'Disconnect battery before removal', 'high', 'approved', src)).lastrowid
        _link_evidence(c, uid, src, 'component_fitments', cls.fitment, now)
        cls.test = c.execute("INSERT INTO component_tests(component_fitment_id,test_name,required_tools,test_conditions,procedure_text,expected_value,unit,pass_fail_criteria,safety_note,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (cls.fitment, 'Resistance check', 'Digital multimeter', 'Ignition OFF; connector disconnected', 'Measure across specified sensor terminals per OEM procedure', 'See OEM specification', None, 'Compare only with the cited OEM specification', 'Do not apply battery voltage to sensor terminals', 'high', 'approved', src)).lastrowid
        _link_evidence(c, uid, src, 'component_tests', cls.test, now)
        c.execute("INSERT INTO component_tests(component_fitment_id,test_name,procedure_text,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (cls.fitment, 'Unlinked test', 'Unlinked procedure must remain hidden', 'high', 'approved', src))
        cls.unlinked_fitment = c.execute("INSERT INTO component_fitments(component_id,configuration_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (cls.component, cls.config, 'Unlinked approved location', 'high', 'approved', src)).lastrowid
        pending = c.execute("INSERT INTO component_fitments(component_id,configuration_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (cls.component, cls.config, 'Unreviewed location', 'unknown', 'pending_review', src)).lastrowid
        c.execute("INSERT INTO component_tests(component_fitment_id,test_name,procedure_text,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",
            (pending, 'Unreviewed test', 'Unverified procedure', 'unknown', 'approved', src))
        c.commit(); c.close()
        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = 'component-test-secret-32-bytes-minimum!!'
        main.JWT_ISSUER = 'https://test.aiden.invalid'; main.JWT_AUDIENCE = 'aiden-test'
        main.ALLOW_SERVICE_TOKEN = False; main._hits.clear()
        cls.client = TestClient(main.app)
        with main.db() as db:
            user = dict(db.execute('SELECT * FROM app_users WHERE user_id=?', (uid,)).fetchone())
            token = main._issue_session(db, user, 'component tests')['access_token']
        cls.headers = {'Authorization': 'Bearer ' + token}

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def payload(self):
        return {'make':'Component Motors','model':'C1','year':2021,'engine_code':'C21','market_code':'EU','trim_name':'Base'}

    def test_returns_approved_component_and_test_with_source(self):
        r = self.client.post('/v1/components/lookup', headers=self.headers, json=self.payload())
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json(); self.assertEqual(body['status'], 'matched')
        self.assertEqual(len(body['results']), 1)
        item = body['results'][0]
        self.assertEqual(item['component_name'], 'Crankshaft position sensor')
        self.assertEqual(item['fitment_source_title'], 'OEM Engine Management Manual')
        self.assertEqual(item['fitment_source_type'], 'oem_manual')
        self.assertIn('fitment_source_accessed_at', item)
        self.assertEqual(len(item['tests']), 1)
        self.assertEqual(item['tests'][0]['component_test_id'], self.test)
        self.assertEqual(item['tests_withheld_for_missing_or_inactive_evidence'], 1)
        self.assertEqual(body['fitments_withheld_for_missing_or_inactive_evidence'], 1)
        self.assertEqual(body['tests_withheld_for_missing_or_inactive_evidence'], 1)
        self.assertNotIn('Unlinked approved location', r.text)
        self.assertNotIn('Unlinked test', r.text)
        self.assertEqual(item['tests'][0]['test_source_title'], 'OEM Engine Management Manual')
        self.assertEqual(item['tests'][0]['test_source_type'], 'oem_manual')
        self.assertIn('Do not apply battery voltage', item['tests'][0]['safety_note'])

    def test_pending_fitment_and_its_test_are_not_exposed(self):
        r = self.client.post('/v1/components/lookup', headers=self.headers, json=self.payload())
        self.assertNotIn('Unreviewed location', r.text)
        self.assertNotIn('Unreviewed test', r.text)

    def test_unlinked_ecu_specific_fitment_does_not_force_ecu_selection(self):
        with sqlite3.connect(self.db_path) as c:
            ecu_id = c.execute("INSERT INTO ecu_modules(configuration_id,system_name,module_name,manufacturer,part_number,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)", (self.config, 'Engine management', 'ECM', 'Component Motors', 'ECM-C21', 'high', 'approved', 1)).lastrowid
            fitment_id = c.execute("INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)", (self.component, self.config, ecu_id, 'Unlinked ECU location', 'high', 'approved', 1)).lastrowid
        try:
            response = self.client.post('/v1/components/lookup', headers=self.headers, json=self.payload())
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()['status'], 'matched')
            self.assertEqual(len(response.json()['results']), 1)
            self.assertNotIn('Unlinked ECU location', response.text)
        finally:
            with sqlite3.connect(self.db_path) as c:
                c.execute('DELETE FROM component_fitments WHERE component_fitment_id=?', (fitment_id,))
                c.execute('DELETE FROM ecu_modules WHERE ecu_id=?', (ecu_id,))

    def test_unknown_vehicle_returns_no_component_data(self):
        p = self.payload(); p['year'] = 2020
        r = self.client.post('/v1/components/lookup', headers=self.headers, json=p)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['status'], 'vehicle_not_uniquely_resolved')
        self.assertEqual(r.json()['results'], [])

    def test_component_lookup_is_public_without_authentication(self):
        response = self.client.post('/v1/components/lookup', json=self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'matched')
        self.assertEqual(len(response.json()['results']), 1)

if __name__ == '__main__': unittest.main()
