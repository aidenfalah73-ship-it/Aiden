import sqlite3, tempfile, time, unittest, uuid
from pathlib import Path
from fastapi.testclient import TestClient
from starlette.requests import Request
from fastapi import HTTPException
from app import main


def _link_evidence(conn, user_id, source_id, record_type, record_id, now):
    evidence_id = conn.execute("""INSERT INTO vehicle_fitment_evidence(
        make_name,model_name,model_year,engine_code,market_code,chassis_code,
        diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,
        review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at)
        VALUES('Wire Motors','W1',2020,'W20','NA','W1-2020',
        'WIRING-TEST','B',?,?, 'Exact vehicle and technical record applicability verified',
        'approved',?,?,?,'Independent test approval',?)""",
        (source_id, f'p. 12/{record_type}/{record_id}/{uuid.uuid4().hex}', user_id, user_id + 1, now, now)).lastrowid
    conn.execute("""INSERT INTO technical_evidence_links(
        technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
        VALUES(?,?,?,?,?,?,?)""",
        (record_type, record_id, evidence_id, source_id, user_id, now,
         'Exact record evidence link reviewed'))


class _DirectResponse:
    def __init__(self, status_code, body):
        import json
        self.status_code = status_code
        self._body = body
        self.text = json.dumps(body, ensure_ascii=False)

    def json(self):
        return self._body


class WiringLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.db_path=Path(cls.tmp.name)/'wiring.sqlite'
        root=Path(__file__).resolve().parents[2]
        c=sqlite3.connect(cls.db_path)
        c.executescript((root/'database_schema_v0_1.sql').read_text())
        c.executescript((root/'migrations_002_evidence_corrections.sql').read_text())
        c.executescript((root/'migrations_007_auth_accounts.sql').read_text())
        c.executescript((root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        c.executescript((root / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        for migration in ('migrations_015_vehicle_fitment_evidence_registry.sql', 'migrations_016_vehicle_fitment_evidence_withdrawal.sql', 'migrations_017_technical_evidence_links.sql', 'migrations_019_paid_subscriptions.sql'):
            c.executescript((root / migration).read_text(encoding='utf-8'))
        now=int(time.time())
        uid=c.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",('wiring-admin@test.invalid','Wiring Admin','unused','admin','active',now,now)).lastrowid
        cls.uid=uid; cls.now=now
        src=c.execute("INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,publication_date) VALUES(?,?,?,?,?,?,?)",('OEM Wiring Manual','Test OEM','WDM-2020-01','Rev B','oem_manual','https://example.invalid/manual','2020-03-15')).lastrowid
        cls.source=src
        mk=c.execute("INSERT INTO vehicle_makes(make_name) VALUES('Wire Motors')").lastrowid
        mo=c.execute("INSERT INTO vehicle_models(make_id,model_name) VALUES(?,?)",(mk,'W1')).lastrowid
        cls.config=c.execute("INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",(mo,2020,'NA','Base','W20','approved',src)).lastrowid
        cls.diagram=c.execute("INSERT INTO wiring_diagrams(configuration_id,system_name,diagram_title,document_page,asset_ref,revision_label,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?,?)",(cls.config,'Engine management','Crank sensor circuit','12','OEM:WIRING:12','Rev A','high','approved',src)).lastrowid
        cls.pin=c.execute("INSERT INTO connector_pinouts(diagram_id,connector_ref,pin_label,terminal_function,wire_color,wire_gauge,circuit_name,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?,?,?)",(cls.diagram,'C101','1','Sensor supply','Red/White','0.5 mm²','5V reference','high','approved',src)).lastrowid
        _link_evidence(c, uid, src, 'wiring_diagrams', cls.diagram, now)
        _link_evidence(c, uid, src, 'connector_pinouts', cls.pin, now)
        cls.unlinked_diagram=c.execute("INSERT INTO wiring_diagrams(configuration_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",(cls.config,'Engine management','Unlinked approved diagram','high','approved',src)).lastrowid
        cls.unlinked_pin=c.execute("INSERT INTO connector_pinouts(diagram_id,connector_ref,pin_label,terminal_function,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",(cls.diagram,'C101','2','Unlinked terminal','high','approved',src)).lastrowid
        cls.pending_diagram=c.execute("INSERT INTO wiring_diagrams(configuration_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?)",(cls.config,'ABS','Unreviewed ABS diagram','unknown','pending_review',src)).lastrowid
        c.commit(); c.close()
        main.DB_PATH=str(cls.db_path); main.JWT_SECRET='wiring-test-secret-32-bytes-minimum!!'; main.JWT_ISSUER='https://test.aiden.invalid'; main.JWT_AUDIENCE='aiden-test'; main.ALLOW_SERVICE_TOKEN=False; main._hits.clear()
        cls.client=TestClient(main.app)
        with main.db() as db:
            user=dict(db.execute('SELECT * FROM app_users WHERE user_id=?',(uid,)).fetchone())
            token=main._issue_session(db,user,'wiring tests')['access_token']
        cls.headers={'Authorization':'Bearer '+token}
    def lookup_paid_content(self, payload=None, authenticated=True):
        payload = payload or self.payload()
        authorization = self.headers["Authorization"] if authenticated else None
        headers = []
        if authorization:
            headers.append((b"authorization", authorization.encode("latin-1")))
        scope = {
            "type": "http", "http_version": "1.1", "method": "POST",
            "scheme": "http", "path": "/v1/wiring/lookup",
            "raw_path": b"/v1/wiring/lookup", "query_string": b"",
            "headers": headers, "server": ("testserver", 80),
            "client": ("testclient", 12345), "root_path": "",
        }
        request = Request(scope)
        try:
            body = main._wiring_lookup_paid_content(
                main.VehicleQuery(**payload),
                authorization=authorization,
                request=request,
            )
            return _DirectResponse(200, body)
        except HTTPException as exc:
            return _DirectResponse(exc.status_code, {"detail": exc.detail})

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def payload(self): return {'make':'Wire Motors','model':'W1','year':2020,'engine_code':'W20','market_code':'NA','trim_name':'Base'}
    def test_returns_approved_diagram_and_pin_with_source(self):
        r=self.lookup_paid_content(self.payload())
        self.assertEqual(r.status_code,200,r.text); body=r.json()
        self.assertEqual(body['status'],'matched'); self.assertEqual(len(body['results']),1)
        self.assertEqual(body['results'][0]['diagram_title'],'Crank sensor circuit')
        self.assertEqual(body['results'][0]['pinouts'][0]['pin_label'],'1')
        self.assertEqual(body['diagrams_withheld_for_missing_or_inactive_evidence'],1)
        self.assertEqual(body['pinouts_withheld_for_missing_or_inactive_evidence'],1)
        self.assertEqual(body['results'][0]['pinouts_withheld_for_missing_or_inactive_evidence'],1)
        self.assertEqual(body['results'][0]['pinouts'][0]['pinout_id'],self.pin)
        self.assertNotIn('Unlinked approved diagram',r.text)
        self.assertNotIn('Unlinked terminal',r.text)
        self.assertEqual(body['results'][0]['pinouts'][0]['source_title'],'OEM Wiring Manual')
        self.assertEqual(body['results'][0]['source_document_number'],'WDM-2020-01')
        self.assertEqual(body['results'][0]['source_document_revision'],'Rev B')
        self.assertEqual(body['results'][0]['source_publication_date'],'2020-03-15')
        self.assertEqual(body['results'][0]['pinouts'][0]['source_document_number'],'WDM-2020-01')
        self.assertEqual(body['results'][0]['pinouts'][0]['source_document_revision'],'Rev B')
    def test_pending_diagram_is_not_exposed(self):
        r=self.lookup_paid_content(self.payload())
        self.assertEqual(len(r.json()['results']),1)
        self.assertNotIn('Unreviewed ABS diagram',str(r.json()))
    def test_authentication_required(self):
        r=self.client.post('/v1/wiring/lookup',json=self.payload())
        self.assertEqual(r.status_code,401)

    def test_authenticated_account_without_subscription_is_denied(self):
        with main.db() as conn:
            conn.execute("DELETE FROM app_subscriptions WHERE user_id=?", (self.uid,))
        r=self.client.post('/v1/wiring/lookup',headers=self.headers,json=self.payload())
        self.assertEqual(r.status_code,403)
        self.assertIn("subscription", r.text.lower())

    def test_admin_can_activate_subscription_and_read_status(self):
        now = int(time.time())
        payload = {
            "plan_code": "test-monthly",
            "starts_at": now - 5,
            "ends_at": now + 3600,
            "payment_provider": "manual-test",
            "payment_reference": "wiring-test-" + uuid.uuid4().hex,
            "note": "Payment verified by test administrator",
        }
        activated = self.client.post(
            f"/v1/admin/users/{self.uid}/subscriptions",
            headers=self.headers,
            json=payload,
        )
        self.assertEqual(activated.status_code, 201, activated.text)
        self.assertEqual(activated.json()["status"], "active")
        status = self.client.get("/v1/subscription/status", headers=self.headers)
        self.assertEqual(status.status_code, 200, status.text)
        self.assertTrue(status.json()["active"])
        self.assertEqual(status.json()["plan_code"], "test-monthly")

    def test_active_subscription_unlocks_wiring_lookup(self):
        now = int(time.time())
        with main.db() as conn:
            conn.execute(
                """INSERT INTO app_subscriptions(
                    subscription_id,user_id,plan_code,status,starts_at,ends_at,
                    activation_note,created_at,updated_at)
                   VALUES(?,?,'test-active','active',?,?,?,?,?)""",
                (str(uuid.uuid4()),self.uid,now-5,now+3600,
                 "Verified subscription fixture",now,now),
            )
        response = self.client.post(
            "/v1/wiring/lookup",
            headers=self.headers,
            json=self.payload(),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "matched")
    def test_unmatched_vehicle_does_not_return_data(self):
        p=self.payload(); p['year']=2019
        r=self.lookup_paid_content(p)
        self.assertEqual(r.status_code,200); self.assertEqual(r.json()['status'],'vehicle_not_uniquely_resolved'); self.assertEqual(r.json()['results'],[])
    def create_ecu_specific_diagram(self):
        with sqlite3.connect(self.db_path) as c:
            source_id=c.execute("SELECT source_id FROM source_documents LIMIT 1").fetchone()[0]
            ecu_id=c.execute("INSERT INTO ecu_modules(configuration_id,system_name,module_name,manufacturer,part_number,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",(self.config,'Engine management','ECM','Wire Motors','ECM-W20','high','approved',source_id)).lastrowid
            diagram_id=int(time.time_ns() % 900000000) + 100000000
            c.execute("INSERT INTO wiring_diagrams(diagram_id,configuration_id,ecu_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",(diagram_id,self.config,ecu_id,'Engine management','ECM-specific diagram','high','approved',source_id))
            _link_evidence(c, self.uid, source_id, 'wiring_diagrams', diagram_id, self.now)
        def cleanup():
            with sqlite3.connect(self.db_path) as cleanup_db:
                cleanup_db.execute("DELETE FROM wiring_diagrams WHERE ecu_id=?", (ecu_id,))
                cleanup_db.execute("DELETE FROM ecu_modules WHERE ecu_id=?", (ecu_id,))
        self.addCleanup(cleanup)
        return ecu_id

    def test_unlinked_ecu_specific_diagram_does_not_force_ecu_selection(self):
        with sqlite3.connect(self.db_path) as c:
            ecu_id = c.execute("INSERT INTO ecu_modules(configuration_id,system_name,module_name,manufacturer,part_number,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)", (self.config, 'Engine management', 'ECM', 'Wire Motors', 'ECM-UNLINKED', 'high', 'approved', self.source)).lastrowid
            diagram_id = 990000001
            c.execute("INSERT INTO wiring_diagrams(diagram_id,configuration_id,ecu_id,system_name,diagram_title,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)", (diagram_id, self.config, ecu_id, 'Engine management', 'Unlinked ECU diagram', 'high', 'approved', self.source))
        try:
            response = self.lookup_paid_content(self.payload())
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()['status'], 'matched')
            self.assertEqual(len(response.json()['results']), 1)
            self.assertNotIn('Unlinked ECU diagram', response.text)
        finally:
            with sqlite3.connect(self.db_path) as c:
                c.execute('DELETE FROM wiring_diagrams WHERE diagram_id=?', (diagram_id,))
                c.execute('DELETE FROM ecu_modules WHERE ecu_id=?', (ecu_id,))

    def test_ecu_selection_required_even_when_generic_diagram_exists(self):
        self.create_ecu_specific_diagram()
        r=self.lookup_paid_content(self.payload())
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()['status'],'ecu_required')
        self.assertEqual(r.json()['results'],[])

    def test_selected_ecu_returns_generic_and_matching_specific_diagrams_only(self):
        ecu_id=self.create_ecu_specific_diagram()
        p=self.payload(); p['ecu_id']=ecu_id
        r=self.lookup_paid_content(p)
        self.assertEqual(r.status_code,200,r.text)
        titles={x['diagram_title'] for x in r.json()['results']}
        self.assertEqual(titles,{'Crank sensor circuit','ECM-specific diagram'})

    def test_component_lookup_requires_ecu_when_specific_and_generic_fitments_coexist(self):
        with sqlite3.connect(self.db_path) as c:
            source_id=c.execute("SELECT source_id FROM source_documents LIMIT 1").fetchone()[0]
            ecu_id=c.execute("INSERT INTO ecu_modules(configuration_id,system_name,module_name,manufacturer,part_number,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",(self.config,'Engine management','ECM','Wire Motors','ECM-W20','high','approved',source_id)).lastrowid
            component_id=c.execute("INSERT INTO component_catalog(component_name,component_type,general_note) VALUES(?,?,?)",('Crankshaft position sensor','sensor','Test component')).lastrowid
            generic_fitment=c.execute("INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",(component_id,self.config,None,'Generic location','high','approved',source_id)).lastrowid
            ecu_fitment=c.execute("INSERT INTO component_fitments(component_id,configuration_id,ecu_id,location_description,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?)",(component_id,self.config,ecu_id,'ECU-specific location','high','approved',source_id)).lastrowid
            _link_evidence(c, self.uid, source_id, 'component_fitments', generic_fitment, self.now)
            _link_evidence(c, self.uid, source_id, 'component_fitments', ecu_fitment, self.now)
        def cleanup():
            with sqlite3.connect(self.db_path) as cleanup_db:
                cleanup_db.execute("DELETE FROM component_fitments WHERE component_id=?", (component_id,))
                cleanup_db.execute("DELETE FROM component_catalog WHERE component_id=?", (component_id,))
                cleanup_db.execute("DELETE FROM ecu_modules WHERE ecu_id=?", (ecu_id,))
        self.addCleanup(cleanup)
        payload=self.payload()
        response=self.client.post('/v1/components/lookup',headers=self.headers,json=payload)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['status'],'ecu_required')
        self.assertEqual(response.json()['results'],[])
        payload['ecu_id']=ecu_id
        response=self.client.post('/v1/components/lookup',headers=self.headers,json=payload)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['status'],'matched')
        locations={x['location_description'] for x in response.json()['results']}
        self.assertEqual(locations,{'Generic location','ECU-specific location'})

    def test_invalid_ecu_rejected(self):
        p=self.payload(); p['ecu_id']=99999
        r=self.lookup_paid_content(p)
        self.assertEqual(r.status_code,422)


    def test_ecu_from_another_vehicle_configuration_is_rejected(self):
        with sqlite3.connect(self.db_path) as c:
            other_config = c.execute(
                "INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,record_state,source_id) VALUES(?,?,?,?,?,?,?)",
                (c.execute("SELECT model_id FROM vehicle_models WHERE model_name='W1'").fetchone()[0],
                 2021, 'EU', 'Other', 'W21', 'approved', self.source),
            ).lastrowid
            other_ecu = c.execute(
                "INSERT INTO ecu_modules(configuration_id,system_name,module_name,manufacturer,part_number,confidence,review_state,source_id) VALUES(?,?,?,?,?,?,?,?)",
                (other_config, 'Engine management', 'ECM', 'Wire Motors', 'ECM-W21-EU',
                 'high', 'approved', self.source),
            ).lastrowid
        payload = self.payload()
        payload['ecu_id'] = other_ecu
        response = self.lookup_paid_content(payload)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertIn('not an approved module for this vehicle configuration', response.text)
