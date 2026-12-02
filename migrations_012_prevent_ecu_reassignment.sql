-- AIDEN Migration 012: prevent moving an ECU to another vehicle configuration
-- when existing technical records reference it.
PRAGMA foreign_keys = ON;

CREATE TRIGGER IF NOT EXISTS trg_ecu_module_configuration_reassignment
BEFORE UPDATE OF configuration_id ON ecu_modules
WHEN NEW.configuration_id <> OLD.configuration_id
 AND (
     EXISTS (SELECT 1 FROM dtc_fitments f WHERE f.ecu_id = OLD.ecu_id AND f.configuration_id <> NEW.configuration_id)
     OR EXISTS (SELECT 1 FROM component_fitments f WHERE f.ecu_id = OLD.ecu_id AND f.configuration_id <> NEW.configuration_id)
     OR EXISTS (SELECT 1 FROM wiring_diagrams d WHERE d.ecu_id = OLD.ecu_id AND d.configuration_id <> NEW.configuration_id)
 )
BEGIN
    SELECT RAISE(ABORT, 'ecu_module_configuration_reassignment_conflict');
END;

INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (12, 'Prevent ECU reassignment that invalidates linked technical records');
