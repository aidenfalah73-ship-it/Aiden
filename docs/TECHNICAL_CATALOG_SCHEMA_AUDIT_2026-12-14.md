# AIDEN technical catalog schema audit — 2026-12-14

## Scope and status

This is a schema/provenance review, not a catalog-data approval. It does not add or modify vehicle specifications, DTC definitions, fuse ratings, relay assignments, sensor test values, wiring pinouts, or fitment records.

Repository baseline inspected: `main` (README identifies source package v0.95, dated 2026-12-02).

## Verified schema behavior

### Source withdrawal and published catalog views

Source: [migrations_013_catalog_withdrawal_feed.sql](../migrations_013_catalog_withdrawal_feed.sql)

Observed in the migration:
- `source_documents` gains a source lifecycle state constrained to `active` or `withdrawn`.
- Withdrawal events are append-only; update/delete triggers reject mutation.
- A withdrawn source cannot be reactivated by changing its state.
- Published views are defined for DTC catalog entries, DTC fitments, fuse positions, relay positions, component fitments, component tests, and connector pinouts.
- Those views require approved records and active source documents; vehicle configuration rows must be approved.

Applicability: database publication behavior for records exposed through these named views. This does not establish that the repository contains populated or approved records.

Confidence: high for the SQL behavior visible in this migration; no claim about live production database state.

### Immutable technical evidence links

Source: [migrations_018_dtc_diagnostic_step_evidence.sql](../migrations_018_dtc_diagnostic_step_evidence.sql)

Observed in the migration:
- Evidence links support `dtc_catalog`, `dtc_fitments`, `dtc_diagnostic_steps`, `fuse_positions`, `relay_positions`, `connector_pinouts`, `component_tests`, `component_fitments`, and `wiring_diagrams`.
- A link can only be inserted when its evidence is approved, its source is active, and the evidence/source IDs match.
- Existing evidence links are copied during the table rebuild.
- Update and delete triggers make evidence links immutable.
- The eligibility view excludes withdrawn evidence and inactive sources.

Applicability: evidence-link creation and publication eligibility for the listed record types. It does not validate the technical correctness of the linked source itself.

Confidence: high for the migration's declared SQL constraints; no claim that each record type currently has eligible rows.

### Runtime publication gate

Source: [backend/app/provenance_gate.py](../backend/app/provenance_gate.py)

Observed in the current `main` file:
- The allowlist contains the same nine technical record types listed above.
- Unknown record types, invalid IDs, and records without eligible evidence return no evidence / are withheld.
- The helper fails closed if the eligible-evidence view is missing.

Applicability: callers that use this helper before publishing technical records. This does not prove every API route calls it.

Confidence: high for the inspected helper implementation; route coverage remains unverified.

## Not yet verified

- Actual row counts by table and publication view.
- Which vehicle configurations are approved and distributable for offline first-install use.
- Coverage counts for DTCs, fuses, relays, sensors/components, connector pinouts, and wiring diagrams.
- Whether every public API endpoint applies the publication gate.
- Production SQLite migration level and data state.

## Next audit task

Inspect the canonical base schema and remaining migrations, then run a read-only inventory against a safe database copy. Report counts separately for total, approved, evidence-eligible, and withdrawn records. Do not publish or alter technical values during this audit.
