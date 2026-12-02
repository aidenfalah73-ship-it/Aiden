-- AIDEN v0.79: immutable withdrawal metadata for previously approved fitment evidence.
-- This migration does not approve, publish, or alter any technical vehicle values.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS vehicle_fitment_evidence_withdrawals (
    evidence_id INTEGER PRIMARY KEY
        REFERENCES vehicle_fitment_evidence(evidence_id) ON DELETE RESTRICT,
    withdrawn_by INTEGER NOT NULL REFERENCES app_users(user_id) ON DELETE RESTRICT,
    withdrawn_at INTEGER NOT NULL,
    withdrawal_reason TEXT NOT NULL
        CHECK(length(trim(withdrawal_reason)) BETWEEN 8 AND 1000)
);

CREATE TRIGGER IF NOT EXISTS trg_fitment_evidence_withdrawal_requires_approved
BEFORE INSERT ON vehicle_fitment_evidence_withdrawals
WHEN (SELECT review_state FROM vehicle_fitment_evidence WHERE evidence_id=NEW.evidence_id) <> 'approved'
BEGIN
    SELECT RAISE(ABORT, 'only_approved_fitment_evidence_can_be_withdrawn');
END;

CREATE TRIGGER IF NOT EXISTS trg_fitment_evidence_withdrawals_no_update
BEFORE UPDATE ON vehicle_fitment_evidence_withdrawals
BEGIN
    SELECT RAISE(ABORT, 'fitment_evidence_withdrawals_are_immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_fitment_evidence_withdrawals_no_delete
BEFORE DELETE ON vehicle_fitment_evidence_withdrawals
BEGIN
    SELECT RAISE(ABORT, 'fitment_evidence_withdrawals_are_immutable');
END;

INSERT OR IGNORE INTO schema_migrations(version,name)
VALUES(16,'Immutable withdrawal metadata for approved vehicle fitment evidence');
