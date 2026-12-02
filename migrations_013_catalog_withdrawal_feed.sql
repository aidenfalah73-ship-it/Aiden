-- AIDEN Migration 013: audited source withdrawal + authenticated client feed.
-- Apply once, after migrations_012_prevent_ecu_reassignment.sql (and auth migration 007).
PRAGMA foreign_keys = ON;

ALTER TABLE source_documents
    ADD COLUMN source_state TEXT NOT NULL DEFAULT 'active'
    CHECK (source_state IN ('active','withdrawn'));
ALTER TABLE source_documents ADD COLUMN withdrawn_at INTEGER;
ALTER TABLE source_documents ADD COLUMN withdrawn_by INTEGER REFERENCES app_users(user_id) ON DELETE RESTRICT;
ALTER TABLE source_documents ADD COLUMN withdrawal_reason TEXT;

CREATE TABLE catalog_withdrawal_events (
    cursor          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id        TEXT NOT NULL UNIQUE,
    source_id       INTEGER NOT NULL UNIQUE REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    reason          TEXT NOT NULL CHECK (length(trim(reason)) BETWEEN 8 AND 1000),
    actor_user_id   INTEGER NOT NULL REFERENCES app_users(user_id) ON DELETE RESTRICT,
    created_at      INTEGER NOT NULL
);
CREATE INDEX idx_catalog_withdrawal_events_source
    ON catalog_withdrawal_events(source_id);

-- The event log is append-only: cursors must never be rewritten or reused.
CREATE TRIGGER trg_catalog_withdrawal_events_no_update
BEFORE UPDATE ON catalog_withdrawal_events
BEGIN
    SELECT RAISE(ABORT, 'catalog_withdrawal_events_are_append_only');
END;
CREATE TRIGGER trg_catalog_withdrawal_events_no_delete
BEFORE DELETE ON catalog_withdrawal_events
BEGIN
    SELECT RAISE(ABORT, 'catalog_withdrawal_events_are_append_only');
END;
CREATE TRIGGER trg_source_documents_no_reactivation
BEFORE UPDATE OF source_state ON source_documents
WHEN OLD.source_state='withdrawn' AND NEW.source_state<>'withdrawn'
BEGIN
    SELECT RAISE(ABORT, 'withdrawn_sources_cannot_be_reactivated');
END;

-- Rebuild consumer views so a withdrawn source cannot continue publishing data.
DROP VIEW IF EXISTS v_published_connector_pinouts;
DROP VIEW IF EXISTS v_published_component_tests;
DROP VIEW IF EXISTS v_published_component_fitments;
DROP VIEW IF EXISTS v_published_relay_positions;
DROP VIEW IF EXISTS v_published_fuse_positions;
DROP VIEW IF EXISTS v_published_dtc_fitments;
DROP VIEW IF EXISTS v_published_dtc;

CREATE VIEW v_published_dtc AS
SELECT d.dtc_id, d.code, d.code_scope, d.system_name, d.title,
       d.interpretation, d.note, d.confidence, d.source_id
FROM dtc_catalog d
JOIN source_documents s ON s.source_id=d.source_id AND s.source_state='active'
WHERE d.review_state='approved';

CREATE VIEW v_published_dtc_fitments AS
SELECT f.dtc_fitment_id, f.dtc_id, f.configuration_id, f.ecu_id,
       f.symptoms_note, f.enable_conditions, f.confidence, f.source_id
FROM dtc_fitments f
JOIN v_published_dtc d ON d.dtc_id=f.dtc_id
JOIN source_documents fs ON fs.source_id=f.source_id AND fs.source_state='active'
JOIN vehicle_configurations v ON v.configuration_id=f.configuration_id AND v.record_state='approved'
WHERE f.review_state='approved'
  AND (f.ecu_id IS NULL OR EXISTS (
      SELECT 1 FROM ecu_modules e JOIN source_documents es ON es.source_id=e.source_id AND es.source_state='active'
      WHERE e.ecu_id=f.ecu_id AND e.review_state='approved'
  ))
  AND (v.source_id IS NULL OR EXISTS (
      SELECT 1 FROM source_documents vs WHERE vs.source_id=v.source_id AND vs.source_state='active'
  ));

