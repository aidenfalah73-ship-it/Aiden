-- AIDEN Migration 011: prevent ECU-specific technical records from crossing vehicle configurations.
-- ECU-specific fitments/diagrams must reference an ECU belonging to the same configuration.
PRAGMA foreign_keys = ON;

CREATE TRIGGER IF NOT EXISTS trg_dtc_fitment_ecu_configuration_insert
BEFORE INSERT ON dtc_fitments
WHEN NEW.ecu_id IS NOT NULL
 AND NOT EXISTS (
     SELECT 1 FROM ecu_modules e
     WHERE e.ecu_id = NEW.ecu_id
       AND e.configuration_id = NEW.configuration_id
 )
BEGIN
    SELECT RAISE(ABORT, 'dtc_fitment_ecu_configuration_mismatch');
END;

CREATE TRIGGER IF NOT EXISTS trg_dtc_fitment_ecu_configuration_update
BEFORE UPDATE OF ecu_id, configuration_id ON dtc_fitments
WHEN NEW.ecu_id IS NOT NULL
 AND NOT EXISTS (
     SELECT 1 FROM ecu_modules e
     WHERE e.ecu_id = NEW.ecu_id
       AND e.configuration_id = NEW.configuration_id
 )
BEGIN
    SELECT RAISE(ABORT, 'dtc_fitment_ecu_configuration_mismatch');
END;

CREATE TRIGGER IF NOT EXISTS trg_component_fitment_ecu_configuration_insert
BEFORE INSERT ON component_fitments
WHEN NEW.ecu_id IS NOT NULL
 AND NOT EXISTS (
     SELECT 1 FROM ecu_modules e
     WHERE e.ecu_id = NEW.ecu_id
       AND e.configuration_id = NEW.configuration_id
 )
BEGIN
    SELECT RAISE(ABORT, 'component_fitment_ecu_configuration_mismatch');
END;

CREATE TRIGGER IF NOT EXISTS trg_component_fitment_ecu_configuration_update
BEFORE UPDATE OF ecu_id, configuration_id ON component_fitments
WHEN NEW.ecu_id IS NOT NULL
 AND NOT EXISTS (
     SELECT 1 FROM ecu_modules e
     WHERE e.ecu_id = NEW.ecu_id
       AND e.configuration_id = NEW.configuration_id
 )
BEGIN
    SELECT RAISE(ABORT, 'component_fitment_ecu_configuration_mismatch');
END;

CREATE TRIGGER IF NOT EXISTS trg_wiring_diagram_ecu_configuration_insert
BEFORE INSERT ON wiring_diagrams
WHEN NEW.ecu_id IS NOT NULL
 AND NOT EXISTS (
     SELECT 1 FROM ecu_modules e
     WHERE e.ecu_id = NEW.ecu_id
       AND e.configuration_id = NEW.configuration_id
 )
BEGIN
    SELECT RAISE(ABORT, 'wiring_diagram_ecu_configuration_mismatch');
END;

CREATE TRIGGER IF NOT EXISTS trg_wiring_diagram_ecu_configuration_update
BEFORE UPDATE OF ecu_id, configuration_id ON wiring_diagrams
WHEN NEW.ecu_id IS NOT NULL
 AND NOT EXISTS (
     SELECT 1 FROM ecu_modules e
     WHERE e.ecu_id = NEW.ecu_id
       AND e.configuration_id = NEW.configuration_id
 )
BEGIN
    SELECT RAISE(ABORT, 'wiring_diagram_ecu_configuration_mismatch');
END;

INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (11, 'ECU configuration integrity for DTC, component and wiring records');
