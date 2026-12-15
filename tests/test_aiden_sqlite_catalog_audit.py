"""Regression tests for the read-only SQLite catalog inventory."""
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from aiden_sqlite_catalog_audit import CATALOG_TABLES, inventory  # noqa: E402


def make_database(path):
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE vehicle_makes(make_id INTEGER PRIMARY KEY);
        INSERT INTO vehicle_makes VALUES (1), (2);
        CREATE TABLE vehicle_models(model_id INTEGER PRIMARY KEY);
        INSERT INTO vehicle_models VALUES (1);
        CREATE TABLE vehicle_configurations(configuration_id INTEGER PRIMARY KEY, record_state TEXT);
        INSERT INTO vehicle_configurations VALUES (1, 'approved'), (2, 'draft');
        CREATE TABLE ecu_modules(ecu_id INTEGER PRIMARY KEY, review_state TEXT);
        INSERT INTO ecu_modules VALUES (1, 'approved');
        CREATE TABLE dtc_catalog(dtc_id INTEGER PRIMARY KEY, review_state TEXT);
        INSERT INTO dtc_catalog VALUES (1, 'approved'), (2, 'draft');
        CREATE TABLE dtc_fitments(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE dtc_diagnostic_steps(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE fuse_boxes(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE fuse_positions(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE relay_positions(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE component_catalog(id INTEGER PRIMARY KEY);
        CREATE TABLE component_fitments(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE component_tests(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE wiring_diagrams(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE connector_pinouts(id INTEGER PRIMARY KEY, review_state TEXT);
        CREATE TABLE correction_proposals(proposal_id INTEGER PRIMARY KEY, status TEXT);
        INSERT INTO correction_proposals VALUES (1, 'pending'), (2, 'approved');
        CREATE TABLE change_log(change_id INTEGER PRIMARY KEY);
        INSERT INTO change_log VALUES (1), (2), (3);
        CREATE TABLE dataset_releases(release_id INTEGER PRIMARY KEY);
        INSERT INTO dataset_releases VALUES (1);
        CREATE TABLE source_documents(source_id INTEGER PRIMARY KEY, source_state TEXT);
        INSERT INTO source_documents VALUES (1, 'active'), (2, 'withdrawn');
        CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, name TEXT);
        INSERT INTO schema_migrations VALUES (13, 'withdrawal');
        CREATE VIEW v_published_dtc AS
            SELECT dtc_id FROM dtc_catalog WHERE review_state='approved';
        CREATE VIEW eligible_technical_evidence_links AS
            SELECT 'dtc_catalog' AS technical_record_type;
    """)
    conn.commit()
    conn.close()


def test_inventory_counts_tables_states_views_and_evidence(tmp_path):
    db = tmp_path / "catalog.sqlite"
    make_database(db)
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        conn.execute("PRAGMA query_only=ON")
        report = inventory(conn)
    finally:
        conn.close()

    assert report["tables"]["vehicle_makes"]["total"] == 2
    assert report["tables"]["vehicle_configurations"]["states"] == {
        "approved": 1, "draft": 1
    }
    assert report["tables"]["dtc_catalog"]["total"] == 2
    assert report["tables"]["correction_proposals"]["states"] == {
        "approved": 1, "pending": 1
    }
    assert report["tables"]["change_log"]["total"] == 3
    assert report["tables"]["dataset_releases"]["total"] == 1
    assert report["published_views"]["v_published_dtc"]["rows"] == 1
    assert report["published_views"]["v_published_fuse_positions"]["present"] is False
    assert report["technical_evidence"]["eligible_links_by_record_type"] == {
        "dtc_catalog": 1
    }
    assert report["sources"]["states"] == {"active": 1, "withdrawn": 1}
    assert report["schema_migrations"] == [{"version": 13, "name": "withdrawal"}]


def test_inventory_does_not_modify_database(tmp_path):
    db = tmp_path / "catalog.sqlite"
    make_database(db)
    before = db.read_bytes()
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        conn.execute("PRAGMA query_only=ON")
        inventory(conn)
        try:
            conn.execute("INSERT INTO vehicle_makes VALUES (3)")
        except sqlite3.OperationalError:
            pass
        else:
            raise AssertionError("read-only connection accepted a write")
    finally:
        conn.close()
    assert db.read_bytes() == before



def test_audit_table_registry_covers_base_schema():
    schema_path = REPO_ROOT / "database_schema_v0_1.sql"
    schema = schema_path.read_text(encoding="utf-8")
    schema_tables = set(re.findall(
        r"CREATE TABLE IF NOT EXISTS\\s+([A-Za-z_][A-Za-z0-9_]*)", schema, re.IGNORECASE
    ))
    separately_audited = {"schema_migrations", "source_documents"}
    assert schema_tables == set(CATALOG_TABLES) | separately_audited
