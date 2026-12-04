#!/usr/bin/env python3
"""Prepare the Android-bundled SQLite catalog from the canonical database.

The repository database remains untouched. Corrective, source-scoped migrations are
applied to the Android asset copy and the result is validated before Gradle runs.
"""
from pathlib import Path
import shutil
import sqlite3

ROOT = Path(__file__).resolve().parent
SOURCE_DB = ROOT / "aiden_reference_v0_1.sqlite"
ANDROID_ASSET = ROOT / "android" / "app" / "src" / "main" / "assets" / "aiden_reference_v0_1.sqlite"
MIGRATION = ROOT / "migrations_019_correct_prius_2007_fuse_box_mapping.sql"


def main() -> None:
    for path in (SOURCE_DB, MIGRATION):
        if not path.is_file():
            raise SystemExit(f"Required input is missing: {path}")

    ANDROID_ASSET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_DB, ANDROID_ASSET)

    db = sqlite3.connect(ANDROID_ASSET)
    try:
        db.executescript(MIGRATION.read_text(encoding="utf-8"))
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"SQLite integrity_check failed: {integrity}")

        rows = db.execute(
            """
            SELECT CAST(p.slot_label AS INTEGER), b.location_type, p.review_state
            FROM fuse_positions p
            JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id
            JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id
            JOIN source_documents s ON s.source_id=v.source_id
            WHERE v.model_year=2007 AND v.market_code='USA'
              AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
              AND CAST(p.slot_label AS INTEGER) BETWEEN 15 AND 22
            ORDER BY CAST(p.slot_label AS INTEGER)
            """
        ).fetchall()
        expected_slots = list(range(15, 23))
        actual_slots = [row[0] for row in rows]
        if actual_slots != expected_slots:
            raise RuntimeError(f"Prius fuse mapping incomplete: {actual_slots}")
        if any(location != "engine_bay" or state != "pending_review"
               for _, location, state in rows):
            raise RuntimeError("Prius fuse mapping failed location/review-state validation")

        unresolved = db.execute(
            """
            SELECT COUNT(*)
            FROM fuse_boxes b
            JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id
            JOIN source_documents s ON s.source_id=v.source_id
            WHERE b.box_name='Unresolved fuse schedule group (positions 15–22)'
              AND v.model_year=2007 AND v.market_code='USA'
              AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
            """
        ).fetchone()[0]
        if unresolved:
            raise RuntimeError("Unresolved Prius fuse group still exists")

        print("ANDROID_SQLITE_PREPARE: PASS")
        print(f"Android asset: {ANDROID_ASSET}")
        print(f"Corrected Prius fuse slots: {len(rows)} (15–22), still pending_review")
        print(f"SQLite integrity: {integrity}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
