-- AIDEN v0.5 / Migration 003
-- Evidence-scoped OEM bulletin seed: GM 18-NA-118 (Version 2, September 2020)
-- All imported records remain pending_review. Region-to-model mapping is deliberately unresolved.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS service_bulletins (
    bulletin_id       INTEGER PRIMARY KEY,
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    bulletin_number   TEXT NOT NULL,
    title             TEXT NOT NULL,
    version_label     TEXT,
    issue_date        TEXT,
    subject           TEXT,
    notes             TEXT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    reviewed_by       TEXT,
    reviewed_at       TEXT,
    created_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_id, bulletin_number),
    CHECK ((review_state = 'approved' AND reviewed_by IS NOT NULL AND trim(reviewed_by) <> '' AND reviewed_at IS NOT NULL)
        OR review_state <> 'approved')
);

CREATE TABLE IF NOT EXISTS service_bulletin_vehicle_scopes (
    scope_id              INTEGER PRIMARY KEY,
    bulletin_id           INTEGER NOT NULL REFERENCES service_bulletins(bulletin_id) ON DELETE RESTRICT,
    configuration_id     INTEGER NOT NULL REFERENCES vehicle_configurations(configuration_id) ON DELETE RESTRICT,
    source_id             INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    raw_region_text       TEXT,
    market_mapping_state  TEXT NOT NULL CHECK (market_mapping_state IN ('explicit','unmapped','needs_confirmation')),
    scope_notes           TEXT,
    confidence            TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state          TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    reviewed_by           TEXT,
    reviewed_at           TEXT,
    UNIQUE(bulletin_id, configuration_id),
    CHECK ((review_state = 'approved' AND reviewed_by IS NOT NULL AND trim(reviewed_by) <> '' AND reviewed_at IS NOT NULL)
        OR review_state <> 'approved')
);

CREATE TABLE IF NOT EXISTS service_bulletin_dtc_links (
    link_id            INTEGER PRIMARY KEY,
    bulletin_id        INTEGER NOT NULL REFERENCES service_bulletins(bulletin_id) ON DELETE RESTRICT,
    scope_id           INTEGER NOT NULL REFERENCES service_bulletin_vehicle_scopes(scope_id) ON DELETE RESTRICT,
    dtc_id             INTEGER NOT NULL REFERENCES dtc_catalog(dtc_id) ON DELETE RESTRICT,
    source_id          INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    diagnostic_context TEXT,
    confidence         TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state       TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    reviewed_by        TEXT,
    reviewed_at        TEXT,
    UNIQUE(scope_id, dtc_id),
    CHECK ((review_state = 'approved' AND reviewed_by IS NOT NULL AND trim(reviewed_by) <> '' AND reviewed_at IS NOT NULL)
        OR review_state <> 'approved')
);

CREATE TABLE IF NOT EXISTS service_bulletin_procedures (
    procedure_id      INTEGER PRIMARY KEY,
    bulletin_id       INTEGER NOT NULL REFERENCES service_bulletins(bulletin_id) ON DELETE RESTRICT,
    step_order        INTEGER NOT NULL CHECK (step_order > 0),
    decision_branch   TEXT NOT NULL,
    procedure_text    TEXT NOT NULL,
    expected_result   TEXT,
    source_locator    TEXT NOT NULL,
    safety_note       TEXT,
    source_id         INTEGER NOT NULL REFERENCES source_documents(source_id) ON DELETE RESTRICT,
    confidence        TEXT NOT NULL CHECK (confidence IN ('high','medium','low','unknown')),
    review_state      TEXT NOT NULL DEFAULT 'draft' CHECK (review_state IN ('draft','pending_review','approved','rejected')),
    reviewed_by       TEXT,
    reviewed_at       TEXT,
    UNIQUE(bulletin_id, step_order),
    CHECK ((review_state = 'approved' AND reviewed_by IS NOT NULL AND trim(reviewed_by) <> '' AND reviewed_at IS NOT NULL)
        OR review_state <> 'approved')
);

