# AIDEN — Vehicle catalog coverage policy

**Status:** Proposed implementation contract  
**Applies to:** AIDEN – Auto Diagnostic & Expert Navigator  
**Does not apply to:** CarTuningApp

## 1. Catalog identity is not technical coverage

A vehicle may appear in the selector without implying that AIDEN has verified repair data for it. Keep these concepts separate:

- **Vehicle identity:** make, model, model year, market/region, generation, body, engine family/code, and (where known) transmission.
- **Technical coverage:** independently sourced DTC definitions, fuse/relay assignments, sensor specifications and tests, wiring diagrams, connector/pin data, and procedures.

The UI must show the coverage state for each technical category. Never show an empty or unverified category as if it were complete.

## 2. Required vehicle identity fields

Each vehicle-variant record should support:

- Stable internal ID.
- Make and model names, plus localized display labels.
- Model year or explicit start/end years.
- Market/region as an explicit value; use `unknown` when not established, never a fabricated region.
- Generation/platform and body style when supported by a source.
- Engine code and displacement only when verified; allow unknown values.
- Transmission identifier only when verified.
- Source references, source publication/revision date when available, and retrieval date.

Do not collapse different market variants, engines, or model years into one record merely because their display names match.

## 3. Coverage states

Use a controlled state per vehicle and technical category:

- `verified`: evidence directly supports the displayed data.
- `partial`: some records are supported; show the covered subset and its limits.
- `unverified`: candidate identity only; no technical claim may be presented.
- `not_available`: no source/data currently available.
- `conflict`: credible sources disagree; suppress a single definitive value and flag review.

Every technical record must carry one or more source references. A source reference should include publisher, document/title, URL or document identifier, applicable market/year/engine, page/section when available, and access date. Preserve conflicting evidence rather than silently choosing one value.

## 4. Offline-first behavior

- Package the published catalog and approved technical records in the local database.
- Vehicle selection, local search, and searches over downloaded DTC/fuse/relay/sensor records must work in airplane mode.
- Network refresh is optional and must not block local results.
- A server error (including HTTP 502) must never prevent a local lookup. Show a distinct offline/local result state and a separate sync/AI error.
- AI-generated explanations must not be stored or displayed as verified vehicle facts unless they are reviewed and attached to evidence.

## 5. External catalog source limitations

NHTSA vPIC may be used as one source for standardized manufacturer/make/model identity and VIN decoding, not as the sole global catalog. NHTSA states that vPIC data represents vehicles intended for sale or import into the United States and that non-US-market vehicles can return limited results. Its stated VIN-decoding scope is model years 1981 onward. Therefore:

- Do not treat a missing vPIC result as proof that a vehicle does not exist.
- Do not claim complete coverage of older, Iraqi-market, Chinese-market, or other non-US variants from vPIC alone.
- Add regional/OEM sources with traceable provenance before marking those variants verified.

Reference: https://vpic.nhtsa.dot.gov/api/  
Reference: https://vpic.nhtsa.dot.gov/About

## 6. Acceptance checks

1. A known catalog entry can be selected without a network connection.
2. A vehicle with identity-only data is visibly marked as having no verified technical coverage.
3. A locally packaged DTC can be found in airplane mode.
4. An unavailable local DTC returns a clear “not in local database” result, not a server dependency or invented explanation.
5. A server timeout/502 leaves local catalog and lookup functions usable.
6. Every displayed technical value can be traced to its source reference.
7. Tests include older vehicles, a non-US market variant, and Chinese makes; test fixtures must be sourced, not invented.

## 7. Release gate

Do not describe the catalog as “all cars supported” until coverage is measured and published by make, model, year, market, engine, and technical category. Prefer transparent coverage counts and gaps over an unsubstantiated completeness claim.
