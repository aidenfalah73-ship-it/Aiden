import asyncio
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from app import main


class AssistantGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "assistant.sqlite"
        schema = Path(__file__).resolve().parents[2] / "database_schema_v0_1.sql"
        conn = sqlite3.connect(cls.db_path)
        conn.executescript(schema.read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_007_auth_accounts.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_014_refresh_retry_recovery.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_015_vehicle_fitment_evidence_registry.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_016_vehicle_fitment_evidence_withdrawal.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_017_technical_evidence_links.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_018_dtc_diagnostic_step_evidence_links.sql").read_text(encoding="utf-8"))
        conn.executescript((schema.parent / "migrations_018_dtc_diagnostic_step_evidence.sql").read_text(encoding="utf-8"))
        conn.execute(
            "INSERT INTO source_documents(source_id,title,publisher,source_type,url) VALUES(1,?,?,?,?)",
            ("Honda Civic 2010 service reference", "Honda", "oem_manual", "https://example.invalid/honda-manual"),
        )
        conn.execute("INSERT INTO vehicle_makes(make_id,make_name) VALUES(1,'Honda')")
        conn.execute("INSERT INTO vehicle_models(model_id,make_id,model_name,platform_code) VALUES(1,1,'Civic','FA')")
        conn.execute(
            """INSERT INTO vehicle_configurations(
                configuration_id,model_id,model_year,market_code,trim_name,engine_code,
                record_state,source_id
            ) VALUES(1,1,2010,'US','LX','R18A','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_catalog(
                dtc_id,code,code_scope,system_name,title,interpretation,confidence,review_state,source_id
            ) VALUES(1,'P0101','generic','Engine','Mass or Volume Air Flow A Circuit Range/Performance',
                     'Airflow signal plausibility fault; inspect the circuit and operating conditions.',
                     'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_fitments(
                dtc_fitment_id,dtc_id,configuration_id,ecu_id,confidence,review_state,source_id
            ) VALUES(1,1,1,NULL,'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO ecu_modules(
                ecu_id,configuration_id,system_name,module_name,manufacturer,confidence,review_state,source_id
            ) VALUES(10,1,'Engine','ECM','Honda','high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_diagnostic_steps(
                step_id,dtc_fitment_id,step_order,procedure_text,expected_result,interpretation,
                confidence,review_state,source_id
            ) VALUES(1,1,1,'Inspect the intake duct for disconnection or damage.',
                     'No cracks or loose connections.','If damaged, repair and continue diagnosis.',
                     'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_catalog(
                dtc_id,code,code_scope,system_name,title,interpretation,confidence,review_state,source_id
            ) VALUES(2,'P0300','generic','Engine','Random/Multiple Cylinder Misfire',
                     'Misfire detected; this does not identify a failed component.',
                     'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_fitments(
                dtc_fitment_id,dtc_id,configuration_id,ecu_id,confidence,review_state,source_id
            ) VALUES(2,2,1,10,'high','approved',1)"""
        )
        # Approved data without immutable record-level evidence must remain hidden.
        conn.execute(
            """INSERT INTO dtc_catalog(
                dtc_id,code,code_scope,system_name,title,interpretation,confidence,review_state,source_id
            ) VALUES(3,'P0420','generic','Engine','Catalyst system efficiency below threshold',
                     'Fixture-only unsupported DTC record.','high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_fitments(
                dtc_fitment_id,dtc_id,configuration_id,ecu_id,confidence,review_state,source_id
            ) VALUES(3,3,1,NULL,'high','approved',1)"""
        )
        # Catalog definition has evidence, but its vehicle fitment deliberately does not.
        conn.execute(
            """INSERT INTO dtc_catalog(
                dtc_id,code,code_scope,system_name,title,interpretation,confidence,review_state,source_id
            ) VALUES(4,'P0430','generic','Engine','Catalyst system efficiency below threshold bank 2',
                     'Fixture-only record with catalog evidence only.','high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_fitments(
                dtc_fitment_id,dtc_id,configuration_id,ecu_id,confidence,review_state,source_id
            ) VALUES(4,4,1,NULL,'high','approved',1)"""
        )
        conn.commit()
        conn.close()

        main.DB_PATH = str(cls.db_path)
        main.JWT_SECRET = "test-only-jwt-secret-32-bytes-minimum!!"
        main.JWT_ISSUER = "https://test.aiden.invalid"
        main.JWT_AUDIENCE = "aiden-test"
        main.ALLOW_SERVICE_TOKEN = False
        now = int(time.time())
        conn = sqlite3.connect(cls.db_path)
        user_id = conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                     ("tech@example.test", "Test Technician", "not-used", "technician", "active", now, now)).lastrowid
        cls.admin_user_id = conn.execute(
            "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
            ("admin@example.test", "Test Admin", "not-used", "admin", "active", now, now),
        ).lastrowid
        evidence_id = conn.execute(
            """INSERT INTO vehicle_fitment_evidence(
                make_name,model_name,model_year,engine_code,market_code,chassis_code,
                diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,
                review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at
            ) VALUES('Honda','Civic',2010,'R18A','US','FA-2010','Honda Civic FA EWD','A',1,
                     'p. 1','Exact Honda Civic 2010 R18A US vehicle scope for DTC test data',
                     'approved',?,?,?,?,?)""",
            (user_id, user_id, now, "Test-fixture approval", now),
        ).lastrowid
        cls.evidence_id = evidence_id
        for dtc_id, fitment_id in ((1, 1), (2, 2)):
            conn.execute(
                """INSERT INTO technical_evidence_links(
                    technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
                ) VALUES('dtc_catalog',?,?,1,?,?,'Exact DTC definition record evidence')""",
                (dtc_id, evidence_id, user_id, now),
            )
            conn.execute(
                """INSERT INTO technical_evidence_links(
                    technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
                ) VALUES('dtc_fitments',?,?,1,?,?,'Exact vehicle DTC fitment record evidence')""",
                (fitment_id, evidence_id, user_id, now),
            )
        conn.execute(
            """INSERT INTO technical_evidence_links(
                technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
            ) VALUES('dtc_catalog',4,?,1,?,?,'Catalog definition evidence only; fitment evidence intentionally absent')""",
            (evidence_id, user_id, now),
        )
        # Separate fixture for exercising the admin step-link path without
        # mutating the deliberately-unlinked P0101 step used by the fail-closed test.
        conn.execute(
            """INSERT INTO dtc_catalog(
                dtc_id,code,code_scope,system_name,title,interpretation,confidence,review_state,source_id
            ) VALUES(5,'P0999','generic','Engine','Fixture DTC for step evidence linking',
                     'Test-only DTC entry used to validate direct step evidence linking.',
                     'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_fitments(
                dtc_fitment_id,dtc_id,configuration_id,ecu_id,confidence,review_state,source_id
            ) VALUES(5,5,1,NULL,'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_diagnostic_steps(
                step_id,dtc_fitment_id,step_order,procedure_text,expected_result,interpretation,
                confidence,review_state,source_id
            ) VALUES(2,5,1,'Fixture diagnostic step for evidence-link tests.',
                     'Fixture expected result.','Fixture interpretation.',
                     'high','approved',1)"""
        )
        conn.execute(
            """INSERT INTO dtc_diagnostic_steps(
                step_id,dtc_fitment_id,step_order,procedure_text,expected_result,interpretation,
                confidence,review_state,source_id
            ) VALUES(3,5,2,'Second isolated candidate step for queue tests.',
                     'Fixture expected result.','Fixture interpretation.',
                     'high','approved',1)"""
        )
        for kind, record_id in (("dtc_catalog", 5), ("dtc_fitments", 5)):
            conn.execute(
                """INSERT INTO technical_evidence_links(
                    technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
                ) VALUES(?,?,?,1,?,?,'Exact evidence for isolated step-link fixture')""",
                (kind, record_id, evidence_id, user_id, now),
            )
        conn.commit(); conn.close()
        main.OPENAI_API_KEY = "test-server-key"
        main.OPENAI_MODEL = "test-model"
        main.AI_RATE_LIMIT = 20
        cls.client = TestClient(main.app)
        with main.db() as auth_conn:
            user = dict(auth_conn.execute("SELECT * FROM app_users WHERE email_normalized='tech@example.test'").fetchone())
            access_token = main._issue_session(auth_conn, user, "assistant test suite")["access_token"]
        cls.headers = {"Authorization": "Bearer " + access_token}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        main._ai_hits.clear()
        main.OPENAI_API_KEY = "test-server-key"
        main.OPENAI_MODEL = "test-model"

    def payload(self, **extra):
        body = {
            "make": "Honda", "model": "Civic", "year": 2010,
            "engine_code": "R18A", "market_code": "US", "trim_name": "LX",
            "question": "ما خطوات التشخيص الأولية؟"
        }
        body.update(extra)
        return body


    def test_responses_api_request_is_server_side_and_non_stored(self):
        captured = {}

        class FakeResponse:
            status_code = 200
            def json(self):
                return {"output": [{"type": "message", "content": [
                    {"type": "output_text", "text": "إجابة اختبارية"}
                ]}]}

        class FakeAsyncClient:
            def __init__(self, timeout):
                captured["timeout"] = timeout
            async def __aenter__(self):
                return self
            async def __aexit__(self, exc_type, exc, tb):
                return False
            async def post(self, url, headers, json):
                captured["url"] = url
                captured["headers"] = headers
                captured["payload"] = json
                return FakeResponse()

        with patch.object(main.httpx, "AsyncClient", FakeAsyncClient):
            answer = asyncio.run(main.request_openai_response("سياق اختبار"))

        self.assertEqual(answer, "إجابة اختبارية")
        self.assertEqual(captured["url"], "https://api.openai.com/v1/responses")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer test-server-key")
        self.assertTrue(captured["payload"]["store"] is False)
        self.assertEqual(captured["payload"]["model"], "test-model")
        self.assertNotIn("OPENAI_API_KEY", captured["payload"])


    def test_dtc_lookup_does_not_leak_ecu_specific_fitment_without_ecu(self):
        base = self.payload(dtc_code="P0300")
        base["code"] = base.pop("dtc_code")
        base.pop("question")
        with patch.object(main, "authorize", return_value=None):
            response = self.client.post("/v1/dtc/lookup", json=base, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ecu_required")
        base["ecu_id"] = 10
        with patch.object(main, "authorize", return_value=None):
            exact = self.client.post("/v1/dtc/lookup", json=base, headers=self.headers)
        self.assertEqual(exact.status_code, 200)
        self.assertEqual(exact.json()["status"], "matched")

    def test_candidate_endpoint_requires_admin_authorization(self):
        unauthenticated = self.client.get("/v1/admin/dtc/diagnostic-steps/evidence-link-candidates")
        self.assertEqual(unauthenticated.status_code, 401)
        technician = self.client.get(
            "/v1/admin/dtc/diagnostic-steps/evidence-link-candidates", headers=self.headers
        )
        self.assertEqual(technician.status_code, 403)

    def test_approved_evidence_queue_supports_exact_source_filter(self):
        with patch.object(main, "authorize", return_value=None), \
             patch.object(main, "require_roles", return_value={"user_id": self.admin_user_id}):
            response = self.client.get(
                "/v1/admin/vehicle-fitment-evidence/review-queue?review_state=approved&source_id=1"
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["source_id_filter"], 1)
        self.assertGreaterEqual(response.json()["total"], 1)
        self.assertTrue(all(item["source_id"] == 1 for item in response.json()["items"]))

    def test_admin_candidate_queue_lists_only_approved_steps_without_live_evidence(self):
        with patch.object(main, "authorize", return_value=None), \
             patch.object(main, "require_roles", return_value={"user_id": self.admin_user_id}):
            response = self.client.get("/v1/admin/dtc/diagnostic-steps/evidence-link-candidates?code=P0999")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertTrue(data["read_only"])
        self.assertEqual(data["total"], 1)
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["items"][0]["step_id"], 3)
        self.assertEqual(data["items"][0]["step_source_id"], 1)
        self.assertEqual(data["items"][0]["make_name"], "Honda")

    def test_admin_candidate_queue_excludes_steps_after_live_evidence_link(self):
        with main.db() as conn:
            conn.execute("""INSERT INTO dtc_catalog(
                dtc_id,code,code_scope,system_name,title,interpretation,confidence,review_state,source_id
            ) VALUES(6,'P0888','generic','Engine','Candidate exclusion fixture',
                     'Fixture-only DTC candidate.','high','approved',1)""")
            conn.execute("""INSERT INTO dtc_fitments(
                dtc_fitment_id,dtc_id,configuration_id,ecu_id,confidence,review_state,source_id
            ) VALUES(6,6,1,NULL,'high','approved',1)""")
            conn.execute("""INSERT INTO dtc_diagnostic_steps(
                step_id,dtc_fitment_id,step_order,procedure_text,expected_result,interpretation,
                confidence,review_state,source_id
            ) VALUES(6,6,1,'Independent exclusion test step.','Fixture result.',
                     'Fixture interpretation.','high','approved',1)""")
        payload = {
            "evidence_id": self.evidence_id,
            "chassis_code_confirmed": True,
            "diagram_revision_confirmed": True,
            "reason": "تمت مراجعة صفحة المصدر ونطاق السيارة ورمز الشاصي وإصدار المخطط بعناية.",
        }
        with patch.object(main, "authorize", return_value=None), \
             patch.object(main, "require_roles", return_value={"user_id": self.admin_user_id}):
            linked = self.client.post("/v1/admin/dtc/diagnostic-steps/6/evidence-link", json=payload)
            response = self.client.get("/v1/admin/dtc/diagnostic-steps/evidence-link-candidates?code=P0888")
        self.assertEqual(linked.status_code, 201, linked.text)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["total"], 0)

    def test_admin_can_link_dtc_step_to_exact_approved_evidence(self):
        payload = {
            "evidence_id": self.evidence_id,
            "chassis_code_confirmed": True,
            "diagram_revision_confirmed": True,
            "reason": "راجعت صفحة المصدر وتأكدت من نطاق السيارة ورمز الشاصي وإصدار المخطط.",
        }
        with patch.object(main, "authorize", return_value=None), \
             patch.object(main, "require_roles", return_value={"user_id": self.admin_user_id}):
            linked = self.client.post(
                "/v1/admin/dtc/diagnostic-steps/2/evidence-link", json=payload
            )
        self.assertEqual(linked.status_code, 201, linked.text)
        self.assertEqual(linked.json()["status"], "linked")
        self.assertTrue(linked.json()["manual_chassis_and_diagram_review_recorded"])

        body = self.payload(code="P0999")
        body.pop("question")
        with patch.object(main, "authorize", return_value=None):
            lookup = self.client.post("/v1/dtc/lookup", json=body, headers=self.headers)
        self.assertEqual(lookup.status_code, 200)
        steps = lookup.json()["results"][0]["diagnostic_steps"]
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["step_id"], 2)
        self.assertEqual(len(steps[0]["evidence_links"]), 1)

    def test_admin_cannot_link_step_to_mismatched_vehicle_evidence(self):
        with main.db() as conn:
            bad_evidence_id = conn.execute(
                """INSERT INTO vehicle_fitment_evidence(
                    make_name,model_name,model_year,engine_code,market_code,chassis_code,
                    diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,
                    review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at
                ) VALUES('Honda','Accord',2010,'R18A','US','CP-2010','Accord EWD','A',1,
                         'p. 2','Approved evidence for a different vehicle model',
                         'approved',?,?,?,?,?)""",
                (self.admin_user_id, self.admin_user_id, int(time.time()),
                 "Independent test fixture review", int(time.time())),
            ).lastrowid
        payload = {
            "evidence_id": bad_evidence_id,
            "chassis_code_confirmed": True,
            "diagram_revision_confirmed": True,
            "reason": "تمت مراجعة المصدر لكن نطاق الموديل لا يطابق خطوة التشخيص.",
        }
        with patch.object(main, "authorize", return_value=None), \
             patch.object(main, "require_roles", return_value={"user_id": self.admin_user_id}):
            response = self.client.post(
                "/v1/admin/dtc/diagnostic-steps/2/evidence-link", json=payload
            )
        self.assertEqual(response.status_code, 409)
        self.assertIn("model", response.text)

    def test_step_link_requires_manual_chassis_and_diagram_confirmation(self):
        payload = {
            "evidence_id": self.evidence_id,
            "reason": "تمت مراجعة المصدر لكن لم يتم تأكيد الشاصي وإصدار المخطط.",
        }
        with patch.object(main, "authorize", return_value=None), \
             patch.object(main, "require_roles", return_value={"user_id": self.admin_user_id}):
            response = self.client.post(
                "/v1/admin/dtc/diagnostic-steps/2/evidence-link", json=payload
            )
        self.assertEqual(response.status_code, 409)

    def test_dtc_lookup_returns_only_approved_vehicle_specific_diagnostic_steps(self):
        body = self.payload(code="P0101")
        body.pop("question")
        with patch.object(main, "authorize", return_value=None):
            response = self.client.post("/v1/dtc/lookup", json=body, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "matched")
        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(data["results"][0]["diagnostic_steps"], [])
        self.assertEqual(data["results"][0]["diagnostic_steps_withheld_for_missing_record_evidence"], 1)
        self.assertEqual(data["diagnostic_steps_withheld_for_missing_record_evidence"], 1)
        self.assertEqual(data["results"][0]["fitment_source"]["publisher"], "Honda")

    def test_unresolved_vehicle_never_calls_model(self):
        body = self.payload(make="Toyota", model="Corolla")
        with patch.object(main, "request_openai_response", new=AsyncMock()) as call:
            response = self.client.post("/v1/assistant/diagnose", json=body, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "vehicle_not_uniquely_resolved")
        call.assert_not_awaited()

    def test_openai_key_missing_returns_service_unavailable(self):
        main.OPENAI_API_KEY = ""
        response = self.client.post(
            "/v1/assistant/diagnose", json=self.payload(), headers=self.headers
        )
        self.assertEqual(response.status_code, 503)

    def test_approved_dtc_and_exact_vehicle_are_sent_to_model(self):
        with patch.object(main, "request_openai_response", new=AsyncMock(return_value="ابدأ بفحص مسار الهواء وفق دليل الصيانة.")) as call:
            response = self.client.post(
                "/v1/assistant/diagnose",
                json=self.payload(dtc_code="P0101"),
                headers=self.headers,
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "answered")
        self.assertFalse(data["component_failure_proven"])
        self.assertEqual(data["vehicle"]["engine_code"], "R18A")
        self.assertTrue(any("dtc_definition" in ref["scopes"] for ref in data["references"]))
        call.assert_awaited_once()

    def test_dtc_without_approved_fitment_is_not_sent_to_model(self):
        with patch.object(main, "request_openai_response", new=AsyncMock()) as call:
            response = self.client.post(
                "/v1/assistant/diagnose",
                json=self.payload(dtc_code="P0440"),
                headers=self.headers,
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "no_approved_dtc_fitment")
        call.assert_not_awaited()

    def test_ecu_specific_dtc_requires_ecu_selection(self):
        with patch.object(main, "request_openai_response", new=AsyncMock()) as call:
            response = self.client.post(
                "/v1/assistant/diagnose",
                json=self.payload(dtc_code="P0300"),
                headers=self.headers,
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ecu_required")
        call.assert_not_awaited()

    def test_unapproved_or_wrong_vehicle_ecu_is_rejected(self):
        response = self.client.post(
            "/v1/assistant/diagnose",
            json=self.payload(ecu_id=999),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)

    def test_unlinked_dtc_fitment_is_hidden_from_lookup(self):
        body = self.payload(code="P0420")
        body.pop("question")
        with patch.object(main, "authorize", return_value=None):
            response = self.client.post("/v1/dtc/lookup", json=body, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "evidence_required")
        self.assertEqual(response.json()["results"], [])
        self.assertGreater(response.json()["withheld_for_missing_or_inactive_evidence"], 0)

    def test_unlinked_dtc_is_not_sent_to_ai(self):
        with patch.object(main, "request_openai_response", new=AsyncMock()) as call:
            response = self.client.post(
                "/v1/assistant/diagnose",
                json=self.payload(dtc_code="P0420"),
                headers=self.headers,
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "evidence_required")
        self.assertFalse(response.json()["technical_data_allowed"])
        call.assert_not_awaited()

    def test_dtc_fitment_without_its_own_evidence_is_hidden(self):
        body = self.payload(code="P0430")
        body.pop("question")
        with patch.object(main, "authorize", return_value=None):
            response = self.client.post("/v1/dtc/lookup", json=body, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "evidence_required")
        self.assertEqual(response.json()["results"], [])
        self.assertGreater(response.json()["withheld_for_missing_or_inactive_evidence"], 0)

    def test_unlinked_dtc_catalog_entry_is_hidden(self):
        response = self.client.get("/v1/dtc/catalog?code=P0420", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "evidence_required")
        self.assertEqual(response.json()["results"], [])
        self.assertEqual(response.json()["withheld_for_missing_or_inactive_evidence"], 1)


if __name__ == "__main__":
    unittest.main()
