-- AIDEN v0.6 / Migration 004
-- Toyota T-SB-0009-23: Corolla 2018-2020, USA market, exact engine/VDS scope.
-- All new rows remain pending_review; no numerical fuel-pressure threshold is invented.
PRAGMA foreign_keys = ON;

INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,publication_date,license_note,notes)
SELECT 'Toyota T-SB-0009-23 — Fuel Pump (Loss of Fuel Pressure)','Toyota Motor Sales, USA','T-SB-0009-23','Original issue','oem_bulletin','https://static.nhtsa.gov/odi/tsbs/2023/MC-10235216-9999.pdf','2023-02-09','Toyota copyrighted bulletin. Store bibliographic metadata and original summaries only; do not redistribute the source PDF or reproduce protected figures/tables.','Bulletin covers multiple Toyota models. This AIDEN seed intentionally imports only the three Corolla configurations explicitly listed in the USA applicability table.'
WHERE NOT EXISTS (SELECT 1 FROM source_documents WHERE publisher='Toyota Motor Sales, USA' AND document_number='T-SB-0009-23');

INSERT OR IGNORE INTO vehicle_makes(make_name) VALUES ('Toyota');
INSERT INTO vehicle_models(make_id,model_name,platform_code,aliases_json) SELECT make_id,'Corolla',NULL,'["Corolla"]' FROM vehicle_makes WHERE make_name='Toyota' AND NOT EXISTS (SELECT 1 FROM vehicle_models WHERE make_id=vehicle_makes.make_id AND model_name='Corolla' AND platform_code IS NULL);

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,transmission_code,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2018,'USA','2ZR',NULL,NULL,NULL,NULL,'VDS: BURHE; Drive: FWD','2018 Corolla; VDS BURHE; engine 2ZR; FWD. النشرة تحدد السوق USA فقط؛ لا يُفترض انطباقها على نسخة العراق دون مطابقة VIN والسوق ودليل الإصلاح.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND mo.platform_code IS NULL
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,transmission_code,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2019,'USA','2ZR',NULL,NULL,NULL,NULL,'VDS: BURHE; Drive: FWD','2019 Corolla; VDS BURHE; engine 2ZR; FWD. النشرة تحدد السوق USA فقط؛ لا يُفترض انطباقها على نسخة العراق دون مطابقة VIN والسوق ودليل الإصلاح.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND mo.platform_code IS NULL
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,engine_code,engine_family,engine_displacement_cc,fuel_type,transmission_code,vin_scope_note,identification_notes,record_state,source_id)
SELECT mo.model_id,2020,'USA','M20',NULL,NULL,NULL,NULL,'VDS: B4RBE, M4RCE, P4RCE, S4RCE, T4RCE; Drive: 2WD','2020 Corolla; VDS B4RBE, M4RCE, P4RCE, S4RCE, T4RCE; engine M20; 2WD. النشرة تحدد السوق USA فقط؛ لا يُفترض انطباقها على نسخة العراق دون مطابقة VIN والسوق ودليل الإصلاح.','pending_review',sd.source_id
FROM vehicle_models mo JOIN vehicle_makes ma ON ma.make_id=mo.make_id JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND mo.platform_code IS NULL
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations vc WHERE vc.model_id=mo.model_id AND vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20');

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P0174','generic','Engine / ECM','نظام ضبط الوقود يشير إلى خليط فقير في البنك الثاني','Toyota bulletin describes a lean condition on bank 2; this does not prove the fuel pump is defective.','وصف عربي تلخيصي لوصف Toyota في النشرة؛ لا يُعمم خارج نطاق السيارة والسوق المحددين.','high','pending_review',source_id FROM source_documents WHERE document_number='T-SB-0009-23' AND publisher='Toyota Motor Sales, USA';

