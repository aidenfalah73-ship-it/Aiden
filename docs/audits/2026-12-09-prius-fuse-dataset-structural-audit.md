# Toyota Prius 2007 USA fuse dataset — structural audit (2026-12-09)

## Scope
- Dataset: `data/toyota_prius_2007_usa_fuses_v0_8.json`
- Dataset ID: `aiden.toyota.prius.2007.usa.fuses.v0_8`
- Vehicle scope declared by the dataset: Toyota Prius, model year 2007, USA market, 1NZ-FXE, 1497 cc, gasoline hybrid.
- Declared source: Toyota Motor Sales, U.S.A., Inc., 2007 Prius Owner's Manual, document OM47568U, Part No. 01999-47568.
- Source pages declared: fuse location map p.397; fuse schedules pp.435–436; engine specification p.430.

## Checks performed
A read-only structural inspection of the complete JSON document found:
- 52 fuse-position records across 3 declared groups: instrument panel 14, engine bay 36, luggage compartment 2.
- All 52 records have the required structural fields checked in this audit: printed source page, source item, fuse identifier, numeric amperage, function text and a box-group reference.
- All 52 records are marked `pending_review`; none is approved for publication by this audit.
- No invalid fuse-box group references were found.
- Two repeated physical slot numbers are intentional equipment variants, not duplicate records:
  - Slot 26: HID 15 A vs halogen 10 A, both labelled H-LP LO RH.
  - Slot 27: HID 15 A vs halogen 10 A, both labelled H-LP LO LH.
  Both variants carry explicit applicability conditions. A vehicle-specific UI must resolve headlamp equipment before showing one value; if equipment is unknown, it must show both as alternatives with a warning and must not imply either is confirmed.
- No relay-position records are present in this dataset.

## Engineering findings
1. Preserve both slot 26/27 variants. Do not deduplicate by `box_group + slot_number`; that key is not unique for this source.
2. For runtime selection, use vehicle fitment plus `applicability_condition` (or a normalized equipment-variant key). Require exactly one matching variant before presenting a single amperage.
3. Keep all records withheld while `review_state=pending_review`. Structural completeness and a declared OEM source do not equal human approval.
4. Do not infer relay positions or wiring diagrams from this owner's manual. The dataset itself explicitly states those tables/diagrams are not provided by the cited source.
5. The declared USA market and owner-manual scope must remain visible; do not generalize these records to other markets, years, trims or equipment without corroborating sources.

## Confidence and limitations
- Structural findings above: high confidence, based on parsing and checking the complete repository JSON.
- Technical correctness of each fuse assignment/amperage: not independently revalidated against the rendered OEM manual pages in this run; remains pending human review.
- No data values were changed. No records were approved or published.
- No application, API, database migration, Android build, CI run or deployment was executed.

## Suggested acceptance tests
- Reject a request to resolve slot 26/27 when headlamp equipment is unknown or ambiguous.
- Return exactly one applicable record when equipment is explicitly HID or halogen and vehicle scope matches.
- Keep all 52 records hidden from publishable catalog queries until evidence links and human approval are present.
- Verify that the same slot number can coexist when applicability conditions are mutually exclusive.
