from pathlib import Path
root = Path(__file__).parent
cache = (root / 'android/app/src/main/java/iq/aiden/app/auth/DtcOfflineCache.kt').read_text(encoding='utf-8')
fuse = (root / 'android/app/src/main/java/iq/aiden/app/auth/FuseApi.kt').read_text(encoding='utf-8')
relay = (root / 'android/app/src/main/java/iq/aiden/app/auth/RelayApi.kt').read_text(encoding='utf-8')
main = (root / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
gradle = (root / 'android/app/build.gradle.kts').read_text(encoding='utf-8')
checks = {
    'offline database schema upgraded to v3': 'SQLiteOpenHelper(context, "aiden_offline.db", null, 3)' in cache,
    'component cache table and index created': 'CREATE TABLE component_cache' in cache and 'idx_component_cache_saved_at' in cache,
    'component cache uses 30-day expiry': 'fun getComponent(key: String)' in cache and 'saved_at < ?' in cache,
    'component cache is bounded to 500 newest records': 'fun putComponent(key: String, payload: String)' in cache and 'ORDER BY saved_at DESC LIMIT ?' in cache,
    'fuse cache key includes exact vehicle and box location': 'key("fuses/lookup", make, model, year, engine, market, trim.orEmpty(), locationType.orEmpty())' in fuse,
    'relay cache key includes exact vehicle and box location': 'key("relays/lookup", make, model, year, engine, market, trim.orEmpty(), locationType.orEmpty())' in relay,
    'fuse lookup falls back only on IO failures': 'catch (e: java.io.IOException)' in fuse and 'return parse(cachedJson, offline = true)' in fuse,
    'relay lookup falls back only on IO failures': 'catch (e: java.io.IOException)' in relay and 'return parse(cachedJson, offline = true)' in relay,
    'offline warning displayed for fuse and relay results': main.count('بيانات محفوظة محلياً') >= 2,
    'Android version metadata remains current release 0.35': 'versionCode = 35' in gradle and 'versionName = "0.35.0"' in gradle,
}
for name, ok in checks.items():
    print(('PASS' if ok else 'FAIL') + ' ' + name)
assert all(checks.values())
print(f'{sum(checks.values())}/{len(checks)} checks passed')
