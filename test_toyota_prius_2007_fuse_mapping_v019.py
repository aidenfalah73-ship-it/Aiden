import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_prius_2007_usa_fuses_v0_8.json"
MIGRATION = ROOT / "migrations_019_correct_prius_2007_fuse_box_mapping.sql"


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
        assert fuses[slot]["physical_note"] is None
        assert fuses[slot]["review_state"] == "pending_review"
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
