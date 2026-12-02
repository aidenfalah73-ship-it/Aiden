import sqlite3
from pathlib import Path

ROOT = Path(__file__).parent

def db():
    c=sqlite3.connect(':memory:')
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, name TEXT NOT NULL)')
    c.executescript((ROOT/'migrations_010_repair_case_history.sql').read_text())
    return c

def test_schema_and_indexes():
    c=db()
    names={r[0] for r in c.execute("SELECT name FROM sqlite_master")}
    assert {'repair_cases','case_dtc_observations','diagnostic_measurements',
            'repair_actions','repair_verifications','v_repair_case_summary'} <= names

def test_close_blocked_without_verification():
    c=db()
    c.execute("""INSERT INTO repair_cases(case_id,vehicle_identity_json,reported_symptoms,created_at,updated_at)
                 VALUES('C1','{}','No start',1,1)""")
    c.execute("""INSERT INTO repair_actions(case_id,action_type,description,performed_at)
                 VALUES('C1','repair','Connector repaired',2)""")
    try:
        c.execute("UPDATE repair_cases SET case_status='closed',closed_at=3,approved_by=1 WHERE case_id='C1'")
        assert False, 'closing without verification must fail'
    except sqlite3.IntegrityError as e:
        assert 'case_close_requires_passed_verification' in str(e)

def test_close_blocked_without_repair_action():
    c=db()
    c.execute("""INSERT INTO repair_cases(case_id,vehicle_identity_json,reported_symptoms,created_at,updated_at)
                 VALUES('C2','{}','Intermittent stall',1,1)""")
    c.execute("""INSERT INTO repair_verifications(case_id,verification_type,result,details,verified_at)
                 VALUES('C2','post_repair_scan','passed','No current DTC',2)""")
    try:
        c.execute("UPDATE repair_cases SET case_status='closed',closed_at=3,approved_by=1 WHERE case_id='C2'")
        assert False, 'closing without repair action must fail'
    except sqlite3.IntegrityError as e:
        assert 'case_close_requires_repair_action' in str(e)

def test_valid_close_and_summary():
    c=db()
    c.execute("""INSERT INTO repair_cases(case_id,vehicle_identity_json,reported_symptoms,created_at,updated_at)
                 VALUES('C3','{"make":"Toyota"}','ABS warning',1,1)""")
    c.execute("""INSERT INTO repair_actions(case_id,action_type,description,performed_at)
                 VALUES('C3','repair','Repaired documented wiring fault',2)""")
    c.execute("""INSERT INTO repair_verifications(case_id,verification_type,result,details,verified_at)
                 VALUES('C3','post_repair_scan','passed','Verification completed',3)""")
    c.execute("UPDATE repair_cases SET case_status='closed',closed_at=4,approved_by=7 WHERE case_id='C3'")
    row=c.execute("SELECT case_status,action_count,verification_count FROM v_repair_case_summary WHERE case_id='C3'").fetchone()
    assert row==('closed',1,1)

def test_json_and_odometer_validation():
    c=db()
    for cid, ident, odo in [('bad','not-json',12),('negative','{}',-1)]:
        try:
            c.execute("""INSERT INTO repair_cases(case_id,vehicle_identity_json,reported_symptoms,odometer_km,created_at,updated_at)
                         VALUES(?,?, 'symptom', ?,1,1)""",(cid,ident,odo))
            assert False
        except sqlite3.IntegrityError:
            pass

def test_child_rows_require_parent():
    c=db()
    try:
        c.execute("""INSERT INTO case_dtc_observations(case_id,dtc_code,observed_at)
                     VALUES('missing','P0300',1)""")
        assert False
    except sqlite3.IntegrityError:
        pass
