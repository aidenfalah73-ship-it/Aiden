# AIDEN Project – Iraq | Project Status

Status snapshot: 2026-12-01  
Latest verified Backend source: AIDEN v0.85; Android build/deployment remain unverified

This file separates implemented source from verified runtime behavior. A source
file or static assertion is not proof of a successful Android build, deployment,
or automotive-data validation.

## Implemented in the inspected source

- FastAPI backend with authentication and protected endpoints.
- Vehicle option/selection and ECU configuration/consistency flows.
- DTC lookup and administrative review/approval workflows.
- Fuse, relay, wiring, pin-search, and component/sensor lookup API modules.
- Android Kotlin/Jetpack Compose application scaffold, login/auth clients,
  vehicle selector, DTC and electrical lookup screens, offline DTC cache,
  ECU selection, repair-case screen, and repair report screen.
- SQLite migration files and test fixtures, including repair-case and ECU
  integrity migrations.
- v0.60 adds bounded offline caching for approved component/sensor and wiring/pinout responses, with exact vehicle/ECU cache keys and provenance checks.
- v0.61 persists the dashboard-approved ECU ID and passes it into DTC, sensor, and wiring lookups; DTC cache identity now includes ECU ID.
- v0.62 upgrades the Android offline cache schema to 4, persists a withdrawal cursor/event ledger, validates contiguous feed batches, and atomically clears DTC/component cache on newly received withdrawal events.
- v0.63 adds an audited server-side source withdrawal lifecycle, append-only event feed, admin-only withdrawal action, and active-source filters across published views and vehicle/ECU resolution.

## Implemented in v0.65

- Added a unique six-hour WorkManager withdrawal-sync task constrained to connected network.
- Added background refresh-token rotation and encrypted persistence before withdrawal-feed sync.
- Scheduled the task on startup when a refresh session exists and after login; cancelled it on logout or invalid credentials.
- Added a process-local session lock shared by background refresh and logout.
- WorkManager dependency is 2.12.0; app minSdk 26 is compatible with the library minSdk 24.


## Implemented in v0.66

- Added migration 014 with a short-lived refresh-response recovery ledger.
- Refresh requests may include a stable idempotency key. Android derives it deterministically from the current refresh token, so WorkManager retries reuse the same key.
- The backend encrypts the exact successful refresh response using AES-256-GCM with a key derived from the configured JWT secret; only ciphertext is persisted.
- A retry of the same old refresh token with the same key can recover the exact response for 24 hours after rotation, covering lost HTTP responses and background retry delays.
- Reuse with a different/missing key remains treated as token replay and revokes the user's sessions; legacy clients remain compatible but do not get lost-response recovery.
- Added an authentication regression test that simulates a lost response, verifies byte-for-byte-equivalent JSON recovery, and confirms the successor token remains usable.

## v0.66 verification (2026-11-28)

- Full backend suite: 108 passed, 3 subtests passed.
- Auth-specific suite: 9 passed.
- Python bytecode compilation for backend app and tests: passed.
- Full Android Gradle build/APK, live HTTPS deployment, and physical-device behavior remain unverified.
- Migration 014 must be applied to the backend database before enabling this Android refresh client in a deployed environment.

## Tested in this environment on 2026-11-28

- Backend regression including v0.63: 107 passed, 3 subtests passed.
- v0.63 source withdrawal tests: 10 passed within the backend suite.
- Full SQLite migration chain from base schema through Migration 013: passed on a temporary database.
- Python bytecode compilation for backend app/tests: passed.
- FastAPI OpenAPI generation: passed; 39 paths, including the v0.63 withdrawal feed and admin action.
- v0.60/v0.61 offline-cache static integration checks: 19/110 passed.
- Current ECU-selection source/manifest checks: 10/10 passed.
- v0.62 withdrawal-cache source-contract checks: 5/5 passed.
- v0.63 selected current static/API integration checks: 8/8 passed.
- v0.65 targeted WorkManager contract tests: 6/6 passed.
- v0.65 combined withdrawal/cache/API-config regression selection: 20/20 passed.
- v0.65 actual AuthApi, TokenVault, scheduler and worker files passed isolated kotlinc compile/type check against local Android/WorkManager/JSON stubs.
- v0.62 DtcOfflineCache.kt isolated kotlinc syntax/type check against local Android/JSON stubs: passed.
- v0.61 ECU context propagation checks: 14/14 passed.
- Isolated Kotlin syntax/type check for the changed API/cache files: passed using local Android/JSON stubs; this is not a Gradle build.
- Release ZIP integrity and SHA-256 verification: passed.

