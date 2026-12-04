-- AIDEN corrective migration 019
-- Correct Toyota 2007 Prius USA fuse positions 15-22 to the engine compartment.
-- OEM source: Toyota OM47568U, printed pp.396-397 and 435-436.
-- This corrects location classification only. All records remain pending_review.
PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

UPDATE fuse_boxes
SET box_name='Engine compartment fuse group (positions 15–48)',
    location_type='engine_bay',
    location_detail='Engine-compartment fuse schedule begins at item 15 on printed p.435 and continues through item 48 on printed p.436; engine-compartment overview on p.396 and location map on p.397 identify the engine-compartment fuse block.',
    confidence='high'
WHERE box_name='Engine compartment fuse group (positions 23–48)'
  AND configuration_id IN (
    SELECT v.configuration_id
    FROM vehicle_configurations v
    JOIN source_documents s ON s.source_id=v.source_id
    WHERE v.model_year=2007 AND v.market_code='USA'
      AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
  );

UPDATE fuse_positions
SET fuse_box_id=(
      SELECT target.fuse_box_id
      FROM fuse_boxes old_box
      JOIN fuse_boxes target ON target.configuration_id=old_box.configuration_id
      JOIN vehicle_configurations v ON v.configuration_id=target.configuration_id
      JOIN source_documents s ON s.source_id=target.source_id
      WHERE old_box.fuse_box_id=fuse_positions.fuse_box_id
        AND old_box.box_name='Unresolved fuse schedule group (positions 15–22)'
        AND target.box_name='Engine compartment fuse group (positions 15–48)'
        AND v.model_year=2007 AND v.market_code='USA'
        AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
      LIMIT 1
    ),
    physical_note=NULL
WHERE slot_label IN ('15','16','17','18','19','20','21','22')
  AND fuse_box_id IN (
    SELECT b.fuse_box_id
    FROM fuse_boxes b
    JOIN vehicle_configurations v ON v.configuration_id=b.configuration_id
    JOIN source_documents s ON s.source_id=b.source_id
    WHERE b.box_name='Unresolved fuse schedule group (positions 15–22)'
      AND v.model_year=2007 AND v.market_code='USA'
      AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
  );

DELETE FROM fuse_boxes
WHERE box_name='Unresolved fuse schedule group (positions 15–22)'
  AND configuration_id IN (
    SELECT v.configuration_id
    FROM vehicle_configurations v
    JOIN source_documents s ON s.source_id=v.source_id
    WHERE v.model_year=2007 AND v.market_code='USA'
      AND v.engine_code='1NZ-FXE' AND s.document_number='OM47568U'
  );

COMMIT;
