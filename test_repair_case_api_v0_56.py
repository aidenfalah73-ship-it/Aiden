import sqlite3
from contextlib import contextmanager
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.app import main

ROOT = Path(__file__).parent

@pytest.fixture
def client_db(monkeypatch, tmp_path):
    path = tmp_path / 'repair_api.sqlite'
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, name TEXT NOT NULL)')
    c.executescript((ROOT/'migrations_010_repair_case_history.sql').read_text())
    c.close()
    @contextmanager
    def test_db():
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    monkeypatch.setattr(main, 'db', test_db)
    principal = {'user_id': 17, 'role': 'technician', 'account_status': 'active'}
    def fake_authorize(_authorization, request):
        request.state.user = dict(principal)
        return request.state.user
    monkeypatch.setattr(main, 'authorize', fake_authorize)
    with TestClient(main.app) as client:
        yield client, principal


def create(client):
    response = client.post('/v1/repair-cases', json={
        'vehicle_identity': {'make':'Toyota','model':'Corolla','year':2018,'engine_code':'2ZR-FE','market_code':'USA'},
        'reported_symptoms':'MIL on', 'odometer_km':120000,
    })
    assert response.status_code == 201, response.text
    return response.json()['case_id']


def test_create_list_and_owner_scope(client_db):
    client, _ = client_db
    case_id = create(client)
    assert client.get('/v1/repair-cases').json()['items'][0]['case_id'] == case_id
    assert client.get(f'/v1/repair-cases/{case_id}').status_code == 200


def test_full_workflow_through_api(client_db):
    client, _ = client_db
    case_id = create(client)
    assert client.post(f'/v1/repair-cases/{case_id}/dtcs', json={'code':'p0101'}).status_code == 201
    assert client.post(f'/v1/repair-cases/{case_id}/measurements', json={'name':'MAF','value':'2.1','unit':'g/s'}).status_code == 201
    assert client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'in_repair'}).status_code == 200
    assert client.post(f'/v1/repair-cases/{case_id}/actions', json={'action_type':'wiring_repair','description':'Repaired verified open circuit'}).status_code == 201
    assert client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'verification_pending'}).status_code == 200
    assert client.post(f'/v1/repair-cases/{case_id}/verifications', json={'verification_type':'road_test','result':'passed','details':'No warning returned'}).status_code == 201
    closed = client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'closed'})
    assert closed.status_code == 200, closed.text
    assert closed.json()['case_status'] == 'closed'


def test_cannot_close_without_action_and_passed_verification(client_db):
    client, _ = client_db
    case_id = create(client)
    client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'in_repair'})
    client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'verification_pending'})
    response = client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'closed'})
    assert response.status_code == 422


def test_other_user_cannot_read_case(client_db):
    client, principal = client_db
    case_id = create(client)
    def other_user(_authorization, request):
        request.state.user = {'user_id': 99, 'role':'technician', 'account_status':'active'}
        return request.state.user
    main.authorize = other_user
    response = client.get(f'/v1/repair-cases/{case_id}')
    assert response.status_code == 404


def test_vehicle_identity_must_be_complete(client_db):
    client, _ = client_db
    response = client.post('/v1/repair-cases', json={
        'vehicle_identity': {'make':'Toyota','model':'Corolla','year':2018},
        'reported_symptoms':'MIL on'
    })
    assert response.status_code == 422


def test_full_repair_report_contains_ordered_child_records_and_owner_scope(client_db):
    client, _ = client_db
    case_id = create(client)
    assert client.post(f'/v1/repair-cases/{case_id}/dtcs', json={'code':'P0101','control_module':'ECM'}).status_code == 201
    assert client.post(f'/v1/repair-cases/{case_id}/measurements', json={
        'name':'MAF','value':'2.1','unit':'g/s','test_conditions':{'rpm':750}
    }).status_code == 201
    assert client.post(f'/v1/repair-cases/{case_id}/transition', json={'target_status':'in_repair'}).status_code == 200
    assert client.post(f'/v1/repair-cases/{case_id}/actions', json={
        'action_type':'inspection','description':'Cleaned and inspected MAF connector','parts':['connector cleaner']
    }).status_code == 201
    assert client.post(f'/v1/repair-cases/{case_id}/verifications', json={
        'verification_type':'road_test','result':'passed','details':'No DTC returned'
    }).status_code == 201
    response = client.get(f'/v1/repair-cases/{case_id}/report')
    assert response.status_code == 200, response.text
    report = response.json()
    assert report['report_version'] == 1
    assert report['case']['case_id'] == case_id
    assert report['dtcs'][0]['dtc_code'] == 'P0101'
    assert report['measurements'][0]['test_conditions'] == {'rpm':750}
    assert report['actions'][0]['parts'] == ['connector cleaner']
    assert report['verifications'][0]['result'] == 'passed'


def test_other_technician_cannot_read_full_repair_report(client_db):
    client, _ = client_db
    case_id = create(client)
    def other_user(_authorization, request):
        request.state.user = {'user_id': 99, 'role':'technician', 'account_status':'active'}
        return request.state.user
    main.authorize = other_user
    assert client.get(f'/v1/repair-cases/{case_id}/report').status_code == 404
