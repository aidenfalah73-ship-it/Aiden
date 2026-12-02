import sqlite3
from pathlib import Path
import pytest
from backend.app.repair_cases import (
    RepairCaseError, create_case, add_dtc_observation, add_measurement,
    add_repair_action, add_verification, transition_case, get_case_summary,
)
ROOT = Path(__file__).parent

@pytest.fixture
def conn():
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, name TEXT NOT NULL)')
    c.executescript((ROOT/'migrations_010_repair_case_history.sql').read_text())
    yield c
    c.close()

def case(c):
    return create_case(c, vehicle_identity={'make':'Toyota','model':'Corolla','year':2018},
                       reported_symptoms='MIL on', odometer_km=120000, now=100)

def test_create_and_summary(conn):
    cid=case(conn)
    s=get_case_summary(conn,cid)
    assert s['case_status']=='open' and s['vehicle_identity']['year']==2018
    assert s['odometer_km']==120000

def test_reject_invalid_vehicle_and_odometer(conn):
    with pytest.raises(RepairCaseError): create_case(conn,vehicle_identity=['bad'],reported_symptoms='x')
    with pytest.raises(RepairCaseError): create_case(conn,vehicle_identity={},reported_symptoms='x',odometer_km=-1)

def test_dtc_and_measurement_capture(conn):
    cid=case(conn)
    add_dtc_observation(conn,cid,code='p0101',now=101)
    add_measurement(conn,cid,name='MAF live data',value='2.1',unit='g/s',test_conditions={'rpm':750},now=102)
    s=get_case_summary(conn,cid)
    assert (s['dtc_count'],s['measurement_count'])==(1,1)

def test_transition_rules(conn):
    cid=case(conn)
    with pytest.raises(RepairCaseError): transition_case(conn,cid,'closed',approved_by=1,now=101)
    transition_case(conn,cid,'in_repair',now=102)
    with pytest.raises(RepairCaseError): transition_case(conn,cid,'closed',approved_by=1,now=103)

def test_cannot_verify_before_repair(conn):
    cid=case(conn)
    with pytest.raises(RepairCaseError): add_verification(conn,cid,verification_type='road_test',result='passed',details='ok')

def test_full_repair_and_verified_close(conn):
    cid=case(conn)
    transition_case(conn,cid,'in_repair',now=101)
    add_repair_action(conn,cid,action_type='wiring_repair',description='Repaired confirmed open circuit',parts=[],now=102)
    transition_case(conn,cid,'verification_pending',now=103)
    add_verification(conn,cid,verification_type='road_test',result='passed',details='No warning after road test',now=104)
    transition_case(conn,cid,'closed',approved_by=9,now=105)
    s=get_case_summary(conn,cid)
    assert s['case_status']=='closed' and s['action_count']==1 and s['verification_count']==1
    assert s['closed_at']==105

def test_failed_verification_does_not_close(conn):
    cid=case(conn); transition_case(conn,cid,'in_repair',now=101)
    add_repair_action(conn,cid,action_type='repair',description='Attempted repair',now=102)
    transition_case(conn,cid,'verification_pending',now=103)
    add_verification(conn,cid,verification_type='post_repair_scan',result='failed',details='DTC returned',now=104)
    with pytest.raises(RepairCaseError,match='passed_verification'):
        transition_case(conn,cid,'closed',approved_by=9,now=105)

def test_terminal_case_rejects_new_actions(conn):
    cid=case(conn); transition_case(conn,cid,'cancelled',now=101)
    with pytest.raises(RepairCaseError): add_repair_action(conn,cid,action_type='repair',description='late action')

def test_cannot_reopen_closed_case(conn):
    cid=case(conn); transition_case(conn,cid,'in_repair',now=101)
    add_repair_action(conn,cid,action_type='repair',description='Fixed',now=102)
    transition_case(conn,cid,'verification_pending',now=103)
    add_verification(conn,cid,verification_type='visual_check',result='passed',details='ok',now=104)
    transition_case(conn,cid,'closed',approved_by=1,now=105)
    with pytest.raises(RepairCaseError): transition_case(conn,cid,'in_repair',now=106)