CREATE INDEX IF NOT EXISTS idx_sbulletin_scope_config ON service_bulletin_vehicle_scopes(configuration_id, bulletin_id);
CREATE INDEX IF NOT EXISTS idx_sbulletin_dtc_scope ON service_bulletin_dtc_links(scope_id, dtc_id);
CREATE INDEX IF NOT EXISTS idx_sbulletin_proc_order ON service_bulletin_procedures(bulletin_id, step_order);

-- Approved records require a reviewer; approved technical rows are immutable.
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_approval_reviewer
BEFORE UPDATE OF review_state ON service_bulletins
WHEN OLD.review_state = 'pending_review' AND NEW.review_state = 'approved'
 AND (NEW.reviewed_by IS NULL OR trim(NEW.reviewed_by) = '' OR NEW.reviewed_at IS NULL)
BEGIN SELECT RAISE(ABORT, 'Reviewer identity and timestamp are required.'); END;
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_scope_approval_reviewer
BEFORE UPDATE OF review_state ON service_bulletin_vehicle_scopes
WHEN OLD.review_state = 'pending_review' AND NEW.review_state = 'approved'
 AND (NEW.reviewed_by IS NULL OR trim(NEW.reviewed_by) = '' OR NEW.reviewed_at IS NULL)
BEGIN SELECT RAISE(ABORT, 'Reviewer identity and timestamp are required.'); END;
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_link_approval_reviewer
BEFORE UPDATE OF review_state ON service_bulletin_dtc_links
WHEN OLD.review_state = 'pending_review' AND NEW.review_state = 'approved'
 AND (NEW.reviewed_by IS NULL OR trim(NEW.reviewed_by) = '' OR NEW.reviewed_at IS NULL)
BEGIN SELECT RAISE(ABORT, 'Reviewer identity and timestamp are required.'); END;
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_proc_approval_reviewer
BEFORE UPDATE OF review_state ON service_bulletin_procedures
WHEN OLD.review_state = 'pending_review' AND NEW.review_state = 'approved'
 AND (NEW.reviewed_by IS NULL OR trim(NEW.reviewed_by) = '' OR NEW.reviewed_at IS NULL)
BEGIN SELECT RAISE(ABORT, 'Reviewer identity and timestamp are required.'); END;

CREATE TRIGGER IF NOT EXISTS trg_sbulletin_immutable_after_approval
BEFORE UPDATE ON service_bulletins WHEN OLD.review_state = 'approved'
BEGIN SELECT RAISE(ABORT, 'Approved bulletin is immutable; create a new revision.'); END;
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_scope_immutable_after_approval
BEFORE UPDATE ON service_bulletin_vehicle_scopes WHEN OLD.review_state = 'approved'
BEGIN SELECT RAISE(ABORT, 'Approved bulletin scope is immutable; create a new revision.'); END;
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_link_immutable_after_approval
BEFORE UPDATE ON service_bulletin_dtc_links WHEN OLD.review_state = 'approved'
BEGIN SELECT RAISE(ABORT, 'Approved bulletin DTC link is immutable; create a new revision.'); END;
CREATE TRIGGER IF NOT EXISTS trg_sbulletin_proc_immutable_after_approval
BEFORE UPDATE ON service_bulletin_procedures WHEN OLD.review_state = 'approved'
BEGIN SELECT RAISE(ABORT, 'Approved procedure is immutable; create a new revision.'); END;

CREATE TRIGGER IF NOT EXISTS trg_sbulletin_publish_audit
AFTER UPDATE OF review_state ON service_bulletins
WHEN OLD.review_state = 'pending_review' AND NEW.review_state = 'approved'
BEGIN
 INSERT INTO change_log(entity_table, entity_id, action, old_record_json, new_record_json, actor_id, change_reason)
 VALUES ('service_bulletins', NEW.bulletin_id, 'publish', json_object('review_state', OLD.review_state),
         json_object('review_state', NEW.review_state, 'reviewed_at', NEW.reviewed_at), NEW.reviewed_by, 'OEM bulletin approved after review');
