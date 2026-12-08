#!/usr/bin/env python3
"""Back up the live SQLite database, then apply AIDEN migration 013 safely.

This is intended for a Railway pre-deploy command. It fails closed if the
expected schema, migration prerequisites, backup space, or backup integrity
cannot be verified. It never deletes older backups.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
from pathlib import Path
import shutil
import sqlite3
import sys


def scalar(conn: sqlite3.Connection, sql: str, args=()):
    row = conn.execute(sql, args).fetchone()
    return row[0] if row else None


def table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return scalar(
        conn,
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (name,),
    ) == 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--db-path",
        default=os.environ.get("AIDEN_DB_PATH", "/data/aiden_reference_v0_1.sqlite"),
    )
    parser.add_argument(
        "--migration-path",
        default=str(Path(__file__).resolve().parents[1] / "migrations_013_catalog_withdrawal_feed.sql"),
    )
    parser.add_argument("--backup-dir", default="/data/backups")
    args = parser.parse_args()

    db_path = Path(args.db_path)
    migration_path = Path(args.migration_path)
    backup_dir = Path(args.backup_dir)

    if not db_path.is_file() or db_path.stat().st_size == 0:
        raise RuntimeError(f"Database file missing or empty: {db_path}")
    if not migration_path.is_file():
        raise RuntimeError(f"Migration file missing: {migration_path}")

    migration_sql = migration_path.read_text(encoding="utf-8")
    if "VALUES (13," not in migration_sql or "source_state" not in migration_sql:
        raise RuntimeError("Migration file does not match expected migration 013")

    backup_dir.mkdir(parents=True, exist_ok=True)
    db_size = db_path.stat().st_size
    free_bytes = shutil.disk_usage(backup_dir).free
    if free_bytes < int(db_size * 1.25) + 16 * 1024 * 1024:
        raise RuntimeError(
            f"Insufficient free space for verified backup: db={db_size}, free={free_bytes}"
        )

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = backup_dir / f"{db_path.stem}.before_migration_013.{stamp}.sqlite"
    if backup_path.exists():
        raise RuntimeError(f"Refusing to overwrite existing backup: {backup_path}")

    source = sqlite3.connect(str(db_path), timeout=30)
    source.row_factory = sqlite3.Row
    source.execute("PRAGMA busy_timeout=30000")
    source.execute("PRAGMA foreign_keys=ON")
    try:
        if not table_exists(source, "schema_migrations"):
            raise RuntimeError("schema_migrations table is missing")
        if not table_exists(source, "source_documents") or not table_exists(source, "app_users"):
            raise RuntimeError("Required source_documents/app_users tables are missing")

        versions = {
            int(row[0])
            for row in source.execute("SELECT version FROM schema_migrations").fetchall()
        }
        if 13 in versions:
            columns = {row[1] for row in source.execute("PRAGMA table_info(source_documents)")}
            if "source_state" not in columns:
                raise RuntimeError("Migration 013 is marked applied but source_state is missing")
            print("Migration 013 already applied; no changes made.")
            return 0
        columns = {row[1] for row in source.execute("PRAGMA table_info(source_documents)")}
        if "source_state" in columns:
            raise RuntimeError(
                "source_state exists but migration 013 is not recorded; refusing ambiguous partial repair"
            )

        # SQLite's backup API takes a consistent snapshot while the live DB is open.
        backup = sqlite3.connect(str(backup_path))
        try:
            source.backup(backup)
            result = scalar(backup, "PRAGMA integrity_check")
            if result != "ok":
                raise RuntimeError(f"Backup integrity_check failed: {result}")
            backup.commit()
        finally:
            backup.close()

        # Verify the backup is readable and contains the same migration ledger.
        check = sqlite3.connect(str(backup_path))
        try:
            if scalar(check, "SELECT COUNT(*) FROM schema_migrations") != len(versions):
                raise RuntimeError("Backup verification failed: migration ledger mismatch")
        finally:
            check.close()

        # Restore the two explicit prerequisites on legacy volumes only after
        # the verified backup exists. Both migrations are additive/idempotent.
        prerequisite_files = (
            (7, "migrations_007_auth_accounts.sql"),
            (12, "migrations_012_prevent_ecu_reassignment.sql"),
        )
        for version, filename in prerequisite_files:
            if version in versions:
                continue
            prerequisite_path = Path(__file__).resolve().parents[1] / filename
            if not prerequisite_path.is_file():
                raise RuntimeError(f"Required prerequisite migration file missing: {prerequisite_path}")
            prerequisite_sql = prerequisite_path.read_text(encoding="utf-8")
            if f"VALUES ({version}," not in prerequisite_sql:
                raise RuntimeError(f"Prerequisite migration {version} is missing its ledger entry")
            prerequisite_body = "\n".join(
                line for line in prerequisite_sql.splitlines()
                if not line.strip().upper().startswith("PRAGMA FOREIGN_KEYS")
            )
            source.executescript("BEGIN IMMEDIATE;\n" + prerequisite_body + "\n")
            source.commit()
            versions = {
                int(row[0])
                for row in source.execute("SELECT version FROM schema_migrations").fetchall()
            }

        if 7 not in versions or 12 not in versions:
            raise RuntimeError(
                f"Migration prerequisites not met after safe bootstrap (found {sorted(versions)})"
            )

        # Keep migration 013 atomic: any SQL or postcondition failure rolls it back.
        migration_body = "\n".join(
            line for line in migration_sql.splitlines()
            if not line.strip().upper().startswith("PRAGMA FOREIGN_KEYS")
        )
        source.executescript("BEGIN IMMEDIATE;\n" + migration_body + "\n")
        columns = {row[1] for row in source.execute("PRAGMA table_info(source_documents)")}
        if "source_state" not in columns:
            raise RuntimeError("Postcondition failed: source_state column not created")
        if scalar(source, "SELECT 1 FROM schema_migrations WHERE version=13") != 1:
            raise RuntimeError("Postcondition failed: migration 013 ledger entry missing")
        for name in (
            "catalog_withdrawal_events",
            "trg_catalog_withdrawal_events_no_update",
            "trg_catalog_withdrawal_events_no_delete",
            "trg_source_documents_no_reactivation",
            "v_published_dtc",
            "v_published_dtc_fitments",
            "v_published_fuse_positions",
            "v_published_relay_positions",
            "v_published_component_fitments",
            "v_published_component_tests",
            "v_published_connector_pinouts",
        ):
            kind = "table" if name == "catalog_withdrawal_events" else (
                "view" if name.startswith("v_") else "trigger"
            )
            if scalar(
                source,
                "SELECT 1 FROM sqlite_master WHERE type=? AND name=?",
                (kind, name),
            ) != 1:
                raise RuntimeError(f"Postcondition failed: missing {kind} {name}")
        fk_errors = source.execute("PRAGMA foreign_key_check").fetchmany(5)
        if fk_errors:
            raise RuntimeError(f"Postcondition failed: foreign key violations: {fk_errors}")
        source.commit()

        if scalar(source, "PRAGMA integrity_check") != "ok":
            raise RuntimeError("Post-migration integrity_check failed")
        print(f"Migration 013 applied successfully. Verified backup: {backup_path}")
        return 0
    except Exception:
        if source.in_transaction:
            source.rollback()
        raise
    finally:
        source.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"SAFE MIGRATION ABORTED: {exc}", file=sys.stderr)
        raise SystemExit(1)
