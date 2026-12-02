from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"

def test_offline_cache_key_uses_length_prefixed_fields():
    source = (AUTH / "OfflineCacheKey.kt").read_text(encoding="utf-8")
    assert "append(normalized.length).append(':').append(normalized).append(';')" in source
    assert "Locale.ROOT" in source
    assert 'MessageDigest.getInstance("SHA-256")' in source

def test_all_vehicle_lookup_caches_use_shared_collision_safe_key():
    for name, fn in (("DtcApi.kt", "cacheKey"), ("FuseApi.kt", "key"), ("RelayApi.kt", "key")):
        source = (AUTH / name).read_text(encoding="utf-8")
        assert f"private fun {fn}(vararg parts: String): String = OfflineCacheKey.of(*parts)" in source
