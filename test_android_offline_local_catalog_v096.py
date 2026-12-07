from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"


def test_reference_database_is_bundled_as_android_asset():
    asset = ROOT / "android/app/src/main/assets/aiden_reference_v0_1.sqlite"
    assert asset.is_file()
    assert asset.stat().st_size > 100_000


def test_bundled_sqlite_contains_all_consumer_views_and_evidence_gate():
    asset = ROOT / "android/app/src/main/assets/aiden_reference_v0_1.sqlite"
    db = sqlite3.connect(f"file:{asset}?mode=ro", uri=True)
    try:
        object_types = {
            row[0]: row[1]
            for row in db.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table','view')")
        }
    finally:
        db.close()
    required_views = {
        "v_published_dtc",
        "v_published_dtc_fitments",
        "v_published_fuse_positions",
        "v_published_relay_positions",
        "v_published_component_fitments",
        "v_published_component_tests",
        "v_published_connector_pinouts",
    }
    missing = sorted(required_views - object_types.keys())
    assert not missing, f"Missing local SQLite published views: {missing}"
    wrong_types = sorted(name for name in required_views if object_types.get(name) != "view")
    assert not wrong_types, f"Consumer-facing published objects must be SQL views, not tables: {wrong_types}"
    assert object_types.get("eligible_technical_evidence_links") in {"table", "view"}, (
        "The technical evidence eligibility gate must exist as a table or view."
    )


def test_offline_catalog_opens_bundled_database_read_only_and_refreshes_on_release():
    source = (AUTH / "OfflineVehicleCatalog.kt").read_text(encoding="utf-8")
    assert 'assets.open("aiden_reference_v0_1.sqlite")' in source
    assert "SQLiteDatabase.OPEN_READONLY" in source
    assert "BuildConfig.VERSION_CODE" in source
    assert "vehicle_configurations" in source
    assert "record_state" in source
    assert "v_published_dtc_fitments" in source
    assert "v_published_fuse_positions" in source
    assert "v_published_relay_positions" in source
    assert "v_published_component_fitments" in source
    assert "eligible_technical_evidence_links" in source
    assert "technical_record_type='wiring_diagrams'" in source
    assert "source_documents s" in source
    assert "s.source_state='active'" in source


def test_offline_catalog_filters_vehicle_options_and_resolution_to_approved_active_sources():
    source = (AUTH / "OfflineVehicleCatalog.kt").read_text(encoding="utf-8")
    assert "WHERE v.record_state='approved'" in source
    assert "src.source_state='active'" in source
    assert "SELECT DISTINCT m.make_name $from $filters ORDER BY m.make_name" in source
    assert "AND lower(mo.model_name)=lower(?)" in source


def test_guest_vehicle_options_and_resolution_are_local_without_backend_calls():
    source = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
    assert "offlineCatalog.options(makeFilter, modelFilter, yearFilter, engineFilter, marketFilter)" in source
    assert "offlineCatalog.resolve(make, model, year, engine, market, trim.ifBlank { null })" in source
    assert "role.equals(\"guest\", ignoreCase = true)" in source
    assert "vehicleApi.options(accessToken" in source
    assert "vehicleApi.resolve(accessToken" in source
    assert "catch (networkError: java.io.IOException)" in source
    assert "local to true" in source
    assert "offlineCatalogMode || role.equals(\"guest\", ignoreCase = true)" in source
    assert "لا توجد حالياً مركبات معتمدة للعرض" in source


def test_offline_guest_modules_render_local_detail_queries_not_placeholder_notices():
    source = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
    catalog = (AUTH / "OfflineVehicleCatalog.kt").read_text(encoding="utf-8")
    for section in ("DTC", "FUSES", "SENSORS", "WIRING"):
        assert f'OfflineCatalogDetailScreen(offlineCatalog, offlineConfigurationId!!, "{section}")' in source
    for query in ("dtcDetails", "fuseDetails", "relayDetails", "componentDetails", "wiringDetails"):
        assert f"fun {query}" in catalog
    assert "السجلات قيد المراجعة لا تظهر كتعليمات إصلاح" in source
    assert "catalog.details(configurationId, section)" in source


def test_offline_detail_queries_require_approved_records_active_sources_and_fitment_evidence():
    catalog = (AUTH / "OfflineVehicleCatalog.kt").read_text(encoding="utf-8")
    for record_type in (
        "dtc_fitments", "dtc_diagnostic_steps", "fuse_positions", "relay_positions",
        "component_fitments", "component_tests", "wiring_diagrams", "connector_pinouts"
    ):
        assert f"technical_record_type='{record_type}'" in catalog
    assert "eligible_technical_evidence_links" in catalog
    assert "s.source_state='active'" in catalog
    assert "f.review_state='approved'" in catalog
    assert "st.review_state='approved'" in catalog
    assert "d.review_state='approved'" in catalog
    assert "parent.source_id=f.source_id" in catalog
    assert "parent.source_id=cf.source_id" in catalog
    assert "parent.source_id=d.source_id" in catalog


def test_android_emulator_workflow_exercises_offline_guest_entry():
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert "uiautomator dump /sdcard/aiden-login.xml" in workflow
    assert 'n.attrib.get("text")=="الدخول كزائر"' in workflow
    assert "python3 -c" in workflow
    assert "OFFLINE_GUEST_VEHICLE_PICKER_SHELL: PASS" in workflow
    assert "الصلاحية: guest" in workflow


def test_release_identity_and_artifact_label_match_offline_catalog_release():
    gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert "versionCode = 96" in gradle
    assert 'versionName = "0.96.0"' in gradle
    assert '.orElse("https://aiden-backend-production.up.railway.app")' in gradle
    assert "AIDEN-v0.96.0-debug-apk" in workflow
    assert "Verify offline SQLite database is packaged in the APK" in workflow
    assert "assets/aiden_reference_v0_1.sqlite" in workflow
