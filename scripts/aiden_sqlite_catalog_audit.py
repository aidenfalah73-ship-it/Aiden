#!/usr/bin/env python3
"""Read-only inventory of AIDEN automotive catalog coverage.

This tool reports counts only. It never inserts, updates, deletes, migrates,
or publishes automotive records. Run against a copy or a quiescent database.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any

CATALOG_TABLES = {
    "vehicle_makes": None,
    "vehicle_models": None,
    "vehicle_configurations": "record_state",
    "ecu_modules": "review_state",
    "dtc_catalog": "review_state",
    "dtc_fitments": "review_state",
    "dtc_diagnostic_steps": "review_state",
    "fuse_boxes": "review_state",
    "fuse_positions": "review_state",
    "relay_positions": "review_state",
    "component_catalog": None,
    "component_fitments": "review_state",
    "component_tests": "review_state",
    "wiring_diagrams": "review_state",
    "connector_pinouts": "review_state",
    "correction_proposals": "status",
    "change_log": None,
    "dataset_releases": None,
}

PUBLISHED_VIEWS = (
    "v_published_dtc",
    "v_published_dtc_fitments",
    "v_published_fuse_positions",
    "v_published_relay_positions",
    "v_published_component_fitments",
    "v_published_component_tests",
    "v_published_connector_pinouts",
)

def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'

def object_names(conn: sqlite3.Connection) -> dict[str, str]:
    rows = conn.execute(
        "SELECT name, type FROM sqlite_master WHERE type IN ('table','view')"
    ).fetchall()
    return {str(name): str(kind) for name, kind in rows}

def count_object(conn: sqlite3.Connection, name: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {quote_identifier(name)}").fetchone()[0])

def columns_for(conn: sqlite3.Connection, table: str) -> set[str]:
    return {str(row[1]) for row in conn.execute(
        f"PRAGMA table_info({quote_identifier(table)})"
    ).fetchall()}

def inventory(conn: sqlite3.Connection) -> dict[str, Any]:
    names = object_names(conn)
    tables: dict[str, Any] = {}
    for table, state_column in CATALOG_TABLES.items():
        if names.get(table) != "table":
            tables[table] = {"present": False}
            continue
        item: dict[str, Any] = {"present": True, "total": count_object(conn, table)}
        columns = columns_for(conn, table)
        if state_column and state_column in columns:
            state_counts = conn.execute(
                f"SELECT {quote_identifier(state_column)}, COUNT(*) "
                f"FROM {quote_identifier(table)} GROUP BY {quote_identifier(state_column)} "
                "ORDER BY 1"
            ).fetchall()
            item["states"] = {str(state): int(count) for state, count in state_counts}
        tables[table] = item

    published = {
        view: ({"present": True, "rows": count_object(conn, view)}
               if names.get(view) == "view" else {"present": False})
        for view in PUBLISHED_VIEWS
    }

    evidence: dict[str, Any] = {"present": names.get("eligible_technical_evidence_links") == "view"}
    if evidence["present"]:
        rows = conn.execute(
            "SELECT technical_record_type, COUNT(*) "
            "FROM eligible_technical_evidence_links "
            "GROUP BY technical_record_type ORDER BY technical_record_type"
        ).fetchall()
        evidence["eligible_links_by_record_type"] = {
            str(record_type): int(count) for record_type, count in rows
        }
    else:
        evidence["eligible_links_by_record_type"] = None

    source_info: dict[str, Any] = {"present": names.get("source_documents") == "table"}
    if source_info["present"]:
        source_cols = columns_for(conn, "source_documents")
        source_info["total"] = count_object(conn, "source_documents")
        if "source_state" in source_cols:
            rows = conn.execute(
                "SELECT source_state, COUNT(*) FROM source_documents "
                "GROUP BY source_state ORDER BY source_state"
            ).fetchall()
            source_info["states"] = {str(state): int(count) for state, count in rows}
    migrations = None
    if names.get("schema_migrations") == "table":
        migrations = [
            {"version": int(version), "name": str(name)}
            for version, name in conn.execute(
                "SELECT version, name FROM schema_migrations ORDER BY version"
            ).fetchall()
        ]

    return {
        "report_type": "read_only_catalog_inventory",
        "tables": tables,
        "published_views": published,
        "technical_evidence": evidence,
        "sources": source_info,
        "schema_migrations": migrations,
        "limitations": [
            "Counts do not establish technical correctness.",
            "Published-view counts depend on the database migrations actually applied.",
            "Vehicle applicability must be checked per exact configuration and ECU.",
            "A zero or missing count is not permission to infer or fabricate technical values."
        ],
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="SQLite database file (opened read-only)")
    args = parser.parse_args()
    path = args.database.expanduser().resolve()
    if not path.is_file():
        parser.error(f"database file does not exist: {path}")
    uri = path.as_uri() + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA query_only = ON")
            print(json.dumps(inventory(conn), ensure_ascii=False, indent=2))
        finally:
            conn.close()
    except sqlite3.Error as exc:
        parser.exit(2, f"SQLite audit failed: {exc}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
