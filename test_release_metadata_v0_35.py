from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / "MANIFEST_v0_35.json").read_text(encoding="utf-8"))
gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")

def test_android_release_metadata_matches_manifest():
    assert "versionCode = 35" in gradle
    assert 'versionName = "0.35.0"' in gradle
    assert manifest["android_version_code"] == 35
    assert manifest["android_version_name"] == "0.35.0"

def test_no_fake_api_host_is_configured_by_default():
    assert 'gradleProperty("AIDEN_API_BASE_URL").orElse("")' in gradle
    assert "api.example.invalid" not in gradle
