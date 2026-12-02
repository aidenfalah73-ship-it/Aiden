from pathlib import Path

root = Path(__file__).parent
api = (root / 'android/app/src/main/java/iq/aiden/app/auth/DtcApi.kt').read_text(encoding='utf-8')
cache = (root / 'android/app/src/main/java/iq/aiden/app/auth/DtcOfflineCache.kt').read_text(encoding='utf-8')
ui = (root / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
checks = {
    'SQLite cache uses a dedicated local database': 'aiden_offline.db' in cache,
    'cache key binds exact vehicle and DTC': 'cacheKey(make, model, year, engine, market, trim.orEmpty(), code)' in api,
    'only successful HTTP responses are cached': 'if (statusCode !in 200..299) throw ApiFailure' in api and 'cache.put(key, raw)' in api,
    'network IOException falls back to exact cached query': 'catch (e: IOException)' in api and 'cache.get(key)' in api,
    'cached result is explicitly marked offline': 'offline = true' in api and 'val offline: Boolean = false' in api,
    'UI warns user when a cached result is shown': 'وضع عدم الاتصال: هذه نتيجة محفوظة سابقاً' in ui,
}
for name, ok in checks.items():
    print(('PASS' if ok else 'FAIL') + ' ' + name)
assert all(checks.values())
print(f'{sum(checks.values())}/{len(checks)} checks passed')
