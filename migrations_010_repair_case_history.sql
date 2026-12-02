-- AIDEN Migration 010: repair case history and post-repair verification.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS repair_cases (
    case_id TEXT PRIMARY KEY,
    vehicle_config_id INTEGER,
    vehicle_identity_json TEXT NOT NULL,
    reported_symptoms TEXT NOT NULL,
    odometer_km INTEGER CHECK (odometer_km IS NULL OR odometer_km >= 0),
    case_status TEXT NOT NULL DEFAULT 'open'
      CHECK (case_status IN ('open','in_repair','verification_pending','closed','cancelled')),
    created_by INTEGER,
    approved_by INTEGER,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    closed_at INTEGER,
    CHECK (json_valid(vehicle_identity_json)),
    CHECK ((case_status = 'closed' AND closed_at IS NOT NULL AND approved_by IS NOT NULL)
        OR case_status <> 'closed')
);

CREATE TABLE IF NOT EXISTS case_dtc_observations (
    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES repair_cases(case_id) ON DELETE CASCADE,
    dtc_code TEXT NOT NULL,
    control_module TEXT,
    status TEXT NOT NULL DEFAULT 'current'
      CHECK (status IN ('current','pending','history','permanent','unknown')),
    scan_tool TEXT,
    observed_at INTEGER NOT NULL,
    evidence_ref TEXT
);
CREATE INDEX IF NOT EXISTS idx_case_dtc_case ON case_dtc_observations(case_id, observed_at);

CREATE TABLE IF NOT EXISTS diagnostic_measurements (
    measurement_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES repair_cases(case_id) ON DELETE CASCADE,
    measurement_name TEXT NOT NULL,
    measured_value TEXT NOT NULL,
    unit TEXT,
    test_conditions TEXT NOT NULL DEFAULT '{}',
    tool_name TEXT,
    measured_at INTEGER NOT NULL,
    procedure_ref TEXT,
    CHECK (json_valid(test_conditions))
);
CREATE INDEX IF NOT EXISTS idx_case_measurements ON diagnostic_measurements(case_id, measured_at);

CREATE TABLE IF NOT EXISTS repair_actions (
    action_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES repair_cases(case_id) ON DELETE CASCADE,
    action_type TEXT NOT NULL,
    description TEXT NOT NULL,
    parts_json TEXT NOT NULL DEFAULT '[]',
    performed_by INTEGER,
    performed_at INTEGER NOT NULL,
    outcome_note TEXT,
    evidence_ref TEXT,
    CHECK (json_valid(parts_json))
);
CREATE INDEX IF NOT EXISTS idx_case_actions ON repair_actions(case_id, performed_at);

CREATE TABLE IF NOT EXISTS repair_verifications (
    verification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES repair_cases(case_id) ON DELETE CASCADE,
    verification_type TEXT NOT NULL
      CHECK (verification_type IN ('post_repair_scan','measurement','road_test','visual_check','other')),
    result TEXT NOT NULL CHECK (result IN ('passed','failed','inconclusive')),
    details TEXT NOT NULL,
    verified_by INTEGER,
    verified_at INTEGER NOT NULL,
    evidence_ref TEXT
);
CREATE INDEX IF NOT EXISTS idx_case_verification ON repair_verifications(case_id, verified_at);

CREATE TRIGGER IF NOT EXISTS trg_repair_case_close_requires_pass
BEFORE UPDATE OF case_status ON repair_cases
WHEN NEW.case_status = 'closed'
BEGIN
  SELECT CASE WHEN NOT EXISTS (
    SELECT 1 FROM repair_verifications v
    WHERE v.case_id = NEW.case_id AND v.result = 'passed'
  ) THEN RAISE(ABORT, 'case_close_requires_passed_verification') END;
END;

CREATE TRIGGER IF NOT EXISTS trg_repair_case_close_requires_action
BEFORE UPDATE OF case_status ON repair_cases
WHEN NEW.case_status = 'closed'
BEGIN
  SELECT CASE WHEN NOT EXISTS (
    SELECT 1 FROM repair_actions a WHERE a.case_id = NEW.case_id
  ) THEN RAISE(ABORT, 'case_close_requires_repair_action') END;
END;

CREATE VIEW IF NOT EXISTS v_repair_case_summary AS
SELECT c.case_id, c.vehicle_identity_json, c.reported_symptoms, c.case_status,
       c.created_at, c.updated_at, c.closed_at,
       (SELECT COUNT(*) FROM case_dtc_observations d WHERE d.case_id=c.case_id) AS dtc_count,
       (SELECT COUNT(*) FROM diagnostic_measurements m WHERE m.case_id=c.case_id) AS measurement_count,
       (SELECT COUNT(*) FROM repair_actions a WHERE a.case_id=c.case_id) AS action_count,
       (SELECT COUNT(*) FROM repair_verifications v WHERE v.case_id=c.case_id) AS verification_count
FROM repair_cases c;

INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (10, 'repair case history and post-repair verification');
