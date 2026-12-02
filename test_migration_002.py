import sqlite3, pathlib, tempfile
root = pathlib.Path(__file__).parent
base = root / 'database_schema_v0_1.sql'
migration = root / 'migrations_002_evidence_corrections.sql'
with tempfile.TemporaryDirectory() as td:
    db = sqlite3.connect(pathlib.Path(td) / 'test.sqlite')
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(base.read_text())
    db.executescript(migration.read_text())
    # Minimal source and proposal fixture.
    cur = db.execute("INSERT INTO source_documents(title,publisher,source_type) VALUES('Test OEM manual','OEM','oem_manual')")
    source_id = cur.lastrowid
    db.execute("INSERT INTO correction_proposals(target_table,target_record_id,field_path,old_value_json,new_value_json,source_id,reason,proposed_by) VALUES('fuse_positions',1,'amperage_a','10','15',?,'Verified against manual','tester')", (source_id,))
    proposal_id = db.execute('SELECT max(proposal_id) FROM correction_proposals').fetchone()[0]
    db.commit()
    # Missing reviewer must fail.
    try:
        db.execute("UPDATE correction_proposals SET status='approved' WHERE proposal_id=?", (proposal_id,))
        raise AssertionError('approval without reviewer unexpectedly passed')
    except sqlite3.IntegrityError:
        db.rollback()
    # Valid approval must create audit record.
    db.execute("UPDATE correction_proposals SET status='approved', reviewed_by='reviewer-1', reviewed_at=CURRENT_TIMESTAMP WHERE proposal_id=?", (proposal_id,))
    action = db.execute("SELECT action FROM change_log WHERE entity_table='correction_proposals' AND entity_id=?", (proposal_id,)).fetchone()[0]
    assert action == 'proposal_approved'
    # Reviewed proposal content cannot be altered.
    try:
        db.execute("UPDATE correction_proposals SET new_value_json='20' WHERE proposal_id=?", (proposal_id,))
        raise AssertionError('reviewed proposal edit unexpectedly passed')
    except sqlite3.IntegrityError:
        db.rollback()
    # Evidence row must enforce verified reviewer metadata.
    try:
        db.execute("INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state) VALUES(?,'fuse_positions',1,'amperage_a','p. 12','checked')", (source_id,))
        raise AssertionError('checked evidence without checker unexpectedly passed')
    except sqlite3.IntegrityError:
        db.rollback()
    print('PASS: migration applies; review guard, audit log, immutability, and evidence verification constraints work.')
