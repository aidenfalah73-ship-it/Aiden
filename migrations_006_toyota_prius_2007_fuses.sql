-- AIDEN v0.8: Toyota Prius 2007 USA OEM fuse schedule seed.
-- Source: Toyota 2007 Prius Owner's Manual, OM47568U, printed pp.397, 430, 435-436.
-- All seeded records remain pending_review; no relay data is inferred.
PRAGMA foreign_keys = ON;

INSERT INTO source_documents(title,publisher,document_number,revision,source_type,url,license_note,notes)
SELECT 'Toyota 2007 Prius Owner''s Manual','Toyota Motor Sales, U.S.A., Inc.','OM47568U','Part No. 01999-47568','oem_manual','https://techinfo.toyota.com/t3Portal/document/om-s/OM47568U/pdf/OM47568U.pdf','Toyota copyrighted manual; retain the official source link and structured factual data; do not redistribute the PDF.','Toyota official 2007 Prius owner manual. Engine listed as 1.5 L 4-cylinder (1NZ-FXE), 1497 cm3 on printed p.430. Fuse location diagrams are on p.397 and fuse layout/function schedule on pp.435-436. This is USA-market owner-manual data only. It does not provide relay position/function tables or wiring diagrams.'
WHERE NOT EXISTS (SELECT 1 FROM source_documents WHERE document_number='OM47568U');

INSERT INTO vehicle_models(make_id,model_name,platform_code,aliases_json)
SELECT make_id,'Prius',NULL,'["Prius"]' FROM vehicle_makes WHERE lower(make_name)='toyota'
AND NOT EXISTS (SELECT 1 FROM vehicle_models m WHERE m.make_id=vehicle_makes.make_id AND lower(m.model_name)='prius');

INSERT INTO vehicle_configurations(model_id,model_year,market_code,trim_name,engine_code,engine_family,engine_displacement_cc,fuel_type,vin_scope_note,identification_notes,record_state,source_id)
SELECT m.model_id,2007,'USA',NULL,'1NZ-FXE','1NZ-FXE',1497,'gasoline_hybrid',
'2007 Prius USA owner-manual scope; this source does not establish a trim/VIN subcode.'
,
'Toyota USA 2007 Prius owner manual. Confirm the exact vehicle market, VIN, installed equipment and fuse-box cover before applying. Not approved for Iraq/Gulf-market vehicles without a matching OEM source.'
,'pending_review',s.source_id
FROM vehicle_models m JOIN vehicle_makes mk ON mk.make_id=m.make_id CROSS JOIN source_documents s
WHERE lower(mk.make_name)='toyota' AND lower(m.model_name)='prius' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM vehicle_configurations v WHERE v.model_id=m.model_id AND v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE');

INSERT INTO fuse_boxes(configuration_id,box_name,location_type,location_detail,confidence,review_state,source_id)
SELECT v.configuration_id,'Instrument panel fuse group (positions 1–14)','interior','Instrument-panel schedule heading for items 1–14; location map on printed p.397 identifies the instrument-panel fuse panel. Do not extend this assignment to items 15–22.','high','pending_review',s.source_id
FROM vehicle_configurations v CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM fuse_boxes b2 WHERE b2.configuration_id=v.configuration_id AND b2.box_name='Instrument panel fuse group (positions 1–14)');

INSERT INTO fuse_boxes(configuration_id,box_name,location_type,location_detail,confidence,review_state,source_id)
SELECT v.configuration_id,'Unresolved fuse schedule group (positions 15–22)','other','Physical location intentionally unassigned. Printed p.435 schedule heading before item 15 says “Luggage compartment”, while the page layout figure groups positions 1–22 in the instrument-panel diagram. Requires visual PDF/service-manual reconciliation.','unknown','pending_review',s.source_id
FROM vehicle_configurations v CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM fuse_boxes b2 WHERE b2.configuration_id=v.configuration_id AND b2.box_name='Unresolved fuse schedule group (positions 15–22)');

INSERT INTO fuse_boxes(configuration_id,box_name,location_type,location_detail,confidence,review_state,source_id)
SELECT v.configuration_id,'Engine compartment fuse group (positions 23–48)','engine_bay','Engine-compartment fuse layout on printed p.435; engine-compartment overview on p.396 identifies the fuse block. Schedule functions on p.436.','high','pending_review',s.source_id
FROM vehicle_configurations v CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM fuse_boxes b2 WHERE b2.configuration_id=v.configuration_id AND b2.box_name='Engine compartment fuse group (positions 23–48)');

