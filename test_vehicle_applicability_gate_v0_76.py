from vehicle_applicability_gate_v0_76 import VehicleIdentity, FitmentEvidence, evaluate_applicability


def valid_vehicle(**overrides):
    values = dict(make="Toyota", model="Corolla", chassis_code="ZZE121", engine_code="1ZZ-FE",
                  production_month="2005-03", market="GCC", vin_verified=True,
                  wiring_diagram_ref="OEM-RM821E-WIRING-REV-A", wiring_diagram_verified=True)
    values.update(overrides)
    return VehicleIdentity(**values)


def approved_evidence(**overrides):
    values = dict(status="approved", evidence_id="FITMENT-001", exact_make_names=("Toyota",), exact_model_names=("Corolla",), exact_chassis_codes=("ZZE121",),
                  exact_engine_codes=("1ZZ-FE",), exact_markets=("GCC",),
                  production_start="2004-01", production_end="2006-12", source_locator="OEM manual p. 05-151")
    values.update(overrides)
    return FitmentEvidence(**values)


def test_exact_verified_match_only_enters_human_release_review():
    result = evaluate_applicability(valid_vehicle(), approved_evidence())
    assert result["decision"] == "eligible_for_human_release_review"
    assert result["publish_allowed"] is False


def test_pending_catalog_evidence_blocks_even_if_catalog_lists_engine():
    result = evaluate_applicability(valid_vehicle(), approved_evidence(status="pending_review"))
    assert "FITMENT_EVIDENCE_NOT_APPROVED" in result["blockers"]


def test_missing_vin_and_wiring_diagram_block():
    result = evaluate_applicability(valid_vehicle(vin_verified=False, wiring_diagram_verified=False), approved_evidence())
    assert "VIN_OR_BUILD_IDENTITY_NOT_VERIFIED" in result["blockers"]
    assert "EXACT_WIRING_DIAGRAM_NOT_VERIFIED" in result["blockers"]


def test_make_or_model_mismatch_blocks_even_when_engine_and_chassis_match():
    result = evaluate_applicability(valid_vehicle(make="Honda", model="Civic"), approved_evidence())
    assert "MAKE_NOT_EXPLICITLY_COVERED" in result["blockers"]
    assert "MODEL_NOT_EXPLICITLY_COVERED" in result["blockers"]


def test_engine_or_chassis_mismatch_blocks():
    result = evaluate_applicability(valid_vehicle(engine_code="3ZZ-FE", chassis_code="NZE121"), approved_evidence())
    assert "ENGINE_NOT_EXPLICITLY_COVERED" in result["blockers"]
    assert "CHASSIS_NOT_EXPLICITLY_COVERED" in result["blockers"]


def test_market_and_production_outside_scope_block():
    result = evaluate_applicability(valid_vehicle(market="USA", production_month="2007-03"), approved_evidence())
    assert "MARKET_NOT_EXPLICITLY_COVERED" in result["blockers"]
    assert "PRODUCTION_DATE_OUTSIDE_EVIDENCE" in result["blockers"]


def test_missing_identity_is_fail_closed():
    result = evaluate_applicability(VehicleIdentity(), FitmentEvidence())
    assert result["decision"] == "blocked"
    assert result["publish_allowed"] is False
    assert len(result["blockers"]) >= 8


def test_never_claims_vin_decoding_or_modifies_values():
    result = evaluate_applicability(valid_vehicle(), approved_evidence())
    assert result["vin_decoded_by_this_module"] is False
    assert result["technical_values_modified"] is False
