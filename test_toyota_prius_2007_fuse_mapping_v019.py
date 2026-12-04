import json
import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_prius_2007_usa_fuses_v0_8.json"
MIGRATION = ROOT / "migrations_019_correct_prius_2007_fuse_box_mapping.sql"
DATABASE = ROOT / "aiden_reference_v0_1.sqlite"


def test_prius_2007_fuse_positions_15_to_48_are_engine_bay_and_49_to_50_are_luggage():
    dataset = json.loads(DATA.read_text(encoding="utf-8"))
    groups = {item["code"]: item for item in dataset["fuse_boxes"]}
    assert "unresolved_15_22" not in groups
    assert groups["engine_bay"]["box_name"] == "Engine compartment fuse group (positions 15–48)"
    assert groups["engine_bay"]["location_state"] == "checked"
    assert groups["luggage_49_50"]["box_name"] == "Luggage compartment fuse group (positions 49–50)"

    fuses = {item["slot_number"]: item for item in dataset["fuse_positions"]}
    for slot in range(15, 49):
        assert fuses[slot]["box_group"] == "engine_bay"
        assert fuses[slot]["review_state"] == "pending_review"
    for slot in range(15, 23):
        assert fuses[slot]["physical_note"] is None
    for slot in (49, 50):
        assert fuses[slot]["box_group"] == "luggage_49_50"
        assert fuses[slot]["review_state"] == "pending_review"


def test_prius_fuse_mapping_correction_is_source_scoped_and_does_not_publish_records():
    dataset = json.loads(DATA.read_text(encoding="utf-8"))
    assert dataset["vehicle_scope"]["model_year"] == 2007
    assert dataset["vehicle_scope"]["market"] == "USA"
    assert dataset["vehicle_scope"]["engine_code"] == "1NZ-FXE"
    assert dataset["data_state"] == "pending_review"
    migration = MIGRATION.read_text(encoding="utf-8")
    assert "OM47568U" in migration
    assert "positions 15–48" in migration
    assert "review_state='approved'" not in migration
    assert "record_state='approved'" not in migration


def test_prius_fuse_mapping_migration_moves_only_positions_15_to_22_and_preserves_pending_review(tmp_path):
    assert DATABASE.is_file(), "Bundled reference database is required for migration integration test."
    copied = tmp_path / "aiden_reference_test.sqlite"
    shutil.copy2(DATABASE, copied)
    db = sqlite3.connect(copied)
    try:
        db.executescript(MIGRATION.read_text(encoding="utf-8"))
        rows = db.execute(
            """
            SELECT CAST(p.slot_label AS INTEGER), b.box_name, b.location_type,
                   p.physical_note, p.review_state
            FROM fuse_positions p
            JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id
            JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id
            JOIN source_documents s ON s.source_id=v.source_id
            WHERE v.model_year=2007 AND v.market_code='USA'
              AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
              AND CAST(p.slot_label AS INTEGER) BETWEEN 15 AND 22
            ORDER BY CAST(p.slot_label AS INTEGER)
            """
        ).fetchall()
        assert len(rows) == 8
        for slot, box_name, location_type, physical_note, review_state in rows:
            assert box_name == "Engine compartment fuse group (positions 15–48)"
            assert location_type == "engine_bay"
            assert physical_note is None
            assert review_state == "pending_review"
        unresolved = db.execute(
            "SELECT COUNT(*) FROM fuse_boxes WHERE box_name='Unresolved fuse schedule group (positions 15–22)'"
        ).fetchone()[0]
        assert unresolved == 0
    finally:
        db.close()