END;

CREATE VIEW IF NOT EXISTS v_published_service_bulletins AS
SELECT bulletin_id, bulletin_number, title, version_label, issue_date, subject, source_id
FROM service_bulletins WHERE review_state = 'approved';
CREATE VIEW IF NOT EXISTS v_published_service_bulletin_scopes AS
SELECT s.scope_id, s.bulletin_id, s.configuration_id, s.raw_region_text, s.market_mapping_state,
       s.scope_notes, s.confidence, s.source_id
FROM service_bulletin_vehicle_scopes s
JOIN service_bulletins b ON b.bulletin_id = s.bulletin_id AND b.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = s.configuration_id AND v.record_state = 'approved'
WHERE s.review_state = 'approved';
CREATE VIEW IF NOT EXISTS v_published_service_bulletin_dtc_links AS
SELECT l.link_id, l.bulletin_id, l.scope_id, l.dtc_id, d.code, d.title, l.diagnostic_context, l.confidence, l.source_id
FROM service_bulletin_dtc_links l
JOIN service_bulletins b ON b.bulletin_id = l.bulletin_id AND b.review_state = 'approved'
JOIN service_bulletin_vehicle_scopes s ON s.scope_id = l.scope_id AND s.review_state = 'approved'
JOIN vehicle_configurations v ON v.configuration_id = s.configuration_id AND v.record_state = 'approved'
JOIN dtc_catalog d ON d.dtc_id = l.dtc_id AND d.review_state = 'approved'
WHERE l.review_state = 'approved';
CREATE VIEW IF NOT EXISTS v_published_service_bulletin_procedures AS
SELECT p.procedure_id, p.bulletin_id, p.step_order, p.decision_branch, p.procedure_text,
       p.expected_result, p.source_locator, p.safety_note, p.source_id
FROM service_bulletin_procedures p
JOIN service_bulletins b ON b.bulletin_id = p.bulletin_id AND b.review_state = 'approved'
WHERE p.review_state = 'approved';

-- Source metadata only; no copyrighted PDF or SAE standard text is copied into AIDEN.

INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,publication_date,license_note,notes)
SELECT 'Service Bulletin 18-NA-118, Version 2','General Motors LLC','18-NA-118','Version 2','oem_bulletin','https://static.nhtsa.gov/odi/tsbs/2020/MC-10181671-9999.pdf','2020-09-08','GM copyrighted bulletin. Store bibliographic metadata and original summaries only; do not redistribute the source PDF or reproduce its protected figures.','NHTSA-hosted copy. Header dated September 2020; Version 2 notes addition of 2019 model year on 2020-09-08.'
WHERE NOT EXISTS (SELECT 1 FROM source_documents WHERE publisher='General Motors LLC' AND document_number='18-NA-118');

INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,publication_date,license_note,notes)
SELECT 'Diagnostic Trouble Code Definitions (SAE J2012_202509)','SAE International','SAE J2012_202509','2025-09','standard','https://saemobilus.sae.org/standards/j2012_202509-diagnostic-trouble-code-definitions','2025-09-01','Copyrighted SAE standard. Metadata reference only; do not copy code tables or standard text without appropriate license.','Standard defines standardized DTCs and indicates manufacturer-specific ranges are reserved.'
WHERE NOT EXISTS (SELECT 1 FROM source_documents WHERE publisher='SAE International' AND document_number='SAE J2012_202509');

INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,publication_date,license_note,notes)
SELECT 'On-Board Diagnostics II Regulatory Review (Mail Out MSC 99-12)','California Air Resources Board','MSC 99-12','1999-05-26','regulator','https://ww2.arb.ca.gov/sites/default/files/classic/msprog/obdprog/msc99-12.pdf','1999-05-26','Government regulatory memorandum; retain source attribution and verify current regulatory context before legal use.','Pages 15-16 distinguish SAE-defined P0xxx codes from manufacturer-defined P1xxx codes.'
WHERE NOT EXISTS (SELECT 1 FROM source_documents WHERE publisher='California Air Resources Board' AND document_number='MSC 99-12');

INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,publication_date,license_note,notes)
SELECT '40 CFR 85.2223 — Onboard diagnostic test report','U.S. Government Publishing Office / U.S. Environmental Protection Agency','40 CFR 85.2223 (2023 edition)','2023-07-01','regulator','https://www.govinfo.gov/content/pkg/CFR-2023-title40-vol22/html/CFR-2023-title40-vol22.htm','2023-07-01','U.S. Government regulation text; cite the section and edition. Do not reproduce seals or official logos.','Section 85.2223(b) says DTC reports require qualified diagnosis to positively identify the source of a fault.'
WHERE NOT EXISTS (SELECT 1 FROM source_documents WHERE publisher='U.S. Government Publishing Office / U.S. Environmental Protection Agency' AND document_number='40 CFR 85.2223 (2023 edition)');

INSERT OR IGNORE INTO vehicle_makes(make_name) VALUES ('Chevrolet');
INSERT OR IGNORE INTO vehicle_makes(make_name) VALUES ('Holden');
INSERT OR IGNORE INTO vehicle_models(make_id,model_name,platform_code,aliases_json) SELECT make_id,'Cruze','Gen II - VIN B','["Cruze Gen II"]' FROM vehicle_makes WHERE make_name='Chevrolet';
INSERT OR IGNORE INTO vehicle_models(make_id,model_name,platform_code,aliases_json) SELECT make_id,'Astra','BL','["Astra BL"]' FROM vehicle_makes WHERE make_name='Holden';

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P0101','generic','Engine / ECM','أداء قياس كتلة الهواء (MAF) خارج النطاق المتوقع','الوصف العربي تلخيص لوصف GM في النشرة؛ لا يثبت تلف حساس MAF.','نشرة OEM محددة النطاق؛ يجب مطابقة السيارة والمحرك والسوق قبل التطبيق. الكود لا يثبت تلف قطعة بعينها.','high','pending_review',source_id FROM source_documents WHERE document_number='18-NA-118' AND publisher='General Motors LLC';

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P0171','generic','Engine / ECM','نظام ضبط الوقود يشير إلى خليط فقير','قد يرتبط بأكثر من سبب؛ لا يعني وحده تلف حساس أو مضخة.','نشرة OEM محددة النطاق؛ يجب مطابقة السيارة والمحرك والسوق قبل التطبيق. الكود لا يثبت تلف قطعة بعينها.','high','pending_review',source_id FROM source_documents WHERE document_number='18-NA-118' AND publisher='General Motors LLC';

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P0172','generic','Engine / ECM','نظام ضبط الوقود يشير إلى خليط غني','قد يرتبط بأكثر من سبب؛ لا يعني وحده تلف حساس أو بخاخ.','نشرة OEM محددة النطاق؛ يجب مطابقة السيارة والمحرك والسوق قبل التطبيق. الكود لا يثبت تلف قطعة بعينها.','high','pending_review',source_id FROM source_documents WHERE document_number='18-NA-118' AND publisher='General Motors LLC';

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P0300','generic','Engine / ECM','رصد حالات اختلال احتراق متعددة أو عشوائية','الكود يصف حالة رصد؛ لا يحدد وحده الأسطوانة أو القطعة التالفة.','نشرة OEM محددة النطاق؛ يجب مطابقة السيارة والمحرك والسوق قبل التطبيق. الكود لا يثبت تلف قطعة بعينها.','high','pending_review',source_id FROM source_documents WHERE document_number='18-NA-118' AND publisher='General Motors LLC';

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P1101','manufacturer_specific','GM ECM','أداء نظام تدفق هواء السحب','P1xxx نطاق مخصص للشركات؛ هذا الوصف خاص بسياق GM الوارد في النشرة ولا يعمم على شركات أخرى.','نشرة OEM محددة النطاق؛ يجب مطابقة السيارة والمحرك والسوق قبل التطبيق. الكود لا يثبت تلف قطعة بعينها.','high','pending_review',source_id FROM source_documents WHERE document_number='18-NA-118' AND publisher='General Motors LLC';

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2016,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,'VIN B','النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2016 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2017,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,'VIN B','النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2017 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2018,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,'VIN B','النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2018 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2019,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,'VIN B','النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2019 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2017,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,NULL,'النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2017 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2018,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,NULL,'النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2018 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2019,'REGION_UNMAPPED','LE2',NULL,NULL,NULL,NULL,'النشرة تحدد محرك 1.4L LE2. تذكر المناطق North America, Australia, New Zealand دون ربط صريح لكل منطقة بصف الشركة؛ لذلك السوق غير محسوم ويحتاج مراجعة VIN/سوق السيارة.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2019 AND vc.market_code='REGION_UNMAPPED' AND vc.engine_code='LE2');

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2016 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2016 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2016 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2016 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2016 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'قد يضيء MIL وقد يُخزّن واحد أو أكثر من الأكواد المذكورة في ECM وفق النشرة. هذه ملاحظة انطباق للنشرة وليست شرط تفعيل مراقبة أو تشخيصاً نهائياً.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.ecu_id IS NULL AND f.source_id=sd.source_id);

