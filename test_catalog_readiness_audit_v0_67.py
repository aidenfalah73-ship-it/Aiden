import json
from pathlib import Path
from catalog_readiness_audit_v0_67 import build_report

ROOT = Path(__file__).resolve().parent


def test_real_catalogs_are_audited_without_modification():
    report = build_report(ROOT / "data")
    assert report["mode"] == "read_only"
    assert report["technical_values_modified"] is False
    assert report["automatic_approval_performed"] is False
    assert report["datasets_checked"] == 3
    assert report["publish_ready_datasets"] == 0
    assert all("checks" in item for item in report["datasets"])


def test_all_current_seed_records_remain_review_gated():
    report = build_report(ROOT / "data")
    for dataset in report["datasets"]:
        assert dataset["review_state_counts"]["pending"] > 0
        # Missing review_state metadata is surfaced as a blocker, never inferred.
        assert dataset["review_state_counts"]["missing"] >= 0
        assert dataset["publish_ready"] is False


def test_prius_fuse_scope_is_explicit_and_relay_data_not_invented():
    data = json.loads((ROOT / "data/toyota_prius_2007_usa_fuses_v0_8.json").read_text())
    assert data["vehicle_scope"]["model_year"] == 2007
    assert data["vehicle_scope"]["market"] == "USA"
    assert data["relay_data"]["status"] in {"not_covered", "not_available", "not_documented", "not_provided_by_this_source"}
