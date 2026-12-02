import json
from pathlib import Path
from catalog_readiness_audit_v0_69 import audit_file, build_report

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_corolla_1zzfe_p0325_rm821e_v0_1.json"


def test_p0325_candidate_has_manual_scope_and_source_locators():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    assert d["vehicle_scope"]["engine_code"] == "1ZZ-FE"
    assert d["vehicle_scope"]["review_state"] == "pending_review"
    assert d["source"]["document_number"] == "RM821E"
    assert d["dtcs"][0]["code"] == "P0325"
    assert d["dtcs"][0]["manufacturer_subcode"] == "52"
    assert all(x.get("source_locator") for x in d["diagnostic_procedures"])


def test_all_technical_values_remain_unapproved():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    assert d["publication_controls"]["automatic_approval"] is False
    assert d["publication_controls"]["published"] is False
    assert all(x["review_state"] == "pending_review" for x in d["technical_values_for_human_review"])
    assert d["publication_controls"]["requires_human_review_of_all_test_values"] is True


def test_new_dataset_is_blocked_from_publication_until_review():
    result = audit_file(DATA)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["pending"] == 6
    assert any(x["code"] == "HUMAN_REVIEW_PENDING" for x in result["issues"])


def test_catalog_audit_includes_new_dataset():
    report = build_report(ROOT / "data")
    assert report["datasets_checked"] == 4
    assert report["publish_ready_datasets"] == 0
