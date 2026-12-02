from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUTH = ROOT / "android/app/src/main/java/iq/aiden/app/auth"
config = (AUTH / "ApiConfig.kt").read_text(encoding="utf-8")
gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
clients = ["AuthApi.kt", "AdminReviewApi.kt", "AdminDtcReviewApi.kt", "VehicleApi.kt",
           "DtcApi.kt", "FuseApi.kt", "RelayApi.kt", "WiringApi.kt", "ComponentApi.kt"]

def test_api_host_is_empty_by_default_and_injected_from_gradle_property():
    assert 'gradleProperty("AIDEN_API_BASE_URL").orElse("")' in gradle
    assert 'buildConfigField("String", "API_BASE_URL", "\\"${aidenApiBaseUrl}\\"")' in gradle

def test_api_config_rejects_missing_non_https_and_placeholder_hosts():
    assert 'base.isBlank()' in config
    assert 'ApiConfigurationException(message: String) : IOException' in config
    assert 'uri.scheme.equals("https", ignoreCase = true)' in config
    assert 'uri.host.isNullOrBlank()' in config
    assert 'example.invalid' in config

def test_all_network_clients_use_shared_api_config():
    for filename in clients:
        source = (AUTH / filename).read_text(encoding="utf-8")
        assert "ApiConfig.baseUrl()" in source, filename
        assert "BuildConfig.API_BASE_URL" not in source, filename


def test_offline_capable_lookups_check_cache_when_api_host_is_unconfigured():
    for filename, cache_get in [("DtcApi.kt", "cache.get(key)"),
                                 ("FuseApi.kt", "cache.getComponent(cacheKey)"),
                                 ("RelayApi.kt", "cache.getComponent(cacheKey)")]:
        source = (AUTH / filename).read_text(encoding="utf-8")
        config_error = source.index("catch (e: IOException)" if filename == "DtcApi.kt" else "catch (e: java.io.IOException)")
        cache_read = source.index(cache_get)
        request_open = source.index("openConnection() as HttpURLConnection")
        assert cache_read < request_open, filename
        assert config_error < request_open, filename
        assert "offline = true" in source, filename