INSERT OR IGNORE INTO dtc_catalog(code,code_scope,system_name,title,interpretation,note,confidence,review_state,source_id)
SELECT 'P0087','generic','Engine / ECM','ضغط سكة الوقود أو النظام منخفض','Toyota bulletin lists a low fuel rail/system pressure condition; compare measured pressure only with the exact repair-manual specification.','وصف عربي تلخيصي لوصف Toyota في النشرة؛ لا يُعمم خارج نطاق السيارة والسوق المحددين.','high','pending_review',source_id FROM source_documents WHERE document_number='T-SB-0009-23' AND publisher='Toyota Motor Sales, USA';

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO dtc_fitments(dtc_id,configuration_id,ecu_id,symptoms_note,enable_conditions,confidence,review_state,source_id)
SELECT d.dtc_id,vc.configuration_id,NULL,'النشرة تذكر صعوبة تشغيل و/أو إضاءة MIL مع واحد أو أكثر من P0171/P0174/P0087. قد تظهر تصحيحات وقود موجبة، ويجب التحقق من الضغط بمقياس يدوي وفق دليل الإصلاح المطابق.',NULL,'high','pending_review',sd.source_id
FROM dtc_catalog d JOIN vehicle_configurations vc ON vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.dtc_id=d.dtc_id AND f.configuration_id=vc.configuration_id AND f.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'model_year','PDF p.1, Applicability table','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='model_year' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'engine_code','PDF p.1, Applicability table; engine column','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='engine_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'vin_scope_note','PDF p.1, VDS and drive-type fields','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='vin_scope_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'market_code','PDF p.1, Market field','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='market_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'model_year','PDF p.1, Applicability table','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='model_year' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'engine_code','PDF p.1, Applicability table; engine column','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='engine_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'vin_scope_note','PDF p.1, VDS and drive-type fields','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='vin_scope_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'market_code','PDF p.1, Market field','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='market_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'model_year','PDF p.1, Applicability table','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='model_year' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'engine_code','PDF p.1, Applicability table; engine column','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='engine_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'vin_scope_note','PDF p.1, VDS and drive-type fields','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='vin_scope_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'vehicle_configurations',vc.configuration_id,'market_code','PDF p.1, Market field','unverified','النطاق من جدول Toyota الرسمي؛ تبقى التهيئة pending_review حتى مطابقة VIN.'
FROM vehicle_configurations vc JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='vehicle_configurations' AND e.target_record_id=vc.configuration_id AND e.field_path='market_code' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'title','PDF p.3, Introduction: DTC descriptions','unverified','وصف عربي تلخيصي من نشرة Toyota؛ يتطلب مراجعة بشرية قبل النشر.'
FROM dtc_catalog d JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog' AND e.target_record_id=d.dtc_id AND e.field_path='title' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'title','PDF p.3, Introduction: DTC descriptions','unverified','وصف عربي تلخيصي من نشرة Toyota؛ يتطلب مراجعة بشرية قبل النشر.'
FROM dtc_catalog d JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog' AND e.target_record_id=d.dtc_id AND e.field_path='title' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'title','PDF p.3, Introduction: DTC descriptions','unverified','وصف عربي تلخيصي من نشرة Toyota؛ يتطلب مراجعة بشرية قبل النشر.'
FROM dtc_catalog d JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog' AND e.target_record_id=d.dtc_id AND e.field_path='title' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'code_scope','CARB MSC 99-12, PDF pp.15-16','unverified','P0xxx is the generic SAE-defined range per CARB memo; pending reviewer sign-off.'
FROM dtc_catalog d JOIN source_documents sd ON sd.document_number='MSC 99-12' AND sd.publisher='California Air Resources Board'
WHERE d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog' AND e.target_record_id=d.dtc_id AND e.field_path='code_scope' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_catalog',d.dtc_id,'code_scope','CARB MSC 99-12, PDF pp.15-16','unverified','P0xxx is the generic SAE-defined range per CARB memo; pending reviewer sign-off.'
FROM dtc_catalog d JOIN source_documents sd ON sd.document_number='MSC 99-12' AND sd.publisher='California Air Resources Board'
WHERE d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_catalog' AND e.target_record_id=d.dtc_id AND e.field_path='code_scope' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.engine_code='2ZR' AND d.code='P0171'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.engine_code='2ZR' AND d.code='P0174'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.engine_code='2ZR' AND d.code='P0087'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.engine_code='2ZR' AND d.code='P0171'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.engine_code='2ZR' AND d.code='P0174'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.engine_code='2ZR' AND d.code='P0087'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.engine_code='M20' AND d.code='P0171'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.engine_code='M20' AND d.code='P0174'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,verification_state,notes)
SELECT sd.source_id,'dtc_fitments',f.dtc_fitment_id,'symptoms_note','PDF p.3, Introduction','unverified','النشرة تربط الحالة بالكود ضمن هذا النطاق، لكنها لا تثبت أن المضخة تالفة قبل قياس الضغط.'
FROM dtc_fitments f JOIN dtc_catalog d ON d.dtc_id=f.dtc_id JOIN vehicle_configurations vc ON vc.configuration_id=f.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN source_documents sd ON sd.document_number='T-SB-0009-23' AND sd.publisher='Toyota Motor Sales, USA'
WHERE ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.engine_code='M20' AND d.code='P0087'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.target_table='dtc_fitments' AND e.target_record_id=f.dtc_fitment_id AND e.field_path='symptoms_note' AND e.source_id=sd.source_id);