INSERT INTO fuse_boxes(configuration_id,box_name,location_type,location_detail,confidence,review_state,source_id)
SELECT v.configuration_id,'Luggage compartment fuse group (positions 49–50)','trunk','Luggage-compartment fuse layout on printed p.435; schedule functions on p.436.','high','pending_review',s.source_id
FROM vehicle_configurations v CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM fuse_boxes b2 WHERE b2.configuration_id=v.configuration_id AND b2.box_name='Luggage compartment fuse group (positions 49–50)');

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'1','PWR',30,NULL,'PWR','Power windows',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'2','DEF',40,NULL,'DEF','Rear window defogger',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'3','M/HTR',15,NULL,'M/HTR','Outside rear view mirror heater',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'4','WIP',30,NULL,'WIP','Windshield wiper',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'5','RR WIP',15,NULL,'RR WIP','Rear wiper',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'6','WSH',20,NULL,'WSH','Washer',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'7','ECU-IG',7.5,NULL,'ECU-IG','Smart entry and start system; power windows; multi-information display; electric power steering; theft deterrent system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'8','GAUGE',10,NULL,'GAUGE','Gauge and meter; back-up lights; emergency flasher; power windows',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'9','OBD',7.5,NULL,'OBD','On-board diagnosis system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'10','STOP',7.5,NULL,'STOP','Stop lights',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'11','DOOR',25,NULL,'DOOR','Power door lock system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'12','ACC-B',25,NULL,'ACC-B','POWER OUTLET and ACC fuses',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'13','ECU-B',15,NULL,'ECU-B','Multi-information display; power windows; air conditioning system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'14','AM1',7.5,NULL,'AM1','Hybrid system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'15','TAIL',10,NULL,'TAIL','Tail lights; license plate lights; parking lights','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'16','PANEL',7.5,NULL,'PANEL','Multi-information display; clock; audio system; instrument panel lights','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'17','A/C (HTR)',10,NULL,'A/C (HTR)','Air conditioning system','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'18','FR DOOR',20,NULL,'FR DOOR','Power windows','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'19','PWR OUTLET',15,NULL,'PWR OUTLET','Power outlet','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'20','ACC',7.5,NULL,'ACC','Audio system; multi-information display; clock','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'21','PWR OUTLET FR',15,NULL,'PWR OUTLET FR','Power outlet','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'22','IGN',7.5,NULL,'IGN','Hybrid system; hybrid vehicle immobilizer system; SRS airbags','Physical box assignment unresolved: the schedule heading before item 15 says “Luggage compartment”, while the p.435 layout figure groups positions 1–22 under the instrument-panel layout. Do not use as a physical-location claim until image/service-manual review.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'23','SPARE',30,NULL,'SPARE','Spare',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'24','SPARE',15,NULL,'SPARE','Spare',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'25','DRL',7.5,NULL,'DRL','Daytime running light system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'26-HID','H-LP LO RH',15,NULL,'H-LP LO RH','Right-hand headlight (low beam)','Applicability: vehicles with discharge headlights. / الانطباق: السيارات المزودة بمصابيح تفريغ.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'26-HALOGEN','H-LP LO RH',10,NULL,'H-LP LO RH','Right-hand headlight (low beam)','Applicability: vehicles with halogen headlights. / الانطباق: السيارات المزودة بمصابيح هالوجين.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'27-HID','H-LP LO LH',15,NULL,'H-LP LO LH','Left-hand headlight (low beam)','Applicability: vehicles with discharge headlights. / الانطباق: السيارات المزودة بمصابيح تفريغ.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'27-HALOGEN','H-LP LO LH',10,NULL,'H-LP LO LH','Left-hand headlight (low beam)','Applicability: vehicles with halogen headlights. / الانطباق: السيارات المزودة بمصابيح هالوجين.','high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'28','H-LP HI RH',10,NULL,'H-LP HI RH','Right-hand headlight (high beam)',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'29','H-LP HI LH',10,NULL,'H-LP HI LH','Left-hand headlight (high beam)',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'30','EFI',15,NULL,'EFI','Multiport fuel injection system / sequential multiport fuel injection system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'31','AM2',15,NULL,'AM2','IGN fuse; ignition system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'32','HORN',10,NULL,'HORN','Horn',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'33','HEV',20,NULL,'HEV','Hybrid system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'34','P CON MAIN',7.5,NULL,'P CON MAIN','Parking control system; hybrid vehicle immobilizer system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'35','ABS-1',25,NULL,'ABS-1','Anti-lock brake system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'36','ETCS',10,NULL,'ETCS','Electronic throttle control system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'37','BATT FAN',10,NULL,'BATT FAN','Battery cooling fan',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'38','HAZ',10,NULL,'HAZ','Turn signal lights; emergency flasher',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'39','DOME',15,NULL,'DOME','Audio system; interior lights; smart entry and start system; gauge and meter; turn signal lights; luggage room light; clock',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'40','ABS MAIN3',15,NULL,'ABS MAIN3','Anti-lock brake system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'41','ABS MAIN2',10,NULL,'ABS MAIN2','Anti-lock brake system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'42','ABS MAIN1',10,NULL,'ABS MAIN1','Anti-lock brake system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'43','FR FOG',15,NULL,'FR FOG','Fog lights',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'44','CHS W/P',10,NULL,'CHS W/P','CHS W/P (abbreviation retained as printed; function not expanded in this manual table)',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'45','AMP',30,NULL,'AMP','Audio system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'46','PTC HTR2',30,NULL,'PTC HTR2','PTC heater',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'47','PTC HTR1',30,NULL,'PTC HTR1','PTC heater',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'48','CDS FAN',30,NULL,'CDS FAN','Electric cooling fan',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'49','DC/DS-5',5,NULL,'DC/DS-5','Inverter and converter',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Luggage compartment fuse group (positions 49–50)' AND s.document_number='OM47568U';

