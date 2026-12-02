# AIDEN — Database Adapter Work Breakdown (Phase 2)

Date: 2026-12-03
Branch: main
Inspected source: `backend/app/main.py` (2,367 lines), `backend/app/repair_cases.py`, `backend/app/provenance_gate.py`, and migration files 002–018.

## Measured SQLite coupling in the API

A source scan of the current `main.py` found:

| Item | Observed count |
|---|---:|
| SQL placeholder question marks | 271 |
| `conn.execute(...)` call sites | 131 |
| `BEGIN IMMEDIATE` transaction statements | 8 |
| `sqlite3.IntegrityError` handlers | 5 |
| `cursor.lastrowid` uses | 5 |
| SQLite connection creation | 1 |
| SQLite row-factory setup | 1 |
| Foreign-key PRAGMA setup | 1 |

The API currently creates a SQLite connection in its `db()` context manager, configures `sqlite3.Row`, enables foreign keys per connection, and commits/rolls back at the context boundary.

These measurements show why a quick driver swap is unsafe: the database abstraction must preserve transaction semantics, returned-row behavior, generated identifiers, and constraint-error handling at every affected endpoint.

## Required adapter contract

Before refactoring endpoints, define and test a small internal contract:

1. `connect()` / context-managed connection lifecycle.
2. Mapping-style rows with stable column-name access.
3. Parameter binding without unsafe SQL interpolation.
4. Explicit transaction begin/commit/rollback, including a documented replacement for SQLite's `BEGIN IMMEDIATE` locking behavior.
5. A portable method to return generated primary keys.
6. A normalized integrity/unique-constraint exception contract.
7. Database initialization/migration version tracking.
8. Safe handling of encrypted refresh-recovery bytes and JSON fields.

The adapter must not silently emulate SQLite locking semantics with a weaker PostgreSQL transaction. Concurrency behavior for refresh-token rotation, one-pending-correction constraints, and admin review decisions needs dedicated race tests.

## Proposed implementation order

### A. Characterization tests (no behavior changes)
- Add tests that pin current auth registration/approval/login/refresh/logout behavior.
- Add concurrent refresh-token rotation and duplicate correction submission tests.
- Pin repair-case state transitions and generated IDs.
- Pin evidence immutability, source withdrawal, and review gates.
- Record current SQLite schema objects and row counts from a known test database.

### B. PostgreSQL schema/migrations
- Translate the base schema and migrations 002–018 into versioned PostgreSQL migrations.
- Replace SQLite-only PRAGMA, AUTOINCREMENT, conflict clauses, JSON functions, trigger aborts, and BLOB declarations with PostgreSQL equivalents.
- Preserve all FK, CHECK, uniqueness, immutable-evidence and approval/source-state guarantees.
- Test clean install and upgrade from every supported migration version.

### C. Adapter and application refactor
- Introduce the connection/transaction interface.
- Port API handlers in small groups while SQLite remains the regression reference.
- Port `repair_cases.py`, provenance gates, and `bootstrap_admin.py`.
- Normalize integrity errors and generated IDs; remove direct SQLite types from service contracts.

### D. Dual-engine CI and migration rehearsal
- Run the complete existing backend suite against SQLite and PostgreSQL.
- Run PostgreSQL-only concurrency/integration tests.
- Import a copy of the reference database into a disposable PostgreSQL instance.
- Compare row counts, primary keys, FK validity, critical auth/session rows, and representative technical records.
- Test restart persistence and backup/restore before any production cutover.

## Stop conditions

Do not configure the Android APK or production Render service to use PostgreSQL until:
- all existing backend regression tests pass on PostgreSQL;
- concurrency and authorization tests pass;
- data import reconciliation has no unexplained differences;
- backup/restore and restart-persistence checks pass.

## Scope and integrity note

This phase is a measured source inventory and implementation breakdown only. It does not change application code, database schemas, user accounts, technical catalog records, Render configuration, or Neon resources. No PostgreSQL compatibility is claimed yet.
