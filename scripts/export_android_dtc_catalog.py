"""Export published DTC definitions, not vehicle fitment, from a read-only snapshot."""
import json
import sqlite3
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from backend.app.provenance_gate import filter_publishable_records
source = sqlite3.connect((root / "aiden_reference_v0_1.sqlite").as_uri() + "?mode=ro", uri=True)
db = sqlite3.connect(":memory:")
source.backup(db)
source.close()
db.row_factory = sqlite3.Row
try:
    # Legacy seeds may not contain the evidence registry. Never publish unlinked records.
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE name='eligible_technical_evidence_links'").fetchone()
    records = []
    if exists:
        rows = db.execute("""SELECT d.dtc_id,d.code,d.code_scope,d.system_name,d.title,
            d.interpretation,d.note,d.confidence,s.title AS source_title,s.publisher,s.url
            FROM v_published_dtc d JOIN source_documents s ON s.source_id=d.source_id
            WHERE s.source_state='active' ORDER BY d.code,d.dtc_id""").fetchall()
        records, _ = filter_publishable_records(db, [dict(r) for r in rows], "dtc_catalog", "dtc_id")
    out = root / "android/app/src/main/assets/dtc_catalog.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"results": records}, ensure_ascii=False), encoding="utf-8")
    print(f"Exported {len(records)} evidence-gated DTC definitions (not vehicle fitment)")
finally:
    db.close()
