from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def test_android_release_version_and_artifact_are_consistent():
    app = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    guide = (ROOT / "ANDROID_BUILD_GUIDE_v0_91_AR.md").read_text(encoding="utf-8")
    assert re.search(r"versionCode\s*=\s*91", app)
    assert 'versionName = "0.91.0"' in app
    assert "AIDEN-v0.91.0-debug-apk" in workflow
    assert "AIDEN-v0.91.0-debug-apk" in guide
    assert "0.88.0" not in app + workflow + guide


def test_app_network_policy_requires_internet_but_disallows_cleartext():
    manifest = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert 'android.permission.INTERNET' in manifest
    assert 'android:usesCleartextTraffic="false"' in manifest
    assert 'android:allowBackup="false"' in manifest


def test_api_configuration_rejects_missing_or_non_https_endpoint():
    config = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt").read_text(encoding="utf-8")
    assert 'if (base.isBlank())' in config
    assert 'uri.scheme.equals("https", ignoreCase = true)' in config
    assert 'uri.host.equals("example.invalid", ignoreCase = true)' in config
    assert 'uri.rawUserInfo != null' in config
