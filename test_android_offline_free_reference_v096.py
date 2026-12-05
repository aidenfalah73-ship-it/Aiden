from pathlib import Path

ROOT = Path(__file__).parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"


def test_vehicle_selector_caches_only_approved_server_options_and_resolutions():
    api = (AUTH / "VehicleApi.kt").read_text(encoding="utf-8")
    cache = (AUTH / "DtcOfflineCache.kt").read_text(encoding="utf-8")
    assert 'OfflineCacheKey.of(kind, *parts)' in api
    assert 'json.optString("status") == "options_available"' in api
    assert 'json.optInt("candidate_count") > 0' in api
    assert 'cache.putVehicle(key, json.toString())' in api
    assert 'result.optString("status") == "resolved"' in api
    assert 'parseOptions(JSONObject(cached), offline = true)' in api
    assert 'JSONObject(cached).put("_offline", true)' in api
    assert 'SQLiteOpenHelper(context, "aiden_offline.db", null, 5)' in cache
    assert 'CREATE TABLE vehicle_cache' in cache
    assert 'fun getVehicle(key: String)' in cache and 'fun putVehicle(key: String, payload: String)' in cache


def test_vehicle_cache_is_invalidated_with_source_withdrawals():
    cache = (AUTH / "DtcOfflineCache.kt").read_text(encoding="utf-8")
    assert cache.count('db.delete("vehicle_cache", null, null)') >= 2
    assert 'if (oldVersion < 5)' in cache


def test_paid_wiring_has_no_offline_cache_or_fallback():
    wiring = (AUTH / "WiringApi.kt").read_text(encoding="utf-8")
    assert "cache.getComponent" not in wiring
    assert "cache.putComponent" not in wiring
    assert "offlineResult" not in wiring
    assert "ApiConfig.baseUrl()" in wiring
    assert 'URL("$base/v1/wiring/lookup")' in wiring


def test_dashboard_uses_context_bound_vehicle_cache_and_marks_offline_data():
    main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
    assert "remember(appContext) { VehicleApi(appContext) }" in main
    assert "خيارات السيارة محفوظة محلياً" in main
    assert 'result.optBoolean("_offline")' in main


def test_android_back_returns_from_dashboard_and_closes_nested_flows():
    main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
    assert "import androidx.activity.compose.BackHandler" in main
    assert "BackHandler(enabled = showAccount || usageMode.isNotBlank())" in main
    assert "BackHandler(enabled = picker.isNotBlank() || ecuPickerOpen || selectedModule.isNotBlank())" in main
    assert 'usageMode = ""' in main
    assert 'selectedModule = ""' in main


def test_free_dtc_fuse_relay_and_component_lookups_fall_back_on_server_5xx():
    dtc = (AUTH / "DtcApi.kt").read_text(encoding="utf-8")
    component = (AUTH / "ComponentApi.kt").read_text(encoding="utf-8")
    fuse = (AUTH / "FuseApi.kt").read_text(encoding="utf-8")
    relay = (AUTH / "RelayApi.kt").read_text(encoding="utf-8")
    for source in (dtc, component, fuse, relay):
        assert "catch (e: ApiFailure)" in source
        assert "if (e.status < 500) throw e" in source
        assert "offline = true" in source

if __name__ == "__main__":
    checks = [
        test_vehicle_selector_caches_only_approved_server_options_and_resolutions,
        test_vehicle_cache_is_invalidated_with_source_withdrawals,
        test_paid_wiring_has_no_offline_cache_or_fallback,
        test_dashboard_uses_context_bound_vehicle_cache_and_marks_offline_data,
        test_android_back_returns_from_dashboard_and_closes_nested_flows,
        test_free_dtc_fuse_relay_and_component_lookups_fall_back_on_server_5xx,
    ]
    for check in checks:
        check()
        print(f"PASS: {check.__name__}")
