-- AIDEN schema migration 002: field-level evidence and controlled correction lifecycle
-- Apply after database_schema_v0_1.sql. SQLite 3.38+.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS technical_evidence (
    evidence_id       INTEGER PRIMARY KEY,
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    target_table      TEXT NOT NULL CHECK (target_table IN
                      ('vehicle_configurations','ecu_modules','dtc_catalog','dtc_fitments','dtc_diagnostic_steps',
                       'fuse_boxes','fuse_positions','relay_positions','component_fitments','component_tests',
                       'wiring_diagrams','connector_pinouts')),
    target_record_id  INTEGER NOT NULL,
    field_path        TEXT NOT NULL,
    locator           TEXT NOT NULL,
    excerpt            TEXT,
    content_sha256     TEXT,
    verification_state TEXT NOT NULL DEFAULT 'unverified'
                       CHECK (verification_state IN ('unverified','checked','conflict','obsolete')),
    checked_by         TEXT,
    checked_at         TEXT,
    notes              TEXT,
    created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK ((verification_state = 'checked' AND checked_by IS NOT NULL AND checked_at IS NOT NULL)
        OR verification_state <> 'checked')
);
CREATE INDEX IF NOT EXISTS idx_evidence_target
    ON technical_evidence(target_table, target_record_id, field_path);
CREATE INDEX IF NOT EXISTS idx_evidence_source ON technical_evidence(source_id);

-- A correction cannot be edited after review; a fresh proposal is required.
CREATE TRIGGER IF NOT EXISTS trg_proposal_no_edit_after_review
BEFORE UPDATE OF target_table, target_record_id, field_path, old_value_json, new_value_json,
                 source_id, reason, proposed_by
ON correction_proposals
WHEN OLD.status <> 'pending'
BEGIN
    SELECT RAISE(ABORT, 'Reviewed correction proposals are immutable; create a new proposal.');
END;

-- Approval requires reviewer identity and timestamps; approval/rejection cannot be silently reversed.
CREATE TRIGGER IF NOT EXISTS trg_proposal_valid_review_transition
BEFORE UPDATE OF status ON correction_proposals
WHEN OLD.status = 'pending' AND NEW.status IN ('approved','rejected')
 AND (NEW.reviewed_by IS NULL OR trim(NEW.reviewed_by) = '' OR NEW.reviewed_at IS NULL)
BEGIN
    SELECT RAISE(ABORT, 'A reviewer and reviewed_at timestamp are required.');
END;

CREATE TRIGGER IF NOT EXISTS trg_proposal_no_status_reopen
BEFORE UPDATE OF status ON correction_proposals
WHEN OLD.status IN ('approved','rejected','withdrawn') AND NEW.status <> OLD.status
BEGIN
    SELECT RAISE(ABORT, 'A reviewed proposal cannot be reopened or repurposed.');
END;

-- Every review decision is appended to the immutable change history.
CREATE TRIGGER IF NOT EXISTS trg_proposal_review_audit
AFTER UPDATE OF status ON correction_proposals
WHEN OLD.status = 'pending' AND NEW.status IN ('approved','rejected')
BEGIN
    INSERT INTO change_log(entity_table, entity_id, action, old_record_json, new_record_json,
                           actor_id, change_reason)
    VALUES ('correction_proposals', NEW.proposal_id,
            CASE NEW.status WHEN 'approved' THEN 'proposal_approved' ELSE 'proposal_rejected' END,
            json_object('status', OLD.status, 'old_value', OLD.old_value_json),
            json_object('status', NEW.status, 'new_value', NEW.new_value_json,
                        'source_id', NEW.source_id, 'reviewed_at', NEW.reviewed_at),
            NEW.reviewed_by, NEW.reason);
END;

CREATE TRIGGER IF NOT EXISTS trg_proposal_applied_only_after_approval
BEFORE UPDATE OF applied_at ON correction_proposals
WHEN NEW.applied_at IS NOT NULL AND NEW.status <> 'approved'
BEGIN
    SELECT RAISE(ABORT, 'Only an approved correction may be marked as applied.');
END;

INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (2, 'field-level technical evidence and controlled correction lifecycle');
