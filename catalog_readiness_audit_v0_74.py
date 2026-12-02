#!/usr/bin/env python3
"""Read-only provenance/readiness audit for AIDEN automotive seed catalogs.

This tool never changes catalog values or promotes records to approved/published.
It checks metadata completeness and reports review blockers for human approval.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "data"
ALLOWED_REVIEW_STATES = {"pending_review", "pending", "needs_review", "approved", "published", "rejected", "withdrawn"}
SOURCE_EVIDENCE_KEYS = ("source_locator", "source_page", "source_page_printed", "source_item")

FILES = (
    "gm_18_na_118_seed_v0_5.json",
    "toyota_prius_2007_usa_fuses_v0_8.json",
    "toyota_tsb_0009_23_corolla_v0_6.json",
    "toyota_corolla_1zzfe_p0325_rm821e_v0_1.json",
    "toyota_corolla_1zzfe_efi_maf_wiring_rm821e_v0_1.json",
    "toyota_corolla_2005_1zzfe_usa_fuses_relays_v0_1.json",
    "toyota_corolla_1zzfe_maf_diagnostics_rm821e_v0_1.json",
)


def _nonempty(value: Any) -> bool:
    return value is not None and value != "" and value != [] and value != {}


def audit_file(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    issues: list[dict[str, str]] = []
    checks = {"source_url_https": False, "source_locator_present": False,
              "vehicle_scope_present": False, "records_review_state_explicit": True}

    source = data.get("source") or data.get("bulletin") or {}
    source_url = source.get("url") or source.get("source_url")
    checks["source_url_https"] = isinstance(source_url, str) and source_url.startswith("https://")
    if not checks["source_url_https"]:
        issues.append({"severity": "blocker", "code": "SOURCE_URL_MISSING_OR_INSECURE",
                       "detail": "المصدر لا يحتوي رابط HTTPS صالحاً"})

    locators = source.get("source_locators") or source.get("printed_pages")
    checks["source_locator_present"] = _nonempty(locators)
    if not checks["source_locator_present"]:
        issues.append({"severity": "blocker", "code": "SOURCE_LOCATOR_MISSING",
                       "detail": "لا توجد صفحات أو مواضع مرجعية قابلة للتتبع"})

    scope = data.get("vehicle_scope") or data.get("vehicle_scopes")
    checks["vehicle_scope_present"] = _nonempty(scope)
    if not checks["vehicle_scope_present"]:
        issues.append({"severity": "blocker", "code": "VEHICLE_SCOPE_MISSING",
                       "detail": "نطاق السيارة/السوق غير محدد"})

    record_groups = {}
    for key in ("dtcs", "fitments", "fitment_links", "procedures", "diagnostic_procedures", "connector_pinouts", "technical_values_for_human_review", "fuse_boxes", "fuse_positions", "relays", "circuits"):
        value = data.get(key)
        if isinstance(value, list):
            record_groups[key] = value
    # Audit nested circuit connections independently: a parent diagram citation
    # must not substitute for a pin-level source locator or review decision.
    audit_records = []
    for group, records in record_groups.items():
        for index, record in enumerate(records):
            audit_records.append((group, index, record))
            if group == "circuits" and isinstance(record, dict):
                connections = record.get("connections")
                if isinstance(connections, list):
                    for child_index, connection in enumerate(connections):
                        audit_records.append((f"circuits[{index}].connections", child_index, connection))
    total_records = len(audit_records)
    explicit_states = 0
    pending_records = 0
    approved_records = 0
    missing_state_records = 0
    invalid_state_records = 0
    missing_source_locator_records = 0
    for group, index, record in audit_records:
        state = record.get("review_state") if isinstance(record, dict) else None
        if state:
            explicit_states += 1
            if state not in ALLOWED_REVIEW_STATES:
                invalid_state_records += 1
                issues.append({"severity": "blocker", "code": "REVIEW_STATE_INVALID",
                               "detail": f"{group}[{index}] يحتوي review_state غير مسموح: {state}"})
            if state in {"pending_review", "pending", "needs_review"}:
                pending_records += 1
            if state in {"approved", "published"}:
                approved_records += 1
        else:
            missing_state_records += 1
            checks["records_review_state_explicit"] = False
            issues.append({"severity": "blocker", "code": "REVIEW_STATE_MISSING",
                           "detail": f"{group}[{index}] لا يحتوي حالة مراجعة صريحة"})
        if isinstance(record, dict) and not any(_nonempty(record.get(key)) for key in SOURCE_EVIDENCE_KEYS):
            missing_source_locator_records += 1
            issues.append({"severity": "blocker", "code": "RECORD_SOURCE_LOCATOR_MISSING",
                           "detail": f"{group}[{index}] لا يحتوي موضع مصدر قابل للتتبع"})

    if total_records == 0:
        issues.append({"severity": "warning", "code": "NO_CATALOG_RECORDS",
                       "detail": "لم تُعثر على سجلات ضمن مجموعات الفحص المعروفة"})

    state = data.get("dataset_status") or data.get("data_state") or "unspecified"
    publish_ready = (all(checks.values()) and missing_state_records == 0
                     and invalid_state_records == 0 and missing_source_locator_records == 0
                     and pending_records == 0 and approved_records > 0)
    if pending_records:
        issues.append({"severity": "review_required", "code": "HUMAN_REVIEW_PENDING",
                       "detail": f"{pending_records} سجل/سجلات ما زالت بانتظار المراجعة"})
    if approved_records == 0:
        issues.append({"severity": "review_required", "code": "NO_APPROVED_RECORDS",
                       "detail": "لا يوجد سجل معتمد؛ يمنع النشر أو تقديمه كإرشاد إصلاح معتمد"})

    return {
        "file": path.name,
        "dataset_version": data.get("dataset_version"),
        "declared_state": state,
        "source_url": source_url,
        "record_counts": {name: len(records) for name, records in record_groups.items()},
        "total_records": total_records,
        "review_state_counts": {"explicit": explicit_states, "pending": pending_records,
                                 "approved_or_published": approved_records,
                                 "missing": missing_state_records,
                                 "invalid": invalid_state_records,
                                 "missing_source_locator": missing_source_locator_records},
        "checks": checks,
        "publish_ready": publish_ready,
        "issues": issues,
    }


def build_report(data_dir: Path) -> dict[str, Any]:
    results = []
    for filename in FILES:
        path = data_dir / filename
        if not path.is_file():
            results.append({"file": filename, "publish_ready": False,
                            "issues": [{"severity": "blocker", "code": "FILE_MISSING",
                                        "detail": "ملف مجموعة البيانات غير موجود"}]})
        else:
            results.append(audit_file(path))
    return {
        "audit_version": "0.74",
        "mode": "read_only",
        "technical_values_modified": False,
        "automatic_approval_performed": False,
        "datasets_checked": len(results),
        "publish_ready_datasets": sum(bool(x.get("publish_ready")) for x in results),
        "datasets": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_report(args.data_dir)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
