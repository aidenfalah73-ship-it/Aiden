from pathlib import Path

root = Path(__file__).parent
cache = (root / 'android/app/src/main/java/iq/aiden/app/auth/DtcOfflineCache.kt').read_text(encoding='utf-8')
api = (root / 'android/app/src/main/java/iq/aiden/app/auth/DtcApi.kt').read_text(encoding='utf-8')
gradle = (root / 'android/app/build.gradle.kts').read_text(encoding='utf-8')
checks = {
    'offline cache database schema upgraded to v2': 'SQLiteOpenHelper(context, "aiden_offline.db", null, 2)' in cache,
    'cache entries expire after 30 days': '30L * 24L * 60L * 60L' in cache,
    'expired entries are deleted before lookup': 'saved_at < ?' in cache,
    'cache size is bounded to 500 newest entries': 'MAX_ENTRIES = 500' in cache and 'ORDER BY saved_at DESC LIMIT ?' in cache,
    'cache writes are transactional': 'beginTransaction()' in cache and 'setTransactionSuccessful()' in cache and 'endTransaction()' in cache,
    'cache key still includes exact vehicle and DTC': 'cacheKey(make, model, year, engine, market, trim.orEmpty(), code)' in api,
    'Android version metadata matches release': 'versionCode = 31' in gradle and 'versionName = "0.31.0"' in gradle,
}
for name, ok in checks.items():
    print(('PASS' if ok else 'FAIL') + ' ' + name)
assert all(checks.values())
print(f'{sum(checks.values())}/{len(checks)} checks passed')