INSERT INTO service_bulletins(source_id,bulletin_number,title,version_label,issue_date,subject,notes,confidence,review_state)
SELECT source_id,'18-NA-118','فحص حامل عنصر منقي الهواء عند ظهور MIL مع مجموعة أكواد محددة','Version 2','2020-09-08',
       'Diagnostic tip for MIL with P0101, P0171, P0172, P0300 and/or P1101',
       'النشرة تخص فقط التهيئات المدرجة أدناه. تذكر أن حامل عنصر المنقي قد لا يكون مثبتاً بصورة صحيحة وقد يسبب تشوهاً أو سوء إحكام؛ لا تعمم السبب على سيارات أخرى أو على كل حالة من الأكواد.',
       'high','pending_review'
FROM source_documents WHERE document_number='18-NA-118' AND publisher='General Motors LLC'
AND NOT EXISTS (SELECT 1 FROM service_bulletins b WHERE b.bulletin_number='18-NA-118' AND b.source_id=source_documents.source_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2016 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2017 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'North America, Australia, New Zealand','unmapped','النشرة تذكر هذه المناطق مجتمعة ولا توضح صراحةً أي منطقة تخص صف Chevrolet وأيها تخص صف Holden. لا تعرض كتوافق سوق مؤكد حتى مراجعة VIN/سوق السيارة.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id
JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='18-NA-118' AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2016 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2016 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2016 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2016 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2016 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Chevrolet' AND mo.model_name='Cruze' AND mo.platform_code='Gen II - VIN B'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2017 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2018 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0101' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0172' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0300' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر هذا الكود ضمن مجموعة قد يظهر واحد أو أكثر منها مع إضاءة MIL؛ لا تثبت أن حامل المنقي هو السبب في كل مركبة أو كل حالة.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id
JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P1101' AND d.code_scope='manufacturer_specific' AND d.system_name='GM ECM'
WHERE b.bulletin_number='18-NA-118' AND vc.model_year=2019 AND ma.make_name='Holden' AND mo.model_name='Astra' AND mo.platform_code='BL'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,1,'inspection','افحص حامل عنصر منقي الهواء ونقطة تثبيته: تحقق من الضرر أو الاعوجاج، ومن استقرار العنصر ومحاذاته وإحكامه مع مجرى دخول الهواء.','توثيق وجود أو عدم وجود ضرر أو فجوة إحكام أو سوء محاذاة قبل اتخاذ قرار الإصلاح.','PDF p.1, Condition/Cause; p.3, Correction','هذه خطوة فرز خاصة بالنشرة وليست إثباتاً أن الحامل سبب الكود. لا تستبدل حساس MAF لمجرد ظهور P0101.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='18-NA-118'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=1);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,2,'if_bracket_damaged','إذا وُجد تلف في الحامل: استبدل عنصر منقي الهواء، وثبّت الحامل على قاعدته حسب إجراء GM. عند الفك والتركيب احمِ قاعدة الحامل، وحاذِ العنصر والحامل ثم أعدهما حتى سماع التعشيق، وتحقق من ثبات العنصر وإحكامه حول مجرى الدخول.','تعشيق ثابت، عنصر لا ينفصل عند اختبار التثبيت الوارد بالنشرة، وإحكام صحيح حول مجرى دخول الهواء.','PDF pp.3-5, Correction/Service Procedure','النشرة موجهة للفنيين المحترفين؛ اتبع تعليمات السلامة وإجراءات الخدمة الخاصة بالمركبة.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='18-NA-118'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=2);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,3,'if_no_damage','إذا لم يظهر تلف بالحامل ولم توجد علامة على سوء إحكام عنصر المنقي مع مجرى السحب، فتابع التشخيص باستخدام GM Service Information (SI) الخاص بالمركبة بدلاً من افتراض هذا السبب.','استكمال تشخيص SI للوصول إلى السبب الفعلي؛ لا تعتبر فحص الحامل نتيجة نهائية.','PDF p.3, Correction','النشرة لا تقدم قيماً عامة لفحص MAF أو أرقام أطراف أو أمبيرات فيوزات؛ لا تستنتجها منها.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='18-NA-118'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=3);

