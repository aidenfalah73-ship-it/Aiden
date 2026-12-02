from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt").read_text(encoding="utf-8")
GRADLE = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")

def test_api_url_is_parsed_as_uri_not_prefix_only():
    assert "URI(base)" in CONFIG
    assert "uri.host.isNullOrBlank()" in CONFIG

def test_api_url_rejects_non_https_and_credentials_or_query_fragment():
    assert 'uri.scheme.equals("https", ignoreCase = true)' in CONFIG
    assert "uri.rawUserInfo != null" in CONFIG
    assert "uri.rawQuery != null" in CONFIG
    assert "uri.rawFragment != null" in CONFIG

def test_release_metadata_is_039():
    assert "versionCode = 39" in GRADLE
    assert 'versionName = "0.39.0"' in GRADLE
