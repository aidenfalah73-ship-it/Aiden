# AIDEN — PostgreSQL Migration Assessment (Phase 1)

Date: 2026-12-03
Branch: main
Scope: source inspection only; no database engine or application behavior changed.

## Confirmed repository structure

- The canonical base schema is `database_schema_v0_1.sql`.
- Incremental SQL migrations are stored at repository root as `migrations_002_*.sql` through `migrations_018_*.sql`.
- Backend code is in `backend/app/main.py` and `backend/app/repair_cases.py`.
- The checked-in SQLite reference database is `aiden_reference_v0_1.sqlite`.
- Backend regression tests live in `backend/tests/`; the CI workflow runs the full pytest suite.

## Portability findings from the migration scripts

The 17 incremental migration scripts (002–018) are not PostgreSQL-ready as-is. Source inspection found:

- SQLite connection pragmas (`PRAGMA`) across the migration set.
- SQLite conflict syntax (`INSERT OR IGNORE`) across most migrations.
- SQLite autoincrement declarations (`INTEGER PRIMARY KEY AUTOINCREMENT`) in account/history/feed tables.
- SQLite trigger abort behavior (`RAISE(ABORT, ...)`) and trigger definitions in multiple migrations.
- Views and triggers whose semantics must be preserved, including immutable evidence links and approval/source-state gates.
- SQLite JSON validation functions such as `json_valid`.
- A BLOB field used for encrypted refresh-recovery responses.
- The base schema also uses SQLite-specific collation/check/JSON conventions.

These are not mechanical text substitutions. Trigger behavior, uniqueness, null semantics, foreign keys, generated IDs, and transaction boundaries must be tested after translation.

## Application-level blockers

- `main.py` directly imports and uses `sqlite3`; the DB helper opens a SQLite connection and sets `sqlite3.Row` and `PRAGMA foreign_keys`.
- The application contains hundreds of qmark (`?`) SQL placeholders.
- The code uses SQLite-specific transaction control (including `BEGIN IMMEDIATE`), `sqlite3.IntegrityError`, and cursor `lastrowid`.
- `repair_cases.py` type-annotates SQLite connections and relies on SQLite row/lastrowid behavior.
- `bootstrap_admin.py` imports the existing SQLite-backed main module, so first-admin provisioning is also coupled to the current database adapter.

## Safe migration sequence

1. Freeze and checksum the current SQLite database; preserve an untouched backup.
2. Build a schema inventory from the actual database (tables, indexes, triggers, views, row counts, foreign-key violations) and compare it to all 18 schema/migration files.
3. Select a PostgreSQL driver and define a single connection/transaction interface. Do not expose driver-specific row/cursor objects to business logic.
4. Port the base schema and migrations in order, preserving constraints, indexes, triggers, views, and evidence immutability rules.
5. Refactor API and repair-case SQL behind the connection interface, including transaction isolation/locking, generated IDs, conflict handling, and integrity-error translation.
6. Port bootstrap-admin and all test fixtures to the same database interface.
7. Add PostgreSQL integration CI using a disposable PostgreSQL service; run the full existing regression suite against both SQLite (until removed) and PostgreSQL during transition.
8. Create a one-way, repeatable data importer. Verify table counts, primary/foreign-key integrity, critical account/session records, and representative technical records before cutover.
9. Deploy only after restart/persistence, backup/restore, auth lifecycle, review workflow, and repair-case acceptance tests pass.

## Explicit non-actions

- No production database was migrated.
- No Neon project or credentials were accessed.
- No Render service was deployed or modified.
- No schema, account, permission, or technical vehicle data was changed.
- This document is an implementation assessment, not a claim that PostgreSQL support exists.

## Current decision

Do not point the Android app or Render service at Neon yet. The next implementation unit should be a tested database abstraction and a PostgreSQL schema/migration branch, not a production cutover.