INSERT INTO service_bulletins(source_id,bulletin_number,title,version_label,issue_date,subject,notes,confidence,review_state)
SELECT source_id,'T-SB-0009-23','فحص فقدان ضغط الوقود في تطبيقات Toyota المحددة','Original issue','2023-02-09',
       'Fuel Pump (Loss of Fuel Pressure)',
       'هذا الإدخال يقتصر على Toyota Corolla USA 2018-2019 بمحرك 2ZR وVDS BURHE وFWD، و2020 بمحرك M20 وVDS المحددة و2WD. النشرة تشمل موديلات أخرى لكن لم تُستورد هنا. لا تحتوي النشرة على رقم ضغط موحد؛ يجب الرجوع إلى دليل الإصلاح المطابق.',
       'high','pending_review'
FROM source_documents WHERE document_number='T-SB-0009-23' AND publisher='Toyota Motor Sales, USA'
AND NOT EXISTS (SELECT 1 FROM service_bulletins b WHERE b.bulletin_number='T-SB-0009-23' AND b.source_id=source_documents.source_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'USA','explicit','USA market. 2018 Corolla; VDS BURHE; engine 2ZR; FWD. لا تعتبر النشرة منطبقة على سوق العراق دون مطابقة VIN ومعلومات الإصلاح المحلية.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id JOIN vehicle_configurations vc ON vc.model_year=2018 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'USA','explicit','USA market. 2019 Corolla; VDS BURHE; engine 2ZR; FWD. لا تعتبر النشرة منطبقة على سوق العراق دون مطابقة VIN ومعلومات الإصلاح المحلية.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id JOIN vehicle_configurations vc ON vc.model_year=2019 AND vc.market_code='USA' AND vc.engine_code='2ZR'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_vehicle_scopes(bulletin_id,configuration_id,source_id,raw_region_text,market_mapping_state,scope_notes,confidence,review_state)
SELECT b.bulletin_id,vc.configuration_id,b.source_id,'USA','explicit','USA market. 2020 Corolla; VDS B4RBE, M4RCE, P4RCE, S4RCE, T4RCE; engine M20; 2WD. لا تعتبر النشرة منطبقة على سوق العراق دون مطابقة VIN ومعلومات الإصلاح المحلية.','high','pending_review'
FROM service_bulletins b JOIN source_documents sd ON sd.source_id=b.source_id JOIN vehicle_configurations vc ON vc.model_year=2020 AND vc.market_code='USA' AND vc.engine_code='M20'
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_vehicle_scopes s WHERE s.bulletin_id=b.bulletin_id AND s.configuration_id=vc.configuration_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2018 AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2019 AND vc.engine_code='2ZR'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0171' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0174' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_dtc_links(bulletin_id,scope_id,dtc_id,source_id,diagnostic_context,confidence,review_state)
SELECT b.bulletin_id,s.scope_id,d.dtc_id,b.source_id,'النشرة تذكر الكود ضمن شرط الحالة؛ لا تعتبره إثباتاً لتلف مضخة الوقود دون قياس ضغط مطابق لدليل الإصلاح.','high','pending_review'
FROM service_bulletins b JOIN service_bulletin_vehicle_scopes s ON s.bulletin_id=b.bulletin_id JOIN vehicle_configurations vc ON vc.configuration_id=s.configuration_id
JOIN vehicle_models mo ON mo.model_id=vc.model_id JOIN vehicle_makes ma ON ma.make_id=mo.make_id
JOIN dtc_catalog d ON d.code='P0087' AND d.code_scope='generic' AND d.system_name='Engine / ECM'
WHERE b.bulletin_number='T-SB-0009-23' AND ma.make_name='Toyota' AND mo.model_name='Corolla' AND vc.model_year=2020 AND vc.engine_code='M20'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_dtc_links l WHERE l.scope_id=s.scope_id AND l.dtc_id=d.dtc_id);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,1,'confirm_condition','تحقق من وجود صعوبة تشغيل و/أو واحد أو أكثر من الأكواد P0171 أو P0174 أو P0087. إذا لم توجد الحالة أو الأكواد المذكورة، فالنشرة لا تنطبق وانتقل إلى دليل الإصلاح المناسب.','تأكيد وجود شرط النشرة قبل تنفيذ أي إجراء لاحق.','PDF p.6, Repair Procedure step 1','لا تبدأ استبدال المضخة من قراءة الكود وحدها.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='T-SB-0009-23'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=1);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,2,'measure_fuel_pressure','قِس ضغط الوقود بمقياس يدوي، وبالرجوع إلى دليل إصلاح Toyota المطابق لسنة Corolla ورمز المحرك. النشرة تحيل إلى مواصفة الدليل ولا تعطي قيمة ضغط رقمية عامة.','مقارنة القياس الفعلي بمواصفة دليل الإصلاح الصحيح لنفس المحرك والسنة.','PDF pp.5-6, Required Tools and Repair Procedure step 2','اتبع إجراءات السلامة وتخفيف ضغط نظام الوقود الواردة في دليل الإصلاح؛ النشرة لا تستبدل الدليل.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='T-SB-0009-23'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=2);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,3,'pressure_within_spec','إذا كان ضغط الوقود ضمن حدود المواصفة في دليل الإصلاح، فالنشرة لا تنطبق؛ تابع التشخيص باستخدام دليل الإصلاح الخاص بالمركبة.','عدم استبدال المضخة استناداً إلى هذه النشرة عندما يكون الضغط ضمن المواصفة.','PDF p.8, fuel-pressure decision branch','لا تستخدم قيمة ضغط من موديل أو محرك آخر.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='T-SB-0009-23'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=3);

