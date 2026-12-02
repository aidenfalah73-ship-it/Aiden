-- AIDEN Migration 008: indexed administrator review queue for technical corrections.
-- No technical values are seeded or changed by this migration.
PRAGMA foreign_keys = ON;
CREATE INDEX IF NOT EXISTS idx_correction_proposals_status_created
    ON correction_proposals(status, created_at, proposal_id);
CREATE INDEX IF NOT EXISTS idx_correction_proposals_target
    ON correction_proposals(target_table, target_record_id, field_path);
INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (8, 'administrator correction review queue indexes');