INSERT OR IGNORE INTO schema_migrations(version,name) VALUES (3,'scoped OEM service bulletin data model and GM 18-NA-118 seed');

-- Field-level evidence references. These remain unverified until a human reviewer signs them off.
INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'model_year','PDF p.1, vehicle applicability table','unverified',
       'Source locator recorded; human review still required. Regional mapping is unresolved.'
FROM vehicle_configurations vc
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name IN ('Chevrolet','Holden') AND mo.model_name IN ('Cruze','Astra')
  AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
  AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations'
                  AND e.target_record_id=vc.configuration_id AND e.field_path='model_year' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'engine_code','PDF p.1, engine column','unverified',
       'The bulletin lists 1.4L (LE2); displacement in cc and fuel type were not inferred.'
FROM vehicle_configurations vc
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE ma.make_name IN ('Chevrolet','Holden') AND mo.model_name IN ('Cruze','Astra')
  AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
  AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations'
                  AND e.target_record_id=vc.configuration_id AND e.field_path='engine_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'title','PDF p.1, Condition: DTC list','unverified',
       'Arabic title is an original summary of the OEM label; pending human review.'
FROM dtc_catalog d
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code IN ('P0101','P0171','P0172','P0300','P1101')
  AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog'
                  AND e.target_record_id=d.dtc_id AND e.field_path='title' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'code_scope','CARB MSC 99-12, PDF pp.15-16','unverified',
       'P0xxx/P1xxx classification cited from CARB memo; review current SAE/ISO coding details before publication.'
FROM dtc_catalog d
JOIN source_documents sd ON sd.document_number='MSC 99-12' AND sd.publisher='California Air Resources Board'
WHERE d.code IN ('P0101','P0171','P0172','P0300','P1101')
  AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog'
                  AND e.target_record_id=d.dtc_id AND e.field_path='code_scope' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.1, Condition','unverified',
       'The bulletin states one or more listed DTCs may be present; it does not prove a common root cause for every code.'
FROM dtc_fitments f
JOIN dtc_catalog d ON d.dtc_id=f.dtc_id
JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='18-NA-118' AND sd.publisher='General Motors LLC'
WHERE d.code IN ('P0101','P0171','P0172','P0300','P1101')
  AND vc.engine_code='LE2' AND vc.market_code='REGION_UNMAPPED'
  AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments'
                  AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);
