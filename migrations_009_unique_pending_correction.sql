-- AIDEN Migration 009: enforce one pending correction per technical field.
-- The partial unique index closes the race between concurrent proposal submissions.
PRAGMA foreign_keys = ON;
CREATE UNIQUE INDEX IF NOT EXISTS uq_correction_proposals_one_pending_field
    ON correction_proposals(target_table, target_record_id, field_path)
    WHERE status = 'pending';
INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (9, 'one pending correction proposal per technical field');
