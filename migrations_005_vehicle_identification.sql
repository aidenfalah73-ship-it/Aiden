-- AIDEN v0.7: explicit VDS and drivetrain scope for accurate vehicle matching.
-- This migration enriches identification metadata only; it does not approve records.
PRAGMA foreign_keys = ON;

ALTER TABLE vehicle_configurations
  ADD COLUMN vds_codes_json TEXT NOT NULL DEFAULT '[]'
  CHECK (json_valid(vds_codes_json) AND json_type(vds_codes_json)='array');

ALTER TABLE vehicle_configurations
  ADD COLUMN drivetrain_code TEXT;

-- Populate only the exact VDS / drive values already recorded from Toyota T-SB-0009-23.
UPDATE vehicle_configurations
SET vds_codes_json='["BURHE"]', drivetrain_code='FWD'
WHERE model_id IN (SELECT m.model_id FROM vehicle_models m JOIN vehicle_makes mk ON mk.make_id=m.make_id WHERE lower(mk.make_name)='toyota' AND lower(m.model_name)='corolla')
  AND model_year IN (2018,2019) AND market_code='USA' AND engine_code='2ZR'
  AND vin_scope_note LIKE '%BURHE%';

UPDATE vehicle_configurations
SET vds_codes_json='["B4RBE","M4RCE","P4RCE","S4RCE","T4RCE"]', drivetrain_code='2WD'
WHERE model_id IN (SELECT m.model_id FROM vehicle_models m JOIN vehicle_makes mk ON mk.make_id=m.make_id WHERE lower(mk.make_name)='toyota' AND lower(m.model_name)='corolla')
  AND model_year=2020 AND market_code='USA' AND engine_code='M20'
  AND vin_scope_note LIKE '%B4RBE%';

CREATE INDEX IF NOT EXISTS idx_vehicle_vds_scope
  ON vehicle_configurations(model_year, market_code, drivetrain_code);

INSERT INTO schema_migrations(version,name)
SELECT 5,'vehicle_identification_vds_drivetrain'
WHERE NOT EXISTS (SELECT 1 FROM schema_migrations WHERE version=5);
