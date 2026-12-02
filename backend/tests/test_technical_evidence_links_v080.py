import sqlite3, tempfile, unittest
from pathlib import Path

class TechnicalEvidenceLinksV080Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.db_path=Path(self.tmp.name)/'v080.sqlite'
  root=Path(__file__).resolve().parents[2]
  self.conn=sqlite3.connect(self.db_path); self.conn.row_factory=sqlite3.Row
  self.conn.executescript((root/'database_schema_v0_1.sql').read_text())
  for name in ('migrations_007_auth_accounts.sql','migrations_013_catalog_withdrawal_feed.sql','migrations_015_vehicle_fitment_evidence_registry.sql','migrations_016_vehicle_fitment_evidence_withdrawal.sql','migrations_017_technical_evidence_links.sql'):
   self.conn.executescript((root/name).read_text())
  self.conn.executescript((root/'migrations_017_technical_evidence_links.sql').read_text())
  now=1800000000
  self.user=self.conn.execute("INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) VALUES('reviewer@v080.test','reviewer','unused','admin','active',?,?)",(now,now)).lastrowid
  self.source=self.conn.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES('OEM manual','OEM','oem_wiring','https://example.invalid/manual')").lastrowid
  self.evidence=self.conn.execute("""INSERT INTO vehicle_fitment_evidence(make_name,model_name,model_year,engine_code,market_code,chassis_code,diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,review_state,submitted_by,reviewed_by,reviewed_at,review_reason,created_at) VALUES('Toyota','Corolla',2005,'1ZZ-FE','GCC','ZZE121','EWD-2005','A',?,'p. 12','Exact vehicle scope shown in OEM source','approved',?,?,?,'Independently reviewed against source',?)""",(self.source,self.user,self.user+1,now,now)).lastrowid
  self.conn.commit()
 def tearDown(self): self.conn.close(); self.tmp.cleanup()
 def link(self,evidence=None,source=None,kind='fuse_positions',record_id=10):
  self.conn.execute("INSERT INTO technical_evidence_links(technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason) VALUES(?,?,?,?,?,?,?)",(kind,record_id,evidence or self.evidence,source or self.source,self.user,1800000001,'Exact record-to-evidence traceability')); self.conn.commit()
 def test_active_approved_exact_source_link_is_eligible(self):
  self.link(); row=self.conn.execute('SELECT * FROM eligible_technical_evidence_links').fetchone(); self.assertIsNotNone(row); self.assertEqual(row['technical_record_type'],'fuse_positions')
 def test_pending_evidence_cannot_be_linked(self):
  pending=self.conn.execute("""INSERT INTO vehicle_fitment_evidence(make_name,model_name,model_year,engine_code,market_code,chassis_code,diagram_ref,diagram_revision,source_id,source_page_ref,evidence_summary,submitted_by,created_at) VALUES('Toyota','Corolla',2006,'1ZZ-FE','GCC','ZZE121','EWD-2006','A',?,'p. 13','Pending exact vehicle scope evidence',?,1800000000)""",(self.source,self.user)).lastrowid
  self.conn.commit()
  with self.assertRaisesRegex(sqlite3.IntegrityError,'technical_link_requires_approved'): self.link(evidence=pending)
 def test_mismatched_source_cannot_be_linked(self):
  other=self.conn.execute("INSERT INTO source_documents(title,publisher,source_type,url) VALUES('Other','OEM','oem_wiring','https://example.invalid/other')").lastrowid; self.conn.commit()
  with self.assertRaisesRegex(sqlite3.IntegrityError,'technical_link_requires_approved'): self.link(source=other)
 def test_withdrawn_evidence_disappears_from_eligible_view(self):
  self.link(); self.conn.execute("INSERT INTO vehicle_fitment_evidence_withdrawals(evidence_id,withdrawn_by,withdrawn_at,withdrawal_reason) VALUES(?,?,?,?)",(self.evidence,self.user,1800000002,'Source applicability was superseded')); self.conn.execute("UPDATE vehicle_fitment_evidence SET review_state='withdrawn' WHERE evidence_id=?",(self.evidence,)); self.conn.commit()
  self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM eligible_technical_evidence_links').fetchone()[0],0); self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM technical_evidence_links').fetchone()[0],1)
 def test_link_is_immutable_and_type_allowlisted(self):
  self.link()
  with self.assertRaisesRegex(sqlite3.IntegrityError,'technical_evidence_links_are_immutable'): self.conn.execute("UPDATE technical_evidence_links SET link_reason='changed reason' WHERE link_id=1")
  with self.assertRaises(sqlite3.IntegrityError): self.conn.execute("INSERT INTO technical_evidence_links(technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason) VALUES('arbitrary_table',11,?,?,?,?,'A sufficiently long reason')",(self.evidence,self.source,self.user,1800000003))
if __name__=='__main__': unittest.main()