## Not verified / blocked

- Full Android Gradle/Kotlin application build and APK generation: not run. No Gradle
  executable/wrapper or Android SDK is configured in this environment. The v0.65 AuthApi, TokenVault, scheduler and worker files passed isolated kotlinc syntax/type checking using stubs; this is not a real Android build.
- Installation and runtime behavior on a physical Android device: not tested.
- Live backend deployment, TLS endpoint configuration, and production database
  migration: not performed.
- Human review and source-applicability approval for automotive technical data:
  not completed by this QA run.
- Full real-world coverage across all vehicle makes/models/years/markets/ECUs:
  not established by the current test fixtures.

## QA discovery behavior

Root-level historical Android/static-check scripts execute checks at import time
and some raise `SystemExit`; unrestricted pytest discovery previously aborted
collection. `pytest.ini` now scopes default pytest discovery to `backend/tests`.
Run root-level static checks explicitly as needed; do not interpret the default
pytest count as the entire project test count.

## Next required work

1. Apply migration 014 in staging, then validate refresh recovery through real HTTPS with a dropped-response simulation.
2. Provision a reproducible Android SDK + Gradle build environment and run a real Kotlin/Gradle build.
3. Install the resulting APK on an Android device/emulator and test scheduling, logout cancellation, token rotation, withdrawal feed, and offline behavior.
4. Configure and deploy a real HTTPS backend; apply pending migrations to staging before production.
5. Define and approve a freshness policy for offline technical data after withdrawal-feed failures; do not display potentially withdrawn technical instructions without a valid policy.
6. Continue source-backed automotive data review; do not promote synthetic or unverified records to approved repair guidance.

## Implemented in v0.67 — read-only automotive catalog readiness audit

- Added `catalog_readiness_audit_v0_67.py`, a read-only audit for the three existing GM/Toyota seed datasets.
- Checks HTTPS source URL, source page/locator metadata, vehicle scope, and explicit per-record review states.
- Reports missing review-state metadata as a blocker; never infers approval, changes technical values, or publishes records.
- Added `DATA_READINESS_AUDIT_v0_67.json` with the measured results: 3 datasets, 115 catalog records, 0 publish-ready datasets. GM: 43 pending; Prius: 56 pending; Corolla: 13 pending and 3 missing explicit review-state metadata.
- Added 3 regression tests. These checks confirm the Prius dataset is scoped to 2007 USA and that relay data remains explicitly marked as not provided by its source.
- Automotive values were not changed. Human review and OEM/source applicability approval remain mandatory.


## Implemented in v0.68 — Corolla T-SB-0009-23 provenance completion

- Added explicit `pending_review` and page-3 source locators to the three Corolla DTC rows that lacked review metadata.
- Added page-1 applicability locators to all three Corolla vehicle scopes and all nine DTC fitment rows.
- Confirmed source scope from Toyota T-SB-0009-23: 2018/2019 Corolla 2ZR VDS BURHE FWD and 2020 Corolla M20 VDS group, USA market.
- Identified and recorded a source gap: printed page 6 lists a fuel-pressure inspection manual reference for Corolla Hatchback M20-FKS, but not for the Corolla scopes in this seed. The exact VIN/year/engine-matched Toyota TIS inspection procedure is required; no Hatchback procedure is generalized to Corolla.
- All 16 Corolla records remain `pending_review`; no approval or technical-value change was made.
- Verification: 9 selected catalog/provenance tests passed; full backend suite 108 passed with 3 subtests; Python compileall passed; no APK or live deployment performed.

## Implemented in v0.69 — strict per-record provenance and review-state gate

- Added `catalog_readiness_audit_v0_69.py` while retaining v0.67 for compatibility.
- The v0.69 audit rejects unknown review states and requires a record-level source locator (`source_locator`, `source_page`, `source_page_printed`, or `source_item`) before publication readiness can be true.
- Added regression coverage for unknown states, missing source locators, a complete approved fixture, and current-catalog audit results.
- Current audit: 3 datasets / 115 records / 0 publish-ready datasets; no invalid review states. GM has 40 records without record-level locators and remains blocked; Prius and Corolla have none missing this field but remain pending human review.
- Verification: 13 focused tests passed; backend suite 108 passed with 3 subtests; compileall passed.
- No technical values or approvals changed. No APK build or live deployment performed.


## Implemented in v0.74 — Corolla 1ZZ-FE MAF diagnostic reference

