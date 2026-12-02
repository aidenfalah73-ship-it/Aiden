import json
from pathlib import Path
from catalog_readiness_audit_v0_72 import audit_file

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_corolla_1zzfe_efi_maf_wiring_rm821e_v0_1.json"


def test_nested_wiring_connections_are_counted_individually():
    result = audit_file(DATA)
    assert result["record_counts"]["circuits"] == 1
    assert result["total_records"] == 4
    assert result["review_state_counts"]["pending"] == 4


def test_each_nested_connection_requires_its_own_source_locator(tmp_path):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    del data["circuits"][0]["connections"][1]["source_locator"]
    altered = tmp_path / "missing_pin_source.json"
    altered.write_text(json.dumps(data), encoding="utf-8")
    result = audit_file(altered)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["missing_source_locator"] == 1
    assert any(issue["code"] == "RECORD_SOURCE_LOCATOR_MISSING" and "connections" in issue["detail"] for issue in result["issues"])


def test_nested_connection_without_review_state_is_blocked(tmp_path):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    del data["circuits"][0]["connections"][0]["review_state"]
    altered = tmp_path / "missing_pin_review_state.json"
    altered.write_text(json.dumps(data), encoding="utf-8")
    result = audit_file(altered)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["missing"] == 1
