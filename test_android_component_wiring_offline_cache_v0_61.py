from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"
cache = (AUTH / "DtcOfflineCache.kt").read_text(encoding="utf-8")
component = (AUTH / "ComponentApi.kt").read_text(encoding="utf-8")
wiring = (AUTH / "WiringApi.kt").read_text(encoding="utf-8")
backend = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")

checks = {
    "component cache validator requires a matched non-empty result": 'json.optString("status") != "matched"' in cache and 'results.length() == 0' in cache,
    "component cache requires fitment source and confidence": all(x in cache for x in ("fitment_source_title", "fitment_source_publisher", "fitment_confidence")),
    "component tests require procedure and test provenance": all(x in cache for x in ("procedure_text", "test_source_title", "test_source_publisher", "test_confidence")),
    "wiring cache requires diagram provenance": all(x in cache for x in ("diagram_title", "source_title", "publisher")),
    "wiring cache requires pin function and provenance": all(x in cache for x in ("pin_label", "terminal_function", "source_title", "publisher")),
    "component API uses persistent local cache": "DtcOfflineCache(context.applicationContext)" in component and "cache.putComponent(cacheKey, raw)" in component,
    "component cache key is exact-vehicle and ECU scoped": all(x in component for x in ("components/lookup", "make, model, year, engine, market", "trim.orEmpty()", "ecuId?.toString().orEmpty()", 'body.put("ecu_id", ecuId)')),
    "component cache reads only provenance-validated matches": "takeIf(::isApprovedComponentCachePayload)" in component and "isApprovedComponentCachePayload(raw)" in component,
    "component fallback is limited to IO failures, not HTTP authorization errors": "catch (e: IOException)" in component and "throw ApiFailure(statusCode" in component and "catch (e: Exception)" not in component,
    "wiring API uses persistent local cache": "DtcOfflineCache(context.applicationContext)" in wiring and "cache.putComponent(cacheKey, raw)" in wiring,
    "wiring cache key includes exact vehicle and selected ECU": all(x in wiring for x in ("wiring/lookup", "make, model, year, engine, market", "trim.orEmpty()", "ecuId?.toString().orEmpty()", 'body.put("ecu_id", ecuId)')),
    "wiring cache reads only provenance-validated matches": "takeIf(::isApprovedWiringCachePayload)" in wiring and "isApprovedWiringCachePayload(raw)" in wiring,
    "backend component response provides fields required by cache validator": all(x in backend for x in ("fitment_source_title", "fitment_source_publisher", "fitment_confidence", "test_source_title", "test_source_publisher", "test_confidence")),
    "backend wiring response provides fields required by cache validator": all(x in backend for x in ("d.diagram_title", "s.title AS source_title", "s.publisher", "p.pin_label", "p.terminal_function")),
    "wiring fallback is limited to IO failures, not HTTP authorization errors": "catch (e: IOException)" in wiring and "throw ApiFailure(statusCode" in wiring and "catch (e: Exception)" not in wiring,
    "shared cache retains 30-day expiry and 500-entry cap": "30L * 24L * 60L * 60L" in cache and "MAX_ENTRIES = 500" in cache,
    "sensor screen labels offline results": "بيانات الحساسات محفوظة محلياً" in main and "ComponentApi(appContext)" in main,
    "wiring screen labels offline results": "المخططات محفوظة محلياً" in main and "WiringApi(appContext)" in main,
    "Android version metadata matches v0.61": 'versionCode = 61' in gradle and 'versionName = "0.61.0"' in gradle,
}

for label, ok in checks.items():
    print(f"{'PASS' if ok else 'FAIL'} — {label}")
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
