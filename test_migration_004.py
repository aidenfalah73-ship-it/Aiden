from pathlib import Path
import sqlite3, tempfile
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as td:
 db=sqlite3.connect(Path(td)/'test.sqlite')
 db.execute('PRAGMA foreign_keys=ON')
 for name in ['database_schema_v0_1.sql','migrations_002_evidence_corrections.sql','migrations_003_oem_bulletin_seed.sql','migrations_004_toyota_corolla_seed.sql']:
  db.executescript((ROOT/name).read_text(encoding='utf-8'))
 expected={'service_bulletins':2,'service_bulletin_vehicle_scopes':10,'service_bulletin_dtc_links':44,'service_bulletin_procedures':7,'dtc_catalog':7,'dtc_fitments':44}
 counts={t:db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in expected}
 assert counts==expected,(counts,expected)
 toyota_source=db.execute("SELECT source_id FROM source_documents WHERE document_number='T-SB-0009-23'").fetchone()[0]
 assert db.execute('SELECT COUNT(*) FROM vehicle_configurations WHERE source_id=?',(toyota_source,)).fetchone()[0]==3
 assert db.execute("SELECT COUNT(*) FROM vehicle_configurations WHERE market_code='USA' AND engine_code IN ('2ZR','M20') AND record_state='pending_review'").fetchone()[0]==3
 assert db.execute("SELECT COUNT(*) FROM service_bulletin_vehicle_scopes WHERE raw_region_text='USA' AND market_mapping_state='explicit'").fetchone()[0]==3
 assert db.execute("SELECT COUNT(*) FROM dtc_fitments WHERE source_id=?",(toyota_source,)).fetchone()[0]==9
 assert db.execute("SELECT code_scope FROM dtc_catalog WHERE code='P0087'").fetchone()[0]=='generic'
 assert db.execute("SELECT code_scope FROM dtc_catalog WHERE code='P0174'").fetchone()[0]=='generic'
 assert db.execute("SELECT code_scope FROM dtc_catalog WHERE code='P1101'").fetchone()[0]=='manufacturer_specific'
 assert db.execute("SELECT COUNT(*) FROM technical_evidence WHERE source_id=?",(toyota_source,)).fetchone()[0]==24
 assert db.execute("SELECT COUNT(*) FROM v_published_dtc").fetchone()[0]==0
 assert db.execute("SELECT COUNT(*) FROM v_published_service_bulletins").fetchone()[0]==0
 assert db.execute('SELECT COUNT(*) FROM fuse_positions').fetchone()[0]==0
 assert db.execute('SELECT COUNT(*) FROM connector_pinouts').fetchone()[0]==0
 proc_text=' '.join(r[0] for r in db.execute("SELECT procedure_text FROM service_bulletin_procedures WHERE bulletin_id=(SELECT bulletin_id FROM service_bulletins WHERE bulletin_number='T-SB-0009-23')"))
 assert 'psi' not in proc_text.lower() and 'kpa' not in proc_text.lower() and 'bar' not in proc_text.lower()
 assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
 # Idempotency.
 for name in ['migrations_003_oem_bulletin_seed.sql','migrations_004_toyota_corolla_seed.sql']:
  db.executescript((ROOT/name).read_text(encoding='utf-8'))
 assert {t:db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in expected}==expected
 assert db.execute("SELECT COUNT(*) FROM technical_evidence WHERE source_id=?",(toyota_source,)).fetchone()[0]==24
 # Reviewer gate, audit, immutability.
 bid=db.execute("SELECT bulletin_id FROM service_bulletins WHERE bulletin_number='T-SB-0009-23'").fetchone()[0]
 try:
  db.execute("UPDATE service_bulletins SET review_state='approved' WHERE bulletin_id=?",(bid,))
  raise AssertionError('approval without reviewer unexpectedly passed')
 except sqlite3.IntegrityError: db.rollback()
 db.execute("UPDATE service_bulletins SET review_state='approved',reviewed_by='test-reviewer',reviewed_at=CURRENT_TIMESTAMP WHERE bulletin_id=?",(bid,))
 assert db.execute("SELECT COUNT(*) FROM change_log WHERE entity_table='service_bulletins' AND entity_id=? AND action='publish'",(bid,)).fetchone()[0]==1
 try:
  db.execute("UPDATE service_bulletins SET title='tampered' WHERE bulletin_id=?",(bid,))
  raise AssertionError('approved bulletin unexpectedly mutable')
 except sqlite3.IntegrityError: db.rollback()
 print('PASS: clean schema + migrations 002/003/004; Toyota Corolla USA 2018-2020; 3 DTCs; 9 fitments; 4 procedures; 24 evidence rows; idempotency; market scope; no invented pressure values; publication gate; audit; FK integrity.')
 print('COUNTS:',counts,'toyota_evidence=24')
 db.close()
