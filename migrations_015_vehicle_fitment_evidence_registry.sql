-- AIDEN v0.78: auditable evidence registry for exact vehicle applicability.
-- Records are created pending; this migration never approves or publishes evidence.
CREATE TABLE IF NOT EXISTS vehicle_fitment_evidence (
    evidence_id INTEGER PRIMARY KEY,
    make_name TEXT NOT NULL CHECK(length(trim(make_name)) BETWEEN 1 AND 80),
    model_name TEXT NOT NULL CHECK(length(trim(model_name)) BETWEEN 1 AND 80),
    model_year INTEGER NOT NULL CHECK(model_year BETWEEN 1950 AND 2100),
    engine_code TEXT NOT NULL CHECK(length(trim(engine_code)) BETWEEN 1 AND 80),
    market_code TEXT NOT NULL CHECK(length(trim(market_code)) BETWEEN 1 AND 20),
    chassis_code TEXT NOT NULL CHECK(length(trim(chassis_code)) BETWEEN 1 AND 40),
    diagram_ref TEXT NOT NULL CHECK(length(trim(diagram_ref)) BETWEEN 1 AND 160),
    diagram_revision TEXT NOT NULL CHECK(length(trim(diagram_revision)) BETWEEN 1 AND 80),
    source_id INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    source_page_ref TEXT NOT NULL CHECK(length(trim(source_page_ref)) BETWEEN 1 AND 120),
    evidence_summary TEXT NOT NULL CHECK(length(trim(evidence_summary)) BETWEEN 12 AND 1200),
    review_state TEXT NOT NULL DEFAULT 'pending_review'
        CHECK(review_state IN ('pending_review','approved','rejected','withdrawn')),
    submitted_by INTEGER NOT NULL,
    reviewed_by INTEGER,
    reviewed_at INTEGER,
    review_reason TEXT,
    created_at INTEGER NOT NULL,
    UNIQUE(make_name,model_name,model_year,engine_code,market_code,chassis_code,diagram_ref,diagram_revision,source_id,source_page_ref),
    CHECK((review_state='pending_review' AND reviewed_by IS NULL AND reviewed_at IS NULL)
       OR review_state<>'pending_review')
);
CREATE INDEX IF NOT EXISTS idx_fitment_evidence_scope
ON vehicle_fitment_evidence(make_name,model_name,model_year,engine_code,market_code,chassis_code,review_state);
CREATE INDEX IF NOT EXISTS idx_fitment_evidence_source ON vehicle_fitment_evidence(source_id,review_state);
INSERT OR IGNORE INTO schema_migrations(version,name)
VALUES(15,'Auditable vehicle fitment evidence registry; submissions remain pending');
