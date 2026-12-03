from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"


def test_reference_database_is_bundled_as_android_asset():
    asset = ROOT / "android/app/src/main/assets/aiden_reference_v0_1.sqlite"
    assert asset.is_file()
    assert asset.stat().st_size > 100_000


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
    wiring_query = source.split("wiring = count(", 1)[1]
    assert "source_documents ds" in wiring_query
    assert "ds.source_state='active'" in wiring_query
    assert "v.record_state='approved'" in wiring_query
    assert "ecu_modules e" in wiring_query
    assert "es.source_state='active'" in wiring_query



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


def test_offline_guest_modules_never_treat_pending_rows_as_approved_technical_data():
    source = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
    assert "OfflineModuleNotice(" in source
    assert "offlineCatalog.summary(offlineConfigurationId!!)" in source
    assert "السجلات قيد المراجعة لا تُعرض كتعليمات إصلاح أو قيم فنية." in source
    assert "عدد السجلات $itemLabel المتاحة لهذه السيارة: $approvedCount" in source


def test_android_emulator_workflow_exercises_offline_guest_entry():
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert "uiautomator dump /sdcard/aiden-login.xml" in workflow
    assert 'node.attrib.get("text") == "الدخول كزائر"' in workflow
    assert "OFFLINE_GUEST_UI: PASS" in workflow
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
