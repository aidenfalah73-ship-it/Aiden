import json
from pathlib import Path
from catalog_readiness_audit_v0_69 import audit_file, build_report

ROOT = Path(__file__).resolve().parent


def _write_dataset(path: Path, *, state="approved", locator="PDF p.1"):
    path.write_text(json.dumps({
        "dataset_version": "test",
        "dataset_status": "candidate",
        "source": {"url": "https://example.org/source.pdf", "source_locators": ["PDF p.1"]},
        "vehicle_scope": {"make": "Toyota", "model": "Corolla", "model_year": 2005, "market": "USA"},
        "dtcs": [{"code": "P0000", "review_state": state, "source_locator": locator}],
    }), encoding="utf-8")


def test_unknown_review_state_blocks_publication(tmp_path):
    p = tmp_path / "unknown.json"
    _write_dataset(p, state="approved_by_ai")
    result = audit_file(p)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["invalid"] == 1
    assert any(x["code"] == "REVIEW_STATE_INVALID" for x in result["issues"])


def test_missing_record_level_source_locator_blocks_publication(tmp_path):
    p = tmp_path / "missing_locator.json"
    _write_dataset(p, locator="")
    result = audit_file(p)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["missing_source_locator"] == 1
    assert any(x["code"] == "RECORD_SOURCE_LOCATOR_MISSING" for x in result["issues"])


def test_approved_record_with_complete_provenance_passes_gate(tmp_path):
    p = tmp_path / "valid.json"
    _write_dataset(p)
    result = audit_file(p)
    assert result["publish_ready"] is True


def test_real_catalogs_have_no_invalid_review_states():
    report = build_report(ROOT / "data")
    assert report["audit_version"] == "0.69"
    assert all(item["review_state_counts"]["invalid"] == 0 for item in report["datasets"])
    assert report["publish_ready_datasets"] == 0
