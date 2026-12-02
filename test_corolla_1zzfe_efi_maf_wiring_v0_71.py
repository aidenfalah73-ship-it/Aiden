import json
from pathlib import Path
from catalog_readiness_audit_v0_71 import audit_file, build_report

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_corolla_1zzfe_efi_maf_wiring_rm821e_v0_1.json"


def test_maf_pinout_is_limited_to_manual_scope():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    scope = d["vehicle_scope"]
    assert scope["engine_code"] == "1ZZ-FE"
    assert scope["market"] == "not specified by cited page"
    assert scope["review_state"] == "pending_review"


def test_maf_connections_match_rm821e_page_05_151():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    c = d["circuits"][0]
    assert c["circuit_id"].endswith("A50419")
    rows = {x["component_pin"]: x for x in c["connections"]}
    assert (rows[3]["ecu_connector"], rows[3]["ecu_pin"], rows[3]["ecu_terminal"], rows[3]["wire_color_code"]) == ("E8", 11, "VG", "G")
    assert (rows[2]["ecu_connector"], rows[2]["ecu_pin"], rows[2]["ecu_terminal"], rows[2]["wire_color_code"]) == ("E8", 1, "EVG", "L-W")
    assert (rows[1]["junction_connector"], rows[1]["junction_pin"], rows[1]["wire_color_code"]) == ("EB1", 9, "B")


def test_every_connection_has_source_and_is_pending():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    assert all(x["review_state"] == "pending_review" and x["source_locator"] for x in d["circuits"][0]["connections"])
    assert d["publication_controls"]["published"] is False
    assert d["publication_controls"]["automatic_approval"] is False


def test_wiring_candidate_is_blocked_from_publication():
    result = audit_file(DATA)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["pending"] == 1
    assert any(x["code"] == "HUMAN_REVIEW_PENDING" for x in result["issues"])


def test_v071_audit_includes_five_catalog_datasets():
    report = build_report(ROOT / "data")
    assert report["datasets_checked"] == 5
    assert report["publish_ready_datasets"] == 0
