# AIDEN provenance gate review — 2026-12-08

## Scope
Read-only review of `backend/app/provenance_gate.py` on branch
`feature/offline-local-catalog`. No vehicle-specific technical values,
approval states, database records, migrations, or Android code were changed.

## Verified behavior
- The allowlist contains the supported technical record types, including DTC,
  fuse, relay, connector, component-test, fitment, and wiring-diagram records.
- Invalid record types and invalid/non-positive IDs return no evidence.
- Evidence lookup is exact on both technical record type and record ID.
- The helper reads only from `eligible_technical_evidence_links`; it does not
  fall back to unlinked source records.
- A missing evidence view is treated as no eligible evidence (fail closed).
- `record_is_publishable` requires at least one eligible evidence link.
- `filter_publishable_records` withholds records without eligible links and
  attaches the returned evidence links to visible records.

## Review finding
`filter_publishable_records` currently calls the evidence lookup once per
record. For a list of N records this can issue N SQL queries (an N+1-style
lookup pattern). This is a performance concern for large offline catalogs,
not evidence of incorrect publication behavior.

## Safe follow-up
Before optimizing, add tests that prove exact-scope matching, invalid-ID
withholding, missing-view fail-closed behavior, and mixed visible/withheld
results. Then consider a parameterized batch lookup grouped by record type.
Preserve the current fail-closed behavior and never publish a record merely
because another record of the same vehicle has evidence.

## Verification limits
This was a source inspection through the GitHub file API. No local checkout,
Python test run, SQLite fixture, Android build, APK, deployment, or live-device
test was available/performed in this task. The finding is therefore a code
review observation, not a benchmark result.
