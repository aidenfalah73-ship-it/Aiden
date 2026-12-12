"""Fail-closed lookup helpers for technical-record provenance (AIDEN v0.81)."""
from __future__ import annotations
import sqlite3
from typing import Any

# Keep this allowlist synchronized with CHECK(technical_record_type) in
# migrations_018_dtc_diagnostic_step_evidence_links.sql.
# Keep this runtime allowlist synchronized with the latest schema constraint.
ALLOWED_TECHNICAL_RECORD_TYPES = frozenset({
    "dtc_catalog", "dtc_fitments", "dtc_diagnostic_steps", "fuse_positions", "relay_positions",
    "connector_pinouts", "component_tests", "component_fitments", "wiring_diagrams",
})


def eligible_evidence_for_record(
    conn: sqlite3.Connection, record_type: str, record_id: int
) -> list[dict[str, Any]]:
    """Return only currently eligible evidence links for one exact technical record.

    Unknown types and invalid IDs return no evidence. Callers must treat an empty
    result as NOT PUBLISHABLE; this helper never falls back to unlinked records.
    """
    if record_type not in ALLOWED_TECHNICAL_RECORD_TYPES or isinstance(record_id, bool) or not isinstance(record_id, int) or record_id <= 0:
        return []
    try:
        rows = conn.execute(
            """SELECT link_id, technical_record_type, technical_record_id,
                      evidence_id, source_id, linked_at, link_reason
               FROM eligible_technical_evidence_links
               WHERE technical_record_type=? AND technical_record_id=?
               ORDER BY link_id""",
            (record_type, record_id),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        # A database missing the evidence-registry migration is not publishable.
        # Fail closed for the expected missing-view case; surface other SQL faults.
        if "no such table: eligible_technical_evidence_links" in str(exc):
            return []
        raise
    return [dict(row) for row in rows]


def record_is_publishable(conn: sqlite3.Connection, record_type: str, record_id: int) -> bool:
    """Fail-closed publication predicate: at least one live evidence link is required."""
    return bool(eligible_evidence_for_record(conn, record_type, record_id))


def filter_publishable_records(
    conn: sqlite3.Connection, records: list[dict[str, Any]],
    record_type: str, id_field: str,
) -> tuple[list[dict[str, Any]], int]:
    """Keep only records with live, exact-scope approved evidence links.

    Returns (visible_records, withheld_count). Missing/invalid identifiers fail closed.
    """
    visible: list[dict[str, Any]] = []
    withheld = 0
    for record in records:
        record_id = record.get(id_field)
        evidence = eligible_evidence_for_record(conn, record_type, record_id)
        if evidence:
            item = dict(record)
            item["evidence_links"] = evidence
            visible.append(item)
        else:
            withheld += 1
    return visible, withheld
