# AIDEN automotive catalog data-entry contract

Status: engineering contract derived from the current SQLite schema; this document does not approve or publish any automotive facts.

## 1. Identity and applicability

A technical record must be attached to the narrowest verified vehicle configuration available. The current schema separates:

- make and model (`vehicle_makes`, `vehicle_models`);
- configuration (`vehicle_configurations`), including model year, market, engine code, and optional displacement, fuel, transmission, and production range;
- ECU identity (`ecu_modules`), attached to a configuration;
- record-specific fitment (`dtc_fitments`, `component_fitments`, fuse-box configuration, or wiring-diagram configuration).

A make/model/year match alone is not sufficient evidence that an ECU, DTC behavior, fuse assignment, sensor location, or wiring pinout applies. Do not broaden an exact configuration or ECU result to neighboring years, markets, engines, trims, or modules without explicit source coverage.

## 2. Provenance required by the schema

Every DTC definition, DTC fitment, diagnostic step, fuse box, fuse position, relay position, component fitment, component test, wiring diagram, and connector pinout has a required `source_id`. Resolve it to a `source_documents` record.

Capture the source identity accurately: title, publisher, document number, revision, source type, URL when available, publication date when known, access date, and licensing note. Never invent a page, revision, URL, publication date, or document identifier. If the source cannot be identified precisely, leave the technical record in draft/pending review rather than fabricating provenance.

## 3. Confidence and review are separate

The schema permits confidence values `high`, `medium`, `low`, and `unknown`. Confidence is not a substitute for review approval.

Review states for catalog records are `draft`, `pending_review`, `approved`, and `rejected`; vehicle configurations use the corresponding `record_state`. Consumer-facing published views filter for approved records and, where defined, approved parent records/configurations.

Only an authorized human review may change a record to approved. This document does not grant approval and does not authorize direct publication.

## 4. Sensitive values: fail closed

Treat these as safety-critical values requiring explicit source support and exact applicability:

- fuse amperage, fuse position, circuit/function assignment;
- relay position and function;
- sensor/component location and test procedure;
- expected electrical/mechanical test values and pass/fail criteria;
- connector pin, terminal function, wire color/gauge, and circuit assignment;
- DTC diagnostic conditions and ECU-specific interpretation.

Do not infer a missing value from a similar model, engine family, adjacent model year, aftermarket forum, image resemblance, or generic code description. Store unknowns as unknown/draft; do not replace them with plausible guesses.

## 5. Correction workflow

Corrections belong in `correction_proposals`, with the target table/record, field path, old/new JSON values, source, reason, and proposer. A proposal is not an applied change. Review identity and timestamps must be recorded before an approved proposal is applied through the controlled workflow. Preserve the change history.

## 6. Evidence-link constraints

Where the evidence-link migrations are installed, technical evidence links are immutable and require approved fitment evidence plus a matching active source. The eligible-evidence view excludes withdrawn evidence and inactive sources. Verify the database's applied migration set before relying on these constraints; the base schema alone does not establish that later migrations are present.

## 7. Release checklist

Before a dataset release:

1. Verify exact make/model, configuration, market, engine, production scope, and ECU where relevant.
2. Verify every technical record has a resolvable source and correct document revision/page locator where applicable.
3. Verify confidence and human review state independently.
4. Confirm parent configuration/box/fitment/diagram records are approved as required by the published view.
5. Run schema, migration, provenance, and catalog regression tests against a disposable database copy.
6. Inspect the published views and withheld records; do not treat inventory counts as proof of correctness.
7. Record the release version, notes, reviewer/releaser, and timestamp.

## Schema references

This contract is based on `database_schema_v0_1.sql` and `migrations_018_dtc_diagnostic_step_evidence.sql` in this repository. It describes structural constraints only and contains no vehicle-specific technical specifications.
