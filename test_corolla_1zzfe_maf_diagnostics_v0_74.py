import json
from pathlib import Path

from catalog_readiness_audit_v0_74 import audit_file, build_report

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "toyota_corolla_1zzfe_maf_diagnostics_rm821e_v0_1.json"
PREVIOUS_WIRING = ROOT / "data" / "toyota_corolla_1zzfe_efi_maf_wiring_rm821e_v0_1.json"


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_p0100_31_is_scoped_to_1zzfe_manual_and_cited():
    d = load()
    assert d["vehicle_scope"]["engine_code"] == "1ZZ-FE"
    assert d["vehicle_scope"]["market"] == "not specified by cited diagnostic pages"
    assert d["dtcs"][0]["code"] == "P0100/31"
    assert d["dtcs"][0]["generic_obd_code"] == "P0100"
    assert d["dtcs"][0]["review_state"] == "pending_review"
    assert "more than 3 seconds" in d["dtcs"][0]["detecting_condition"]


def test_maf_connector_is_five_terminal_and_has_endpoint_labels():
    d = load()
    connector = d["connector_pinouts"][0]
    assert len(connector["terminals"]) == 5
    assert [x["designation"] for x in connector["terminals"]] == ["+B", "E2G", "VG", "THA", "E2"]
    assert all(x["review_state"] == "pending_review" and x["source_locator"] for x in connector["terminals"])


def test_power_and_signal_voltage_checks_preserve_manual_conditions():
    d = load()
    procedures = {x["step"]: x for x in d["diagnostic_procedures"]}
    power = procedures[2]
    assert power["measurement"]["positive_point"] == "MAF connector terminal +B (terminal 1)"
    assert power["measurement"]["negative_point"] == "MAF connector terminal E2 (terminal 5)"
    assert (power["measurement"]["expected_min"], power["measurement"]["expected_max"]) == (9, 14)
    signal = procedures[3]
    assert (signal["measurement"]["expected_min"], signal["measurement"]["expected_max"]) == (0.5, 3.0)
    assert "A/C switch OFF." in signal["preconditions"]


def test_harness_checks_keep_e2g_and_evg_as_different_endpoints():
    d = load()
    procedure = next(x for x in d["diagnostic_procedures"] if x["step"] == 4)
    checks = procedure["checks"]
    assert checks[1]["from"] == "MAF terminal E2G"
    assert checks[1]["to"] == "Engine ECU E8 terminal EVG"
    assert checks[1]["maximum_resistance_ohm"] == 1
    assert checks[2]["minimum_resistance_ohm"] == 1000000
    assert checks[3]["minimum_resistance_ohm"] == 1000000


def test_plus_b_circuit_opening_relay_is_not_collapsed_into_main_efi_relay():
    d = load()
    procedure = next(x for x in d["diagnostic_procedures"] if x["step"] == 5)
    assert procedure["measurement"]["to"] == "Terminal 2 of the E.F.I. circuit opening relay installed in the relay block"
    assert procedure["measurement"]["maximum_resistance_ohm"] == 1
    assert "Do not substitute the E.F.I. main relay" in procedure["important_distinction"]
    assert "REVIEW-MAF-CONNECTOR-COUNT-CLARIFICATION" in [x["record_id"] for x in d["technical_values_for_human_review"]]


def test_existing_three_connection_field_is_not_silently_changed():
    previous = json.loads(PREVIOUS_WIRING.read_text(encoding="utf-8"))
    assert previous["circuits"][0]["component_connector_pin_count_shown"] == 3
    clarification = next(x for x in load()["technical_values_for_human_review"] if x["record_id"] == "REVIEW-MAF-CONNECTOR-COUNT-CLARIFICATION")
    assert clarification["existing_value"] == 3
    assert "proposed_change_not_applied" in clarification
    assert clarification["review_state"] == "pending_review"


def test_all_new_records_are_pending_and_block_publication():
    d = load()
    records = d["dtcs"] + d["connector_pinouts"] + d["diagnostic_procedures"] + d["technical_values_for_human_review"]
    assert all(x["review_state"] == "pending_review" for x in records)
    assert all(x.get("source_locator") for x in records)
    assert d["publication_controls"]["published"] is False
    result = audit_file(DATA)
    assert result["publish_ready"] is False
    assert result["review_state_counts"]["pending"] == len(records)
    assert any(x["code"] == "HUMAN_REVIEW_PENDING" for x in result["issues"])


def test_v074_audit_includes_seven_datasets_and_no_auto_publication():
    report = build_report(ROOT / "data")
    assert report["audit_version"] == "0.74"
    assert report["datasets_checked"] == 7
    assert report["publish_ready_datasets"] == 0
    assert report["technical_values_modified"] is False
    assert report["automatic_approval_performed"] is False