INSERT INTO service_bulletin_procedures(bulletin_id,step_order,decision_branch,procedure_text,expected_result,source_locator,safety_note,source_id,confidence,review_state)
SELECT b.bulletin_id,4,'pressure_out_of_spec','إذا كان ضغط الوقود خارج المواصفة المحددة في دليل الإصلاح، نفّذ إجراء استبدال مضخة الوقود الخاص بالموديل والمحرك، ثم امسح جميع أكواد الأعطال وتأكد من زوال الحالة.','بعد الإصلاح: لا تعود الحالة، وتُراجع الأكواد مجدداً وفق إجراء Toyota.','PDF pp.8-11, fuel-pump replacement and final confirmation','استبدال المضخة مشروط بنتيجة قياس الضغط خارج المواصفة؛ لا تعمم الإجراء على كل ظهور للكود.',b.source_id,'high','pending_review'
FROM service_bulletins b WHERE b.bulletin_number='T-SB-0009-23'
AND NOT EXISTS (SELECT 1 FROM service_bulletin_procedures p WHERE p.bulletin_id=b.bulletin_id AND p.step_order=4);

INSERT OR IGNORE INTO schema_migrations(version,name) VALUES (4,'Toyota Corolla scoped fuel-pressure bulletin seed T-SB-0009-23');
