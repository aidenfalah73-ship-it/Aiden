"""AIDEN v0.55 repair-case workflow service.

Database-agnostic at the connection boundary: callers provide a sqlite3
connection with foreign_keys enabled. This module does not expose an HTTP route
or bypass authentication; API handlers must authorize before calling it.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from typing import Any, Optional

CASE_STATES = {"open", "in_repair", "verification_pending", "closed", "cancelled"}
DTC_STATES = {"current", "pending", "history", "permanent", "unknown"}
VERIFICATION_TYPES = {"post_repair_scan", "measurement", "road_test", "visual_check", "other"}
VERIFICATION_RESULTS = {"passed", "failed", "inconclusive"}
TRANSITIONS = {
    "open": {"in_repair", "cancelled"},
    "in_repair": {"verification_pending", "cancelled"},
    "verification_pending": {"in_repair", "closed", "cancelled"},
    "closed": set(),
    "cancelled": set(),
}


class RepairCaseError(ValueError):
    """A user-correctable repair-case workflow validation error."""


def _required_text(value: Any, field: str, limit: int = 4000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise RepairCaseError(f"{field} must be non-empty text (max {limit} characters)")
    return value.strip()


def _json_object(value: Any, field: str) -> str:
    if not isinstance(value, dict):
        raise RepairCaseError(f"{field} must be a JSON object")
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise RepairCaseError(f"{field} contains a non-JSON value") from exc


def _case(conn: sqlite3.Connection, case_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM repair_cases WHERE case_id=?", (case_id,)).fetchone()
    if row is None:
        raise RepairCaseError("repair case not found")
    return row


def create_case(conn: sqlite3.Connection, *, vehicle_identity: dict,
                reported_symptoms: str, odometer_km: Optional[int] = None,
                created_by: Optional[int] = None, now: Optional[int] = None) -> str:
    identity = _json_object(vehicle_identity, "vehicle_identity")
    symptoms = _required_text(reported_symptoms, "reported_symptoms")
    if odometer_km is not None and (isinstance(odometer_km, bool) or not isinstance(odometer_km, int) or odometer_km < 0):
        raise RepairCaseError("odometer_km must be a non-negative integer or null")
    stamp = int(time.time()) if now is None else int(now)
    case_id = str(uuid.uuid4())
    conn.execute("""INSERT INTO repair_cases
        (case_id,vehicle_identity_json,reported_symptoms,odometer_km,created_by,created_at,updated_at)
        VALUES(?,?,?,?,?,?,?)""",
        (case_id, identity, symptoms, odometer_km, created_by, stamp, stamp))
    return case_id


def add_dtc_observation(conn: sqlite3.Connection, case_id: str, *, code: str,
                        status: str = "current", control_module: Optional[str] = None,
                        scan_tool: Optional[str] = None, evidence_ref: Optional[str] = None,
                        now: Optional[int] = None) -> int:
    _case(conn, case_id)
    code = _required_text(code, "code", 16).upper()
    if status not in DTC_STATES:
        raise RepairCaseError("unsupported DTC status")
    cur = conn.execute("""INSERT INTO case_dtc_observations
        (case_id,dtc_code,status,control_module,scan_tool,evidence_ref,observed_at)
        VALUES(?,?,?,?,?,?,?)""",
        (case_id, code, status, control_module, scan_tool, evidence_ref,
         int(time.time()) if now is None else int(now)))
    return int(cur.lastrowid)


def add_measurement(conn: sqlite3.Connection, case_id: str, *, name: str,
                    value: str, unit: Optional[str] = None,
                    test_conditions: Optional[dict] = None, tool_name: Optional[str] = None,
                    procedure_ref: Optional[str] = None, now: Optional[int] = None) -> int:
    _case(conn, case_id)
    conditions = _json_object(test_conditions or {}, "test_conditions")
    cur = conn.execute("""INSERT INTO diagnostic_measurements
        (case_id,measurement_name,measured_value,unit,test_conditions,tool_name,procedure_ref,measured_at)
        VALUES(?,?,?,?,?,?,?,?)""",
        (case_id, _required_text(name, "name", 200), _required_text(value, "value", 200),
         unit, conditions, tool_name, procedure_ref, int(time.time()) if now is None else int(now)))
    return int(cur.lastrowid)


def add_repair_action(conn: sqlite3.Connection, case_id: str, *, action_type: str,
                      description: str, parts: Optional[list] = None,
                      performed_by: Optional[int] = None, outcome_note: Optional[str] = None,
                      evidence_ref: Optional[str] = None, now: Optional[int] = None) -> int:
    row = _case(conn, case_id)
    if row["case_status"] not in {"open", "in_repair", "verification_pending"}:
        raise RepairCaseError("cannot add a repair action to a terminal case")
    if parts is None:
        parts = []
    if not isinstance(parts, list):
        raise RepairCaseError("parts must be a JSON array")
    try:
        parts_json = json.dumps(parts, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise RepairCaseError("parts contains a non-JSON value") from exc
    cur = conn.execute("""INSERT INTO repair_actions
        (case_id,action_type,description,parts_json,performed_by,performed_at,outcome_note,evidence_ref)
        VALUES(?,?,?,?,?,?,?,?)""",
        (case_id, _required_text(action_type, "action_type", 80),
         _required_text(description, "description"), parts_json, performed_by,
         int(time.time()) if now is None else int(now), outcome_note, evidence_ref))
    return int(cur.lastrowid)


def add_verification(conn: sqlite3.Connection, case_id: str, *, verification_type: str,
                     result: str, details: str, verified_by: Optional[int] = None,
                     evidence_ref: Optional[str] = None, now: Optional[int] = None) -> int:
    row = _case(conn, case_id)
    if row["case_status"] not in {"in_repair", "verification_pending"}:
        raise RepairCaseError("case must be in repair or awaiting verification")
    if verification_type not in VERIFICATION_TYPES:
        raise RepairCaseError("unsupported verification type")
    if result not in VERIFICATION_RESULTS:
        raise RepairCaseError("unsupported verification result")
    cur = conn.execute("""INSERT INTO repair_verifications
        (case_id,verification_type,result,details,verified_by,verified_at,evidence_ref)
        VALUES(?,?,?,?,?,?,?)""",
        (case_id, verification_type, result, _required_text(details, "details"),
         verified_by, int(time.time()) if now is None else int(now), evidence_ref))
    return int(cur.lastrowid)


def transition_case(conn: sqlite3.Connection, case_id: str, target: str, *,
                    approved_by: Optional[int] = None, now: Optional[int] = None) -> None:
    row = _case(conn, case_id)
    current = row["case_status"]
    if target not in CASE_STATES or target not in TRANSITIONS[current]:
        raise RepairCaseError(f"invalid case transition: {current} -> {target}")
    stamp = int(time.time()) if now is None else int(now)
    if target == "closed":
        if approved_by is None:
            raise RepairCaseError("approved_by is required to close a case")
        if conn.execute("SELECT 1 FROM repair_actions WHERE case_id=? LIMIT 1", (case_id,)).fetchone() is None:
            raise RepairCaseError("case_close_requires_repair_action")
        if conn.execute("SELECT 1 FROM repair_verifications WHERE case_id=? AND result='passed' LIMIT 1", (case_id,)).fetchone() is None:
            raise RepairCaseError("case_close_requires_passed_verification")
        conn.execute("""UPDATE repair_cases SET case_status=?,approved_by=?,closed_at=?,updated_at=?
                        WHERE case_id=?""", (target, approved_by, stamp, stamp, case_id))
    else:
        conn.execute("UPDATE repair_cases SET case_status=?,updated_at=? WHERE case_id=?",
                     (target, stamp, case_id))


def get_case_summary(conn: sqlite3.Connection, case_id: str) -> dict[str, Any]:
    row = conn.execute("""SELECT s.*, c.odometer_km FROM v_repair_case_summary s
                          JOIN repair_cases c ON c.case_id=s.case_id WHERE s.case_id=?""", (case_id,)).fetchone()
    if row is None:
        raise RepairCaseError("repair case not found")
    result = dict(row)
    result["vehicle_identity"] = json.loads(result.pop("vehicle_identity_json"))
    return result


def get_case_report(conn: sqlite3.Connection, case_id: str) -> dict[str, Any]:
    """Return a complete, ordered repair dossier for an authorized caller.

    Authorization is deliberately left to the API layer, before this function
    is called. JSON columns are decoded defensively so malformed legacy rows
    do not break the whole report.
    """
    summary = get_case_summary(conn, case_id)

    def rows(sql: str, params: tuple[Any, ...]) -> list[dict[str, Any]]:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]

    dtcs = rows(
        """SELECT observation_id, dtc_code, status, control_module, scan_tool,
                  observed_at, evidence_ref
           FROM case_dtc_observations WHERE case_id=? ORDER BY observed_at, observation_id""",
        (case_id,),
    )
    measurements = rows(
        """SELECT measurement_id, measurement_name, measured_value, unit,
                  test_conditions, tool_name, measured_at, procedure_ref
           FROM diagnostic_measurements WHERE case_id=? ORDER BY measured_at, measurement_id""",
        (case_id,),
    )
    actions = rows(
        """SELECT action_id, action_type, description, parts_json, performed_by,
                  performed_at, outcome_note, evidence_ref
           FROM repair_actions WHERE case_id=? ORDER BY performed_at, action_id""",
        (case_id,),
    )
    verifications = rows(
        """SELECT verification_id, verification_type, result, details,
                  verified_by, verified_at, evidence_ref
           FROM repair_verifications WHERE case_id=? ORDER BY verified_at, verification_id""",
        (case_id,),
    )
    for item in measurements:
        try:
            item["test_conditions"] = json.loads(item["test_conditions"] or "{}")
        except (TypeError, json.JSONDecodeError):
            item["test_conditions"] = {}
    for item in actions:
        try:
            item["parts"] = json.loads(item.pop("parts_json") or "[]")
        except (TypeError, json.JSONDecodeError):
            item["parts"] = []
    return {
        "report_version": 1,
        "case": summary,
        "dtcs": dtcs,
        "measurements": measurements,
        "actions": actions,
        "verifications": verifications,
    }