CREATE VIEW v_published_fuse_positions AS
SELECT b.configuration_id, b.fuse_box_id, b.box_name, b.location_type,
       p.fuse_position_id, p.slot_label, p.fuse_number, p.amperage_a,
       p.fuse_type, p.circuit_name, p.function_text, p.physical_note,
       p.confidence, p.source_id
FROM fuse_positions p
JOIN source_documents ps ON ps.source_id=p.source_id AND ps.source_state='active'
JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id AND b.review_state='approved'
JOIN source_documents bs ON bs.source_id=b.source_id AND bs.source_state='active'
JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id AND v.record_state='approved'
WHERE p.review_state='approved'
  AND (v.source_id IS NULL OR EXISTS (
      SELECT 1 FROM source_documents vs WHERE vs.source_id=v.source_id AND vs.source_state='active'
  ));

CREATE VIEW v_published_relay_positions AS
SELECT b.configuration_id, b.fuse_box_id, b.box_name, b.location_type,
       r.relay_position_id, r.position_label, r.relay_number, r.relay_function,
       r.physical_note, r.confidence, r.source_id
FROM relay_positions r
JOIN source_documents rs ON rs.source_id=r.source_id AND rs.source_state='active'
JOIN fuse_boxes b ON b.fuse_box_id=r.fuse_box_id AND b.review_state='approved'
JOIN source_documents bs ON bs.source_id=b.source_id AND bs.source_state='active'
JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id AND v.record_state='approved'
WHERE r.review_state='approved'
  AND (v.source_id IS NULL OR EXISTS (
      SELECT 1 FROM source_documents vs WHERE vs.source_id=v.source_id AND vs.source_state='active'
  ));

CREATE VIEW v_published_component_fitments AS
SELECT cf.component_fitment_id, cf.component_id, cf.configuration_id, cf.ecu_id,
       cf.location_description, cf.access_note, cf.image_asset_ref,
       cf.confidence, cf.source_id
FROM component_fitments cf
JOIN source_documents cfs ON cfs.source_id=cf.source_id AND cfs.source_state='active'
JOIN vehicle_configurations v ON v.configuration_id=cf.configuration_id AND v.record_state='approved'
WHERE cf.review_state='approved'
  AND (cf.ecu_id IS NULL OR EXISTS (
      SELECT 1 FROM ecu_modules e JOIN source_documents es ON es.source_id=e.source_id AND es.source_state='active'
      WHERE e.ecu_id=cf.ecu_id AND e.review_state='approved'
  ))
  AND (v.source_id IS NULL OR EXISTS (
      SELECT 1 FROM source_documents vs WHERE vs.source_id=v.source_id AND vs.source_state='active'
  ));

CREATE VIEW v_published_component_tests AS
SELECT t.component_test_id, t.component_fitment_id, t.test_name, t.required_tools,
       t.test_conditions, t.procedure_text, t.expected_value, t.unit,
       t.pass_fail_criteria, t.safety_note, t.confidence, t.source_id
FROM component_tests t
JOIN source_documents ts ON ts.source_id=t.source_id AND ts.source_state='active'
JOIN v_published_component_fitments cf ON cf.component_fitment_id=t.component_fitment_id
WHERE t.review_state='approved';

CREATE VIEW v_published_connector_pinouts AS
SELECT p.pinout_id, p.diagram_id, p.connector_ref, p.pin_label,
       p.terminal_function, p.wire_color, p.wire_gauge, p.circuit_name,
       p.confidence, p.source_id
FROM connector_pinouts p
JOIN source_documents ps ON ps.source_id=p.source_id AND ps.source_state='active'
JOIN wiring_diagrams d ON d.diagram_id=p.diagram_id AND d.review_state='approved'
JOIN source_documents ds ON ds.source_id=d.source_id AND ds.source_state='active'
JOIN vehicle_configurations v ON v.configuration_id=d.configuration_id AND v.record_state='approved'
WHERE p.review_state='approved'
  AND (d.ecu_id IS NULL OR EXISTS (
      SELECT 1 FROM ecu_modules e JOIN source_documents es ON es.source_id=e.source_id AND es.source_state='active'
      WHERE e.ecu_id=d.ecu_id AND e.review_state='approved'
  ))
  AND (v.source_id IS NULL OR EXISTS (
      SELECT 1 FROM source_documents vs WHERE vs.source_id=v.source_id AND vs.source_state='active'
  ));

INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (13, 'Audited source withdrawal and authenticated catalog withdrawal feed');
