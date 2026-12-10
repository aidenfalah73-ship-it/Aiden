# Fuse fitment resolution — acceptance contract (2026-12-10)

## Purpose
Define a fail-closed contract for resolving equipment-dependent fuse records before any single amperage is shown in AIDEN. This document is a test specification; it does not change catalog data or implement runtime behavior.

## Reference fixture
- Dataset: `data/toyota_prius_2007_usa_fuses_v0_8.json`
- Declared scope: Toyota Prius, model year 2007, USA market, 1NZ-FXE, 1497 cc hybrid.
- Declared OEM source: Toyota 2007 Prius Owner's Manual, OM47568U, printed pages 397 and 435–436.
- Known variants from the structural audit: slots 26 and 27 have HID 15 A and halogen 10 A alternatives.
- Dataset records remain `pending_review`; this fixture must not be treated as publishable evidence.

## Resolver input contract
The resolver receives:
1. A vehicle identity with make, model, model year and market; engine/trim/equipment fields when known.
2. A dataset identifier and fuse slot identifier.
3. A catalog containing candidate records and their applicability conditions.

The resolver must not infer missing equipment from model year, trim name, a nearby record, or a default assumption.

## Required outcomes
| Condition | Required result | Single amperage allowed? |
|---|---|---|
| Vehicle scope does not match | `scope_mismatch` | No |
| No candidate for requested slot | `not_found` | No |
| Candidate has unresolved applicability | `needs_vehicle_configuration` | No |
| More than one candidate matches | `ambiguous_match` | No |
| Exactly one candidate matches, but record is pending review | `not_approved` | No |
| Exactly one candidate matches and record plus evidence are approved | `resolved` with source/evidence metadata | Yes |

## Acceptance test cases
1. **Unknown headlamp equipment:** request slot 26 or 27 with headlamp type absent. Return `needs_vehicle_configuration` or an alternatives response; never choose HID or halogen.
2. **HID explicitly confirmed:** only the HID candidate may match. The expected source value in the fixture is 15 A, but it remains non-displayable as an authoritative recommendation while the record is pending review.
3. **Halogen explicitly confirmed:** only the halogen candidate may match. The expected source value in the fixture is 10 A, subject to the same review gate.
4. **Conflicting equipment metadata:** if the vehicle profile says HID but a supplied configuration says halogen, return `ambiguous_match`/configuration conflict; do not select either.
5. **Wrong market or model year:** reject the fixture for non-USA or non-2007 vehicles unless another independently sourced fitment record explicitly covers that vehicle.
6. **Duplicate slot identifiers:** allow multiple records with the same group and slot when their applicability conditions are distinct; do not enforce uniqueness on `box_group + slot_number` alone.
7. **Unapproved record:** even with a unique fitment match, block publication when `review_state != approved` or approved evidence is absent.
8. **Missing applicability expression:** treat a variant record with missing/invalid applicability as unresolved, not universally applicable.
9. **No relay inference:** absence of relay records must return `not_found`; never synthesize relay positions from fuse positions or the owner's manual narrative.
10. **Traceability:** every resolved result must retain dataset ID/version, vehicle scope, record ID, printed source page/item, evidence reference and review state.

## Suggested result shape
```json
{
  "status": "needs_vehicle_configuration",
  "dataset_id": "aiden.toyota.prius.2007.usa.fuses.v0_8",
  "slot_number": 26,
  "candidates": [
    {
      "record_id": "source-record-id",
      "applicability": "equipment condition from source",
      "review_state": "pending_review"
    }
  ],
  "display_amperage_a": null
}
```
The example is a schema illustration only; it does not introduce a new technical value or claim that a runtime endpoint currently returns this shape.

## Release gate
Do not merge a resolver implementation until automated tests cover all cases above, source-page transcription has been independently reviewed, and the publication gate rejects unapproved records. Run the tests against both the catalog service and offline Android catalog adapter before producing an APK.

## Provenance and confidence
- Vehicle/source scope and variant facts: copied from the repository dataset and the 2026-12-09 structural audit; technical values have not been revalidated against rendered OEM pages in this specification.
- Resolver rules: engineering requirements designed to prevent unsafe ambiguity; not OEM technical facts.
- No catalog values were modified, approved, or published by this document.
