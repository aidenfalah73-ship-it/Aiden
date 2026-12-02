import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "data" / "toyota_corolla_rm01j1e_catalog_scope_evidence_v0_1.json"
DIAGNOSTICS = ROOT / "data" / "toyota_corolla_1zzfe_maf_diagnostics_rm821e_v0_1.json"


def test_catalog_scope_is_explicit_and_source_linked():
    e = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    assert e["document_family"] == "RM01J1E"
    assert e["catalog_entry"]["production_period_start"] == "2001-10"
    assert e["catalog_entry"]["production_period_end"] == "2007-02"
    assert set(e["catalog_entry"]["markets_listed"]) == {"GCC", "Australia"}
    assert e["source"]["url"].startswith("https://")


def test_catalog_does_not_claim_every_engine_fits_every_chassis():
    e = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    limits = " ".join(e["interpretation_limits"])
    assert "does not, by itself, prove every listed engine" in limits
    assert e["confidence"]["exact_engine_to_chassis_mapping"] == "unverified"
    assert e["recommended_applicability_handling"]["vin_and_wiring_diagram_match_required"] is True


def test_existing_diagnostic_values_and_pending_status_are_unchanged():
    d = json.loads(DIAGNOSTICS.read_text(encoding="utf-8"))
    assert d["vehicle_scope"]["model_year"] is None
    assert d["vehicle_scope"]["market"] == "not specified by cited diagnostic pages"
    assert d["publication_controls"]["published"] is False
    assert d["publication_controls"]["automatic_approval"] is False
    assert all(x["review_state"] == "pending_review" for x in d["diagnostic_procedures"])
    assert d["diagnostic_procedures"][1]["measurement"]["expected_min"] == 9
    assert d["diagnostic_procedures"][1]["measurement"]["expected_max"] == 14