- Added a draft diagnostic dataset from Toyota Corolla Repair Manual RM821E, printed pages 05-151 to 05-154, for engine code 1ZZ-FE only.
- Captured DTC P0100/31, the manual's current-data interpretations, MAF supply and ECU signal voltage checks, harness continuity/short checks, and the +B circuit check to terminal 2 of the E.F.I. circuit opening relay.
- Added the five-terminal MAF connector face map (+B, E2G, VG, THA, E2). Kept the MAF-side E2G and ECU-side EVG labels distinct.
- Added a human-review clarification because wiring diagram A50419 depicts three circuit connections while connector view A51021 shows five terminals. The earlier v0.71 dataset was not silently edited; the proposed field clarification remains pending review.
- Explicitly distinguished the E.F.I. circuit opening relay in the relay block from the E.F.I. main relay shown in the Engine Room R/B and J/B diagram.
- v0.74 readiness audit: 7 datasets checked, 0 publish-ready; all 9 records in the new dataset remain pending human review.
- Verification on 2026-11-30: v0.74 focused tests 8 passed; selected prior catalog regressions 20 passed; backend suite 108 passed with 3 subtests; Python compileall passed.
- No technical values were approved or published. No APK build, live Backend deployment, or OpenAI API connection was performed.


## Implemented in v0.80 — per-record technical evidence links

- Added migration 017 with an immutable allowlisted link registry connecting each technical record type and record ID to one exact approved vehicle-fitment evidence record and its matching active source.
- Added `eligible_technical_evidence_links`, a fail-closed view that excludes links when evidence is no longer approved, the source is inactive, or evidence has been withdrawn; raw links remain for audit.
- Added five focused SQLite regression tests covering valid links, pending evidence, source mismatch, withdrawal behavior, immutability, allowlist, and migration idempotency.
- No automotive technical values were changed or approved.
- Remaining integration: administrative API to create links and update every technical read path to require eligible links. No APK, production deployment, or live OpenAI connection.


## Implemented in v0.85 — per-step DTC diagnostic evidence

- Added migration 018 to extend the immutable technical evidence registry with `dtc_diagnostic_steps`; existing links are copied forward, and the integrity triggers/view are recreated.
- `POST /v1/dtc/lookup` now publishes an approved diagnostic step only when that exact `step_id` has a live, approved, non-withdrawn evidence link. Unlinked steps remain withheld.
- Added the admin-only `POST /v1/admin/dtc/diagnostic-steps/{step_id}/evidence-link` path. It checks approval state, same active source, and make/model/year/engine/market scope before inserting an immutable evidence link and audit event.
- Because `vehicle_configurations` does not currently store a canonical chassis-code field, the admin endpoint also requires explicit human confirmation of chassis code and diagram revision from the cited source; this limitation is documented rather than represented as an automated check.
- Verification on 2026-12-01: Backend suite 151 passed with 3 subtests; new DTC-step/migration checks 5 passed; compileall passed; OpenAPI generated with 47 paths; full migration chain through 018 passed with zero foreign-key violations.
- No automotive technical values were added or modified. APK/Gradle build, physical-device test, production deployment, live OpenAI integration, and Windows 7 test were not performed.


## Implemented in v0.86 — Android DTC diagnostic-step evidence linking

- Added an admin-only candidate endpoint for approved diagnostic steps that have no live direct evidence link; candidates require approved catalog/fitment/step state and an active step source.
- Extended the approved vehicle-fitment-evidence review queue with an optional exact `source_id` filter, allowing the Android admin client to retrieve only approved evidence from the step's source.
- Added `AdminDtcEvidenceLinkApi.kt` and `AdminDtcEvidenceLinker` to the Android admin review screen. It filters evidence by exact source and vehicle make/model/year/engine/market, requires explicit chassis and diagram-revision confirmation, and submits a detailed link reason.
- Backend remains authoritative and rechecks all scope/state conditions before writing an immutable link and audit event.
- Updated Android version to 0.67.0 (versionCode 67), Backend API to 0.20.0, and OpenAPI to 48 paths.
- Verification on 2026-12-01: backend suite 155 passed with 3 subtests; Android admin static checks 11/11; Kotlin API client compiled against local dependency stubs; Python compileall passed; OpenAPI matched; SQLite migration chain through 018 passed with zero foreign-key violations.
- No automotive technical values changed and no migration was added. APK/Gradle build, physical-device test, production deployment, live OpenAI integration, and Windows 7 test were not performed.
