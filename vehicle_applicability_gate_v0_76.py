#!/usr/bin/env python3
"""Fail-closed applicability gate for AIDEN automotive technical records.

This module does not decode VINs, infer engine fitment, or approve technical data.
It only evaluates explicitly supplied, independently verified vehicle identity and
approved fitment evidence. Missing/ambiguous identity always blocks publication.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Optional

@dataclass(frozen=True)
class VehicleIdentity:
    make: Optional[str] = None
    model: Optional[str] = None
    chassis_code: Optional[str] = None
    engine_code: Optional[str] = None
    production_month: Optional[str] = None  # YYYY-MM, sourced from VIN/build plate
    market: Optional[str] = None
    vin_verified: bool = False
    wiring_diagram_ref: Optional[str] = None
    wiring_diagram_verified: bool = False

@dataclass(frozen=True)
class FitmentEvidence:
    status: str = "pending_review"
    evidence_id: Optional[str] = None
    exact_make_names: tuple[str, ...] = ()
    exact_model_names: tuple[str, ...] = ()
    exact_chassis_codes: tuple[str, ...] = ()
    exact_engine_codes: tuple[str, ...] = ()
    exact_markets: tuple[str, ...] = ()
    production_start: Optional[str] = None
    production_end: Optional[str] = None
    source_locator: Optional[str] = None


def evaluate_applicability(vehicle: VehicleIdentity, evidence: FitmentEvidence) -> dict:
    blockers: list[str] = []
    if not vehicle.vin_verified: blockers.append("VIN_OR_BUILD_IDENTITY_NOT_VERIFIED")
    for field_name in ("make", "model", "chassis_code", "engine_code", "production_month", "market"):
        if not getattr(vehicle, field_name): blockers.append(f"VEHICLE_{field_name.upper()}_MISSING")
    if not vehicle.wiring_diagram_ref or not vehicle.wiring_diagram_verified:
        blockers.append("EXACT_WIRING_DIAGRAM_NOT_VERIFIED")
    if evidence.status != "approved": blockers.append("FITMENT_EVIDENCE_NOT_APPROVED")
    if not evidence.evidence_id or not evidence.source_locator:
        blockers.append("FITMENT_EVIDENCE_PROVENANCE_INCOMPLETE")
    if vehicle.make and vehicle.make not in evidence.exact_make_names:
        blockers.append("MAKE_NOT_EXPLICITLY_COVERED")
    if vehicle.model and vehicle.model not in evidence.exact_model_names:
        blockers.append("MODEL_NOT_EXPLICITLY_COVERED")
    if vehicle.chassis_code and vehicle.chassis_code not in evidence.exact_chassis_codes:
        blockers.append("CHASSIS_NOT_EXPLICITLY_COVERED")
    if vehicle.engine_code and vehicle.engine_code not in evidence.exact_engine_codes:
        blockers.append("ENGINE_NOT_EXPLICITLY_COVERED")
    if vehicle.market and vehicle.market not in evidence.exact_markets:
        blockers.append("MARKET_NOT_EXPLICITLY_COVERED")
    if vehicle.production_month:
        if not evidence.production_start or not evidence.production_end:
            blockers.append("PRODUCTION_RANGE_NOT_VERIFIED")
        elif not (evidence.production_start <= vehicle.production_month <= evidence.production_end):
            blockers.append("PRODUCTION_DATE_OUTSIDE_EVIDENCE")
    # No inferred applicability: the record is usable only when every gate passes.
    return {
        "decision": "eligible_for_human_release_review" if not blockers else "blocked",
        "publish_allowed": False,  # human release approval is a separate workflow
        "blockers": sorted(set(blockers)),
        "technical_values_modified": False,
        "vin_decoded_by_this_module": False,
    }

if __name__ == "__main__":
    import json
    print(json.dumps({"module": "vehicle_applicability_gate_v0_76", "mode": "library_only",
                      "automatic_publication": False}, indent=2))