INSERT OR IGNORE INTO fuse_positions(fuse_box_id,slot_label,fuse_number,amperage_a,fuse_type,circuit_name,function_text,physical_note,confidence,review_state,source_id)
SELECT b.fuse_box_id,'50','MAIN',120,NULL,'MAIN','Hybrid system',NULL,'high','pending_review',s.source_id
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Luggage compartment fuse group (positions 49–50)' AND s.document_number='OM47568U';

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_boxes',b.fuse_box_id,'box_name|location_type|location_detail','Printed page 397;435',NULL,'checked', 'AIDEN source verification 2026-11-17', CURRENT_TIMESTAMP,'Physical box assignment review. The unresolved 15–22 group is intentionally not mapped to a physical location.'
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_boxes' AND e.target_record_id=b.fuse_box_id AND e.field_path='box_name|location_type|location_detail' AND e.locator='Printed page 397;435');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_boxes',b.fuse_box_id,'box_name|location_type|location_detail','Printed page 435',NULL,'conflict', NULL, NULL,'Physical box assignment review. The unresolved 15–22 group is intentionally not mapped to a physical location.'
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_boxes' AND e.target_record_id=b.fuse_box_id AND e.field_path='box_name|location_type|location_detail' AND e.locator='Printed page 435');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_boxes',b.fuse_box_id,'box_name|location_type|location_detail','Printed page 396;435;436',NULL,'checked', 'AIDEN source verification 2026-11-17', CURRENT_TIMESTAMP,'Physical box assignment review. The unresolved 15–22 group is intentionally not mapped to a physical location.'
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_boxes' AND e.target_record_id=b.fuse_box_id AND e.field_path='box_name|location_type|location_detail' AND e.locator='Printed page 396;435;436');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_boxes',b.fuse_box_id,'box_name|location_type|location_detail','Printed page 435;436',NULL,'checked', 'AIDEN source verification 2026-11-17', CURRENT_TIMESTAMP,'Physical box assignment review. The unresolved 15–22 group is intentionally not mapped to a physical location.'
FROM fuse_boxes b JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Luggage compartment fuse group (positions 49–50)' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_boxes' AND e.target_record_id=b.fuse_box_id AND e.field_path='box_name|location_type|location_detail' AND e.locator='Printed page 435;436');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 1',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='1' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 1');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 2',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='2' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 2');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 3',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='3' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 3');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 4',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='4' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 4');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 5',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='5' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 5');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 6',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='6' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 6');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 7',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='7' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 7');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 8',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='8' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 8');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 9',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='9' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 9');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 10',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='10' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 10');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 11',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='11' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 11');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 12',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='12' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 12');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 13',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='13' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 13');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 14',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Instrument panel fuse group (positions 1–14)' AND p.slot_label='14' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 14');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 15',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='15' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 15');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 16',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='16' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 16');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 17',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='17' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 17');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 18',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='18' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 18');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 19',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='19' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 19');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 20',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='20' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 20');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 21',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='21' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 21');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 435, fuse schedule item 22',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Physical fuse-box assignment remains unresolved due to a page-level heading/diagram grouping conflict.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Unresolved fuse schedule group (positions 15–22)' AND p.slot_label='22' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 435, fuse schedule item 22');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 23',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='23' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 23');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 24',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='24' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 24');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 25',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='25' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 25');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 26',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Amperage is conditional on the listed headlamp type; the two variants are mutually exclusive.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='26-HID' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 26');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 26',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Amperage is conditional on the listed headlamp type; the two variants are mutually exclusive.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='26-HALOGEN' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 26');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 27',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Amperage is conditional on the listed headlamp type; the two variants are mutually exclusive.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='27-HID' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 27');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 27',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required. Amperage is conditional on the listed headlamp type; the two variants are mutually exclusive.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='27-HALOGEN' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 27');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 28',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='28' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 28');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 29',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='29' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 29');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 30',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='30' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 30');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 31',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='31' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 31');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 32',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='32' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 32');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 33',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='33' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 33');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 34',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='34' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 34');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 35',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='35' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 35');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 36',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='36' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 36');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 37',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='37' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 37');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 38',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='38' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 38');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 39',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='39' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 39');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 40',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='40' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 40');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 41',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='41' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 41');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 42',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='42' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 42');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 43',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='43' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 43');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 44',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='44' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 44');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 45',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='45' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 45');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 46',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='46' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 46');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 47',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='47' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 47');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 48',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Engine compartment fuse group (positions 23–48)' AND p.slot_label='48' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 48');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 49',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Luggage compartment fuse group (positions 49–50)' AND p.slot_label='49' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 49');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'fuse_positions',p.fuse_position_id,'fuse_number|amperage_a|function_text|physical_note','Printed page 436, fuse schedule item 50',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,'Structured transcription checked against the Toyota OEM owner-manual fuse schedule. Human review and vehicle fitment approval are still required.'
FROM fuse_positions p JOIN fuse_boxes b ON b.fuse_box_id=p.fuse_box_id JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id CROSS JOIN source_documents s
WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND b.box_name='Luggage compartment fuse group (positions 49–50)' AND p.slot_label='50' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='fuse_positions' AND e.target_record_id=p.fuse_position_id AND e.field_path='fuse_number|amperage_a|function_text|physical_note' AND e.locator='Printed page 436, fuse schedule item 50');

INSERT INTO technical_evidence(source_id,target_table,target_record_id,field_path,locator,excerpt,verification_state,checked_by,checked_at,notes)
SELECT s.source_id,'vehicle_configurations',v.configuration_id,'model_year|market_code|engine_code|engine_displacement_cc|fuel_type','Toyota 2007 Prius Owner Manual; printed p.430 and official 2007 manual index',NULL,'checked','AIDEN source verification 2026-11-17',CURRENT_TIMESTAMP,
'The official Toyota 2007 Prius manual index identifies the model year; printed p.430 identifies 1.5 L 1NZ-FXE and 1497 cm3. Market scope is USA.'
FROM vehicle_configurations v CROSS JOIN source_documents s WHERE v.model_year=2007 AND v.market_code='USA' AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
AND NOT EXISTS (SELECT 1 FROM technical_evidence e WHERE e.source_id=s.source_id AND e.target_table='vehicle_configurations' AND e.target_record_id=v.configuration_id AND e.field_path='model_year|market_code|engine_code|engine_displacement_cc|fuel_type');

INSERT OR IGNORE INTO schema_migrations(version,name) VALUES (6,'Toyota Prius 2007 USA owner-manual fuse schedule seed');
