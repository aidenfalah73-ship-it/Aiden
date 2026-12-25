"""Export active-source vehicle identities (including pending review) for the Android offline selector.
Run at build time from repository root. Does not export accounts or technical records.
"""
import json
import sqlite3
from pathlib import Path

root = Path(__file__).resolve().parents[1]
db = root / "aiden_reference_v0_1.sqlite"
out = root / "android/app/src/main/assets/vehicle_catalog.json"
conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
conn.row_factory = sqlite3.Row
# Work on a disposable in-memory snapshot. Never mutate the repository database.
snapshot = sqlite3.connect(":memory:")
conn.backup(snapshot)
conn.close()
conn = snapshot
conn.row_factory = sqlite3.Row
try:
    source_columns = {row["name"] for row in conn.execute("PRAGMA table_info(source_documents)")}
    if "source_state" not in source_columns:
        # Legacy seed predates withdrawal tracking. Do not assume its sources
        # are active: apply the repository's audited migration to the snapshot.
        migration = (root / "migrations_013_catalog_withdrawal_feed.sql").read_text(encoding="utf-8")
        conn.executescript(migration)
    print("Catalog state counts:", [tuple(r) for r in conn.execute("SELECT record_state, COUNT(*) FROM vehicle_configurations GROUP BY record_state")])
    print("Source state counts:", [tuple(r) for r in conn.execute("SELECT source_state, COUNT(*) FROM source_documents GROUP BY source_state")])
    print("Vehicle source counts:", [tuple(r) for r in conn.execute("SELECT c.record_state, c.source_id IS NULL, s.source_state, COUNT(*) FROM vehicle_configurations c LEFT JOIN source_documents s ON s.source_id=c.source_id GROUP BY 1,2,3")])
    rows = conn.execute("""
        SELECT c.configuration_id, mk.make_name AS make, m.model_name AS model,
               c.record_state AS record_state, c.model_year AS year, c.engine_code AS engine,
               c.market_code AS market, c.trim_name AS trim
        FROM vehicle_configurations c
        JOIN vehicle_models m ON m.model_id=c.model_id
        JOIN vehicle_makes mk ON mk.make_id=m.make_id
        WHERE c.record_state IN ('approved', 'pending_review')
          AND (c.source_id IS NULL OR EXISTS
              (SELECT 1 FROM source_documents s WHERE s.source_id=c.source_id AND s.source_state='active'))
        ORDER BY c.configuration_id
    """).fetchall()
    configs = []
    for row in rows:
        item = dict(row)
        item["ecus"] = [dict(e) for e in conn.execute("""
            SELECT e.ecu_id,e.system_name,e.module_name,e.manufacturer,e.part_number,
                   e.hardware_number,e.software_number
            FROM ecu_modules e JOIN source_documents s ON s.source_id=e.source_id
            WHERE e.configuration_id=? AND e.review_state='approved' AND s.source_state='active'
            ORDER BY e.ecu_id
        """, (item["configuration_id"],))]
        configs.append(item)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"configurations": configs}, ensure_ascii=False), encoding="utf-8")
    print(f"Exported {len(configs)} offline vehicle identities")
    if not configs:
        raise SystemExit("No eligible vehicle identities in bundled database; refusing empty selector build")
finally:
    conn.close()
