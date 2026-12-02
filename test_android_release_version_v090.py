from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def test_release_version_and_artifact_are_consistent():
    app = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    guide = (ROOT / "ANDROID_BUILD_GUIDE_v0_91_AR.md").read_text(encoding="utf-8")
    assert re.search(r"versionCode\s*=\s*91", app)
    assert 'versionName = "0.91.0"' in app
    assert "AIDEN-v0.91.0-debug-apk" in workflow
    assert "AIDEN-v0.91.0-debug-apk" in guide


def test_workflow_generates_and_uploads_apk_checksum():
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert "sha256sum android/app/build/outputs/apk/debug/app-debug.apk > android/app/build/outputs/apk/debug/app-debug.apk.sha256" in workflow
    assert "android/app/build/outputs/apk/debug/app-debug.apk.sha256" in workflow
    assert "android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "actions/upload-artifact@v4" in workflow


def test_checksum_is_generated_only_after_successful_build():
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert workflow.index(":app:assembleDebug") < workflow.index("Generate APK SHA-256 checksum") < workflow.index("Upload APK and checksum")


def test_manifest_and_https_api_policy_remain_strict():
    manifest = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    config = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt").read_text(encoding="utf-8")
    assert 'android.permission.INTERNET' in manifest
    assert 'android:usesCleartextTraffic="false"' in manifest
    assert 'android:allowBackup="false"' in manifest
    assert 'uri.scheme.equals("https", ignoreCase = true)' in config
    assert 'uri.rawUserInfo != null' in config


def test_workflow_verifies_nonempty_apk_and_checksum_before_upload():
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert "test -s android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "test -s android/app/build/outputs/apk/debug/app-debug.apk.sha256" in workflow
    assert "sha256sum --check android/app/build/outputs/apk/debug/app-debug.apk.sha256" in workflow
    assert workflow.index("Verify APK artifact and checksum") < workflow.index("Upload APK and checksum")
