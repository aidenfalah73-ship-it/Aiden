from pathlib import Path

ROOT = Path(__file__).parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"
cache = (AUTH / "DtcOfflineCache.kt").read_text(encoding="utf-8")
files = {name: (AUTH / name).read_text(encoding="utf-8") for name in ("DtcApi.kt", "FuseApi.kt", "RelayApi.kt")}
gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")

checks = {
    "cache payload requires matched status": 'json.optString("status") != "matched"' in cache,
    "cache payload requires non-empty results": "results.length() > 0" in cache,
    "cache payload rejects non-object result rows": "results.optJSONObject(it) != null" in cache,
    "DTC writes only approved positive matches": "if (isApprovedCachePayload(raw)) cache.put(key, raw)" in files["DtcApi.kt"],
    "fuse writes only approved positive matches": "if (isApprovedCachePayload(raw)) cache.putComponent(cacheKey, raw)" in files["FuseApi.kt"],
    "relay writes only approved positive matches": "if (isApprovedCachePayload(raw)) cache.putComponent(cacheKey, raw)" in files["RelayApi.kt"],
    "DTC offline reads reject invalid legacy cache rows": files["DtcApi.kt"].count("takeIf(::isApprovedCachePayload)") == 2,
    "fuse offline reads reject invalid legacy cache rows": files["FuseApi.kt"].count("takeIf(::isApprovedCachePayload)") == 2,
    "relay offline reads reject invalid legacy cache rows": files["RelayApi.kt"].count("takeIf(::isApprovedCachePayload)") == 2,
    "release metadata is 0.39.0": 'versionCode = 39' in gradle and 'versionName = "0.39.0"' in gradle,
}
for name, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " " + name)
assert all(checks.values())
print(f"{sum(checks.values())}/{len(checks)} checks passed")
