-- AIDEN v0.1 - normalized automotive reference schema
-- SQLite 3.38+ recommended. No vehicle-specific technical facts are seeded here.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version       INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    applied_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS source_documents (
    source_id       INTEGER PRIMARY KEY,
    title           TEXT NOT NULL,
    publisher       TEXT NOT NULL,
    document_number TEXT,
    revision        TEXT,
    source_type     TEXT NOT NULL CHECK (source_type IN
                    ('oem_manual','oem_wiring','oem_bulletin','standard','regulator','supplier','other')),
    url             TEXT,
    publication_date TEXT,
    accessed_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    license_note    TEXT,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS vehicle_makes (
    make_id       INTEGER PRIMARY KEY,
    make_name     TEXT NOT NULL COLLATE NOCASE UNIQUE,
    aliases_json  TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(aliases_json))
);

CREATE TABLE IF NOT EXISTS vehicle_models (
    model_id       INTEGER PRIMARY KEY,
    make_id        INTEGER NOT NULL REFERENCES vehicle_makes(make_id) ON DELETE RESTRICT,
    model_name     TEXT NOT NULL COLLATE NOCASE,
    platform_code  TEXT,
    aliases_json   TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(aliases_json)),
    UNIQUE(make_id, model_name, platform_code)
);

-- A configuration is deliberately more specific than make/model/year.
CREATE TABLE IF NOT EXISTS vehicle_configurations (
    configuration_id       INTEGER PRIMARY KEY,
    model_id                INTEGER NOT NULL REFERENCES vehicle_models(model_id) ON DELETE RESTRICT,
    model_year              INTEGER NOT NULL CHECK (model_year BETWEEN 1886 AND 2100),
    market_code             TEXT NOT NULL,
    trim_name               TEXT,
    engine_code             TEXT NOT NULL,
    engine_family           TEXT,
    engine_displacement_cc  INTEGER CHECK (engine_displacement_cc IS NULL OR engine_displacement_cc > 0),
    fuel_type               TEXT,
    transmission_code       TEXT,
    production_start        TEXT,
    production_end          TEXT,
    vin_scope_note          TEXT,
    identification_notes    TEXT,
    record_state            TEXT NOT NULL DEFAULT 'draft' CHECK (record_state IN ('draft','pending_review','approved','rejected')),
    source_id               INTEGER REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    created_at              TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at              TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_vehicle_config_lookup
    ON vehicle_configurations(model_id, model_year, market_code, engine_code);

CREATE TABLE IF NOT EXISTS ecu_modules (
    ecu_id             INTEGER PRIMARY KEY,
    configuration_id   INTEGER NOT NULL REFERENCES vehicle_configurations(configuration_id) ON DELETE RESTRICT,
    system_name        TEXT NOT NULL,
    module_name        TEXT NOT NULL,
    manufacturer       TEXT,
    part_number        TEXT,
    hardware_number    TEXT,
    software_number    TEXT,
    notes              TEXT,
    confidence         TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state       TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id          INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_ecu_configuration ON ecu_modules(configuration_id, system_name);

CREATE TABLE IF NOT EXISTS dtc_catalog (
    dtc_id          INTEGER PRIMARY KEY,
    code            TEXT NOT NULL COLLATE NOCASE,
    code_scope      TEXT NOT NULL CHECK (code_scope IN ('generic','manufacturer_specific')),
    system_name     TEXT,
    title           TEXT NOT NULL,
    interpretation  TEXT NOT NULL,
    note            TEXT,
    confidence      TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state    TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id       INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    UNIQUE(code, code_scope, system_name)
);
CREATE INDEX IF NOT EXISTS idx_dtc_code ON dtc_catalog(code);

-- Applicability is separate from the code definition: a code description alone
-- must not imply that every ECU/configuration uses it identically.
CREATE TABLE IF NOT EXISTS dtc_fitments (
    dtc_fitment_id    INTEGER PRIMARY KEY,
    dtc_id            INTEGER NOT NULL REFERENCES dtc_catalog(dtc_id) ON DELETE RESTRICT,
    configuration_id  INTEGER NOT NULL REFERENCES vehicle_configurations(configuration_id) ON DELETE RESTRICT,
    ecu_id            INTEGER REFERENCES ecu_modules(ecu_id) ON DELETE RESTRICT,
    symptoms_note     TEXT,
    enable_conditions TEXT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_dtc_fitment_vehicle ON dtc_fitments(configuration_id, ecu_id);

CREATE TABLE IF NOT EXISTS dtc_diagnostic_steps (
    step_id          INTEGER PRIMARY KEY,
    dtc_fitment_id   INTEGER NOT NULL REFERENCES dtc_fitments(dtc_fitment_id) ON DELETE RESTRICT,
    step_order       INTEGER NOT NULL CHECK (step_order > 0),
    procedure_text   TEXT NOT NULL,
    expected_result  TEXT,
    interpretation   TEXT,
    confidence       TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state     TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id        INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    UNIQUE(dtc_fitment_id, step_order)
);

CREATE TABLE IF NOT EXISTS fuse_boxes (
    fuse_box_id       INTEGER PRIMARY KEY,
    configuration_id  INTEGER NOT NULL REFERENCES vehicle_configurations(configuration_id) ON DELETE RESTRICT,
    box_name          TEXT NOT NULL,
    location_type     TEXT NOT NULL CHECK (location_type IN ('interior','engine_bay','rear','trunk','other')),
    location_detail   TEXT,
    cover_label       TEXT,
    diagram_asset_ref TEXT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_fuse_boxes_vehicle ON fuse_boxes(configuration_id, location_type);

CREATE TABLE IF NOT EXISTS fuse_positions (
    fuse_position_id  INTEGER PRIMARY KEY,
    fuse_box_id       INTEGER NOT NULL REFERENCES fuse_boxes(fuse_box_id) ON DELETE RESTRICT,
    slot_label        TEXT NOT NULL,
    fuse_number       TEXT,
    amperage_a        REAL CHECK (amperage_a IS NULL OR amperage_a > 0),
    fuse_type         TEXT,
    circuit_name      TEXT,
    function_text     TEXT NOT NULL,
    physical_note     TEXT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    UNIQUE(fuse_box_id, slot_label)
);
CREATE INDEX IF NOT EXISTS idx_fuse_position_box ON fuse_positions(fuse_box_id, slot_label);

CREATE TABLE IF NOT EXISTS relay_positions (
    relay_position_id INTEGER PRIMARY KEY,
    fuse_box_id       INTEGER NOT NULL REFERENCES fuse_boxes(fuse_box_id) ON DELETE RESTRICT,
    position_label    TEXT NOT NULL,
    relay_number      TEXT,
    relay_function    TEXT NOT NULL,
    physical_note     TEXT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    UNIQUE(fuse_box_id, position_label)
);

CREATE TABLE IF NOT EXISTS component_catalog (
    component_id    INTEGER PRIMARY KEY,
    component_name  TEXT NOT NULL COLLATE NOCASE,
    component_type  TEXT NOT NULL CHECK (component_type IN ('sensor','actuator','switch','module','other')),
    general_note    TEXT,
    UNIQUE(component_name, component_type)
);

CREATE TABLE IF NOT EXISTS component_fitments (
    component_fitment_id INTEGER PRIMARY KEY,
    component_id         INTEGER NOT NULL REFERENCES component_catalog(component_id) ON DELETE RESTRICT,
    configuration_id    INTEGER NOT NULL REFERENCES vehicle_configurations(configuration_id) ON DELETE RESTRICT,
    ecu_id               INTEGER REFERENCES ecu_modules(ecu_id) ON DELETE RESTRICT,
    location_description TEXT NOT NULL,
    access_note          TEXT,
    image_asset_ref      TEXT,
    confidence           TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state         TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id            INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_component_fitment_vehicle ON component_fitments(configuration_id, component_id);

CREATE TABLE IF NOT EXISTS component_tests (
    component_test_id INTEGER PRIMARY KEY,
    component_fitment_id INTEGER NOT NULL REFERENCES component_fitments(component_fitment_id) ON DELETE RESTRICT,
    test_name          TEXT NOT NULL,
    required_tools     TEXT,
    test_conditions    TEXT,
    procedure_text     TEXT NOT NULL,
    expected_value     TEXT,
    unit               TEXT,
    pass_fail_criteria TEXT,
    safety_note        TEXT,
    confidence         TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state       TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id          INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS wiring_diagrams (
    diagram_id        INTEGER PRIMARY KEY,
    configuration_id INTEGER NOT NULL REFERENCES vehicle_configurations(configuration_id) ON DELETE RESTRICT,
    ecu_id             INTEGER REFERENCES ecu_modules(ecu_id) ON DELETE RESTRICT,
    system_name        TEXT NOT NULL,
    diagram_title      TEXT NOT NULL,
    document_page      TEXT,
    asset_ref          TEXT,
    revision_label     TEXT,
    confidence         TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state       TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id          INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT
);

-- Pin assignments are sensitive technical data and are only exposed by the
-- published view after explicit review_state='approved'.
CREATE TABLE IF NOT EXISTS connector_pinouts (
    pinout_id         INTEGER PRIMARY KEY,
    diagram_id        INTEGER NOT NULL REFERENCES wiring_diagrams(diagram_id) ON DELETE RESTRICT,
    connector_ref     TEXT NOT NULL,
    pin_label         TEXT NOT NULL,
    terminal_function TEXT NOT NULL,
    wire_color        TEXT,
    wire_gauge        TEXT,
    circuit_name      TEXT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    UNIQUE(diagram_id, connector_ref, pin_label)
);

-- Proposed corrections never directly mutate technical tables.
CREATE TABLE IF NOT EXISTS correction_proposals (
    proposal_id       INTEGER PRIMARY KEY,
    target_table      TEXT NOT NULL CHECK (target_table IN
                      ('vehicle_configurations','ecu_modules','dtc_catalog','dtc_fitments','dtc_diagnostic_steps',
                       'fuse_boxes','fuse_positions','relay_positions','component_fitments','component_tests',
                       'wiring_diagrams','connector_pinouts')),
    target_record_id  INTEGER NOT NULL,
    field_path        TEXT NOT NULL,
    old_value_json    TEXT NOT NULL CHECK (json_valid(old_value_json)),
    new_value_json    TEXT NOT NULL CHECK (json_valid(new_value_json)),
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    reason            TEXT NOT NULL,
    proposed_by       TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','withdrawn')),
    reviewed_by       TEXT,
    reviewed_at       TEXT,
    applied_at        TEXT,
    created_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK ((status = 'pending' AND reviewed_by IS NULL AND reviewed_at IS NULL AND applied_at IS NULL)
        OR status <> 'pending')
);

CREATE TABLE IF NOT EXISTS change_log (
    change_id       INTEGER PRIMARY KEY,
    entity_table    TEXT NOT NULL,
    entity_id       INTEGER NOT NULL,
    action          TEXT NOT NULL CHECK (action IN ('insert','update','retire','publish','proposal_approved','proposal_rejected')),
    old_record_json TEXT CHECK (old_record_json IS NULL OR json_valid(old_record_json)),
    new_record_json TEXT CHECK (new_record_json IS NULL OR json_valid(new_record_json)),
    actor_id        TEXT NOT NULL,
    change_reason   TEXT,
    changed_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_change_log_entity ON change_log(entity_table, entity_id, changed_at);

CREATE TABLE IF NOT EXISTS dataset_releases (
    release_id      INTEGER PRIMARY KEY,
    version_label   TEXT NOT NULL UNIQUE,
    release_notes   TEXT NOT NULL,
    released_by     TEXT NOT NULL,
    released_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Consumer-facing views intentionally exclude unreviewed records.
CREATE VIEW IF NOT EXISTS v_published_dtc AS
SELECT dtc_id, code, code_scope, system_name, title, interpretation, note, confidence, source_id
FROM dtc_catalog WHERE review_state = 'approved';

CREATE VIEW IF NOT EXISTS v_published_dtc_fitments AS
SELECT f.dtc_fitment_id, f.dtc_id, f.configuration_id, f.ecu_id,
       f.symptoms_note, f.enable_conditions, f.confidence, f.source_id
FROM dtc_fitments f
JOIN dtc_catalog d ON d.dtc_id = f.dtc_id AND d.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = f.configuration_id AND v.record_state = 'approved'
WHERE f.review_state = 'approved';

CREATE VIEW IF NOT EXISTS v_published_fuse_positions AS
SELECT b.configuration_id, b.fuse_box_id, b.box_name, b.location_type,
       p.fuse_position_id, p.slot_label, p.fuse_number, p.amperage_a,
       p.fuse_type, p.circuit_name, p.function_text, p.physical_note,
       p.confidence, p.source_id
FROM fuse_positions p
JOIN fuse_boxes b ON b.fuse_box_id = p.fuse_box_id AND b.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = b.configuration_id AND v.record_state = 'approved'
WHERE p.review_state = 'approved';

CREATE VIEW IF NOT EXISTS v_published_relay_positions AS
SELECT b.configuration_id, b.fuse_box_id, b.box_name, b.location_type,
       r.relay_position_id, r.position_label, r.relay_number, r.relay_function,
       r.physical_note, r.confidence, r.source_id
FROM relay_positions r
JOIN fuse_boxes b ON b.fuse_box_id = r.fuse_box_id AND b.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = b.configuration_id AND v.record_state = 'approved'
WHERE r.review_state = 'approved';

CREATE VIEW IF NOT EXISTS v_published_component_fitments AS
SELECT cf.component_fitment_id, cf.component_id, cf.configuration_id, cf.ecu_id,
       cf.location_description, cf.access_note, cf.image_asset_ref,
       cf.confidence, cf.source_id
FROM component_fitments cf
JOIN vehicle_configurations v ON v.configuration_id = cf.configuration_id AND v.record_state = 'approved'
WHERE cf.review_state = 'approved';

CREATE VIEW IF NOT EXISTS v_published_component_tests AS
SELECT t.component_test_id, t.component_fitment_id, t.test_name, t.required_tools,
       t.test_conditions, t.procedure_text, t.expected_value, t.unit,
       t.pass_fail_criteria, t.safety_note, t.confidence, t.source_id
FROM component_tests t
JOIN component_fitments cf ON cf.component_fitment_id = t.component_fitment_id AND cf.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = cf.configuration_id AND v.record_state = 'approved'
WHERE t.review_state = 'approved';

CREATE VIEW IF NOT EXISTS v_published_connector_pinouts AS
SELECT p.pinout_id, p.diagram_id, p.connector_ref, p.pin_label,
       p.terminal_function, p.wire_color, p.wire_gauge, p.circuit_name,
       p.confidence, p.source_id
FROM connector_pinouts p
JOIN wiring_diagrams d ON d.diagram_id = p.diagram_id AND d.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = d.configuration_id AND v.record_state = 'approved'
WHERE p.review_state = 'approved';

INSERT OR IGNORE INTO schema_migrations(version, name) VALUES (1, 'initial normalized AIDEN reference schema');
