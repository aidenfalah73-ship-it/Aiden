from pathlib import Path
import sqlite3

ROOT = Path(__file__).parent


def test_repair_case_screen_is_reachable_from_ecu_aware_dashboard():
    main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text()
    assert 'selectedModule = if (vehicleConfirmed) "REPAIR_CASES" else "VEHICLE_REQUIRED"' in main
    assert '"REPAIR_CASES" -> if (role.equals("technician"' in main
    assert "RepairCaseScreen(accessToken, make, model, year, engine, market" in main
    assert "resolveSelectedVehicle(ecuId" in main


def test_repair_api_keeps_ecu_aware_vehicle_resolution_and_full_report():
    main = (ROOT / "backend/app/main.py").read_text()
    resolve = main[main.index('@app.post("/v1/vehicle/resolve")'):main.index('@app.get("/v1/dtc/catalog")')]
    assert "requires_ecu_choice" in resolve
    assert "ecu_configuration_mismatch" in resolve
    report = main[main.index('@app.get("/v1/repair-cases/{case_id}/report")'):main.index('@app.post("/v1/repair-cases/{case_id}/dtcs"')]
    assert "_repair_case_access(conn, case_id, principal)" in report
    assert "_rc_report" in report


def test_migration_numbers_are_unique_and_ordered():
    expected = {
        10: "migrations_010_repair_case_history.sql",
        11: "migrations_011_ecu_configuration_integrity.sql",
        12: "migrations_012_prevent_ecu_reassignment.sql",
    }
    for version, filename in expected.items():
        sql = (ROOT / filename).read_text()
        assert f"VALUES ({version}," in sql
    assert not (ROOT / "migrations_010_ecu_configuration_integrity.sql").exists()
    assert not (ROOT / "migrations_011_prevent_ecu_reassignment.sql").exists()


def test_complete_migration_chain_applies_with_sqlite_integrity():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript((ROOT / "database_schema_v0_1.sql").read_text())
    for version in range(2, 13):
        matches = list(ROOT.glob(f"migrations_{version:03d}_*.sql"))
        assert len(matches) == 1, (version, matches)
        conn.executescript(matches[0].read_text())
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    versions = [row[0] for row in conn.execute("SELECT version FROM schema_migrations")]
    assert {10, 11, 12}.issubset(set(versions))
    conn.close()
