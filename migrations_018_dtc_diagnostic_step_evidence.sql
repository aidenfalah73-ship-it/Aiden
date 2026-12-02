-- AIDEN v0.85: extend immutable technical-evidence links to individual DTC diagnostic steps.
-- Existing links are copied verbatim; no technical data or review decisions are changed.
PRAGMA foreign_keys = OFF;

DROP VIEW IF EXISTS eligible_technical_evidence_links;
DROP TRIGGER IF EXISTS trg_technical_evidence_link_requires_approved;
DROP TRIGGER IF EXISTS trg_technical_evidence_link_no_update;
DROP TRIGGER IF EXISTS trg_technical_evidence_link_no_delete;
DROP INDEX IF EXISTS idx_technical_evidence_links_record;
DROP INDEX IF EXISTS idx_technical_evidence_links_evidence;

ALTER TABLE technical_evidence_links RENAME TO technical_evidence_links_v017;

CREATE TABLE technical_evidence_links (
 link_id INTEGER PRIMARY KEY,
 technical_record_type TEXT NOT NULL CHECK(technical_record_type IN (
   'dtc_catalog','dtc_fitments','dtc_diagnostic_steps','fuse_positions','relay_positions',
   'connector_pinouts','component_tests','component_fitments','wiring_diagrams')),
 technical_record_id INTEGER NOT NULL CHECK(technical_record_id > 0),
 evidence_id INTEGER NOT NULL REFERENCES vehicle_fitment_evidence(evidence_id) ON DELETE RESTRICT,
 source_id INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
 linked_by INTEGER NOT NULL REFERENCES app_users(user_id) ON DELETE RESTRICT,
 linked_at INTEGER NOT NULL,
 link_reason TEXT NOT NULL CHECK(length(trim(link_reason)) BETWEEN 8 AND 1000),
 UNIQUE(technical_record_type,technical_record_id,evidence_id)
);

INSERT INTO technical_evidence_links(
 link_id,technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason)
SELECT link_id,technical_record_type,technical_record_id,evidence_id,source_id,linked_by,linked_at,link_reason
FROM technical_evidence_links_v017;

DROP TABLE technical_evidence_links_v017;

CREATE INDEX idx_technical_evidence_links_record
ON technical_evidence_links(technical_record_type,technical_record_id);
CREATE INDEX idx_technical_evidence_links_evidence
ON technical_evidence_links(evidence_id);

CREATE TRIGGER trg_technical_evidence_link_requires_approved
BEFORE INSERT ON technical_evidence_links
WHEN NOT EXISTS (
 SELECT 1 FROM vehicle_fitment_evidence e JOIN source_documents s ON s.source_id=e.source_id
 WHERE e.evidence_id=NEW.evidence_id AND e.review_state='approved'
   AND s.source_state='active' AND e.source_id=NEW.source_id
)
BEGIN SELECT RAISE(ABORT,'technical_link_requires_approved_evidence_and_matching_active_source'); END;

CREATE TRIGGER trg_technical_evidence_link_no_update
BEFORE UPDATE ON technical_evidence_links
BEGIN SELECT RAISE(ABORT,'technical_evidence_links_are_immutable'); END;

CREATE TRIGGER trg_technical_evidence_link_no_delete
BEFORE DELETE ON technical_evidence_links
BEGIN SELECT RAISE(ABORT,'technical_evidence_links_are_immutable'); END;

CREATE VIEW eligible_technical_evidence_links AS
SELECT l.link_id,l.technical_record_type,l.technical_record_id,l.evidence_id,l.source_id,l.linked_by,l.linked_at,l.link_reason
FROM technical_evidence_links l
JOIN vehicle_fitment_evidence e ON e.evidence_id=l.evidence_id
JOIN source_documents s ON s.source_id=l.source_id
LEFT JOIN vehicle_fitment_evidence_withdrawals w ON w.evidence_id=e.evidence_id
WHERE e.review_state='approved' AND s.source_state='active' AND e.source_id=l.source_id AND w.evidence_id IS NULL;

INSERT OR IGNORE INTO schema_migrations(version,name)
VALUES(18,'Extend immutable technical evidence links to individual DTC diagnostic steps');

PRAGMA foreign_keys = ON;
