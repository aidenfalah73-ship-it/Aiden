import json
from pathlib import Path
from catalog_readiness_audit_v0_73 import audit_file

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_corolla_2005_1zzfe_usa_fuses_relays_v0_1.json"

def load():
    return json.loads(DATA.read_text(encoding="utf-8"))

def test_fuse_ratings_are_scoped_to_us_2005_1zzfe():
    d = load()
    s = d["vehicle_scope"]
    assert (s["model_year"], s["engine_code"], s["market"]) == (2005, "1ZZ-FE", "USA")
    fuses = {x["label"]: x for x in d["fuse_positions"]}
    assert fuses["EFI"]["rating_amp"] == 20
    assert fuses["EFI2"]["rating_amp"] == 15

def test_engine_room_efi_fuse_rating_is_not_guessed():
    d = load()
    f = next(x for x in d["fuse_positions"] if x["label"] == "E.F.I. fuse")
    assert f["rating_amp"] is None and f["fuse_number"] is None
    assert "does not state" in f["function"]

def test_efi_relay_terminal_groups_are_documented_separately():
    d = load()
    r = d["relays"][0]
    assert r["contact_terminals"]["normally_open_contact_diagram_terminals"] == [5, 3]
    assert r["coil_terminals"] == [1, 2]
    assert r["rating_or_part_number"] is None

def test_all_fuse_and_relay_records_are_pending_and_cited():
    d = load()
    records = d["fuse_boxes"] + d["fuse_positions"] + d["relays"]
    assert all(x["review_state"] == "pending_review" for x in records)
    assert all(x.get("source_locator") for x in records)
    assert d["publication_controls"]["published"] is False

def test_dataset_blocked_until_human_approval():
    result = audit_file(DATA)
    assert result["publish_ready"] is False
    assert result["total_records"] == 6
    assert result["review_state_counts"]["pending"] == 6
