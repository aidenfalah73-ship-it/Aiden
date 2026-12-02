from pathlib import Path
import sqlite3, tempfile, shutil
ROOT = Path(__file__).parent
base_db = ROOT / 'aiden_reference_v0_1.sqlite'
migration = ROOT / 'migrations_003_oem_bulletin_seed.sql'
with tempfile.TemporaryDirectory() as td:
    dbp = Path(td) / 'aiden_test.sqlite'
    db = sqlite3.connect(dbp)
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript((ROOT / 'database_schema_v0_1.sql').read_text(encoding='utf-8'))
    db.executescript((ROOT / 'migrations_002_evidence_corrections.sql').read_text(encoding='utf-8'))
    db.executescript(migration.read_text(encoding='utf-8'))
    counts1 = {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in [
        'service_bulletins','service_bulletin_vehicle_scopes','service_bulletin_dtc_links','service_bulletin_procedures',
        'dtc_catalog','dtc_fitments']}
    assert counts1['service_bulletins'] == 1, counts1
    assert counts1['service_bulletin_vehicle_scopes'] == 7, counts1
    assert counts1['service_bulletin_dtc_links'] == 35, counts1
    assert counts1['service_bulletin_procedures'] == 3, counts1
    assert counts1['dtc_catalog'] == 5, counts1
    assert counts1['dtc_fitments'] == 35, counts1
    assert db.execute("SELECT COUNT(*) FROM technical_evidence WHERE verification_state='unverified'").fetchone()[0] == 59
    # Idempotency: a second run must not duplicate records.
    db.executescript(migration.read_text(encoding='utf-8'))
    counts2 = {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in counts1}
    assert counts1 == counts2, (counts1, counts2)
    assert db.execute("SELECT COUNT(*) FROM technical_evidence WHERE verification_state='unverified'").fetchone()[0] == 59
    # Scope and code classification checks.
    assert db.execute("SELECT COUNT(*) FROM vehicle_configurations WHERE market_code='REGION_UNMAPPED'").fetchone()[0] == 7
    assert db.execute("SELECT COUNT(*) FROM service_bulletin_vehicle_scopes WHERE market_mapping_state='unmapped'").fetchone()[0] == 7
    assert db.execute("SELECT code_scope FROM dtc_catalog WHERE code='P1101'").fetchone()[0] == 'manufacturer_specific'
    assert db.execute("SELECT COUNT(*) FROM dtc_catalog WHERE code IN ('P0101','P0171','P0172','P0300') AND code_scope='generic'").fetchone()[0] == 4
    # No unreviewed data leaks into published views.
    for view in ['v_published_service_bulletins','v_published_service_bulletin_scopes','v_published_service_bulletin_dtc_links','v_published_service_bulletin_procedures']:
        assert db.execute(f'SELECT COUNT(*) FROM {view}').fetchone()[0] == 0, view
    assert db.execute('SELECT COUNT(*) FROM v_published_dtc').fetchone()[0] == 0
    # No fuse/pin data was invented in this seed.
    assert db.execute('SELECT COUNT(*) FROM fuse_positions').fetchone()[0] == 0
    assert db.execute('SELECT COUNT(*) FROM connector_pinouts').fetchone()[0] == 0
    assert db.execute('PRAGMA foreign_key_check').fetchall() == []
    # Approval must require reviewer identity; approved rows become immutable and audited.
    bid = db.execute('SELECT bulletin_id FROM service_bulletins').fetchone()[0]
    try:
        db.execute("UPDATE service_bulletins SET review_state='approved' WHERE bulletin_id=?", (bid,))
        raise AssertionError('approval without reviewer unexpectedly passed')
    except sqlite3.IntegrityError:
        db.rollback()
    db.execute("UPDATE service_bulletins SET review_state='approved', reviewed_by='test-reviewer', reviewed_at=CURRENT_TIMESTAMP WHERE bulletin_id=?", (bid,))
    assert db.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='service_bulletins' AND entity_id=? AND action='publish'", (bid,)).fetchone()[0] == 1
    try:
        db.execute("UPDATE service_bulletins SET title='changed' WHERE bulletin_id=?", (bid,))
        raise AssertionError('approved bulletin unexpectedly mutable')
    except sqlite3.IntegrityError:
        db.rollback()
    print('PASS: v0.5 migration; 7 vehicle scopes; 5 DTCs; 35 fitments; 3 procedures; idempotency; no unreviewed publication; FK integrity; reviewer gate; immutability; audit log.')
    print('COUNTS:', counts1, 'evidence_rows=', db.execute('SELECT COUNT(*) FROM technical_evidence').fetchone()[0])
    db.close()
