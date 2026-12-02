from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def test_android_toolchain_versions_are_explicit_and_compatible():
    root_build = (ROOT / "android/build.gradle.kts").read_text(encoding="utf-8")
    app_build = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert 'id("com.android.application") version "8.7.3"' in root_build
    assert 'id("org.jetbrains.kotlin.android") version "2.0.21"' in root_build
    assert 'id("org.jetbrains.kotlin.plugin.compose") version "2.0.21"' in root_build
    assert re.search(r"compileSdk\s*=\s*35", app_build)
    assert re.search(r"versionCode\s*=\s*91", app_build)
    assert 'versionName = "0.91.0"' in app_build


def test_github_workflow_pins_supported_build_toolchain_and_exports_apk():
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    assert "actions/setup-java@v5" in workflow
    assert "java-version: '17'" in workflow
    assert "android-actions/setup-android@v4" in workflow
    assert "gradle/actions/setup-gradle@v6" in workflow
    assert "gradle-version: '8.9'" in workflow
    assert '"platforms;android-35"' in workflow
    assert '"build-tools;34.0.0"' in workflow
    assert ":app:assembleDebug" in workflow
    assert "android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "AIDEN-v0.91.0-debug-apk" in workflow
    assert "sha256sum android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "app-debug.apk.sha256" in workflow
    assert "Verify APK artifact and checksum" in workflow
    assert "test -s android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "sha256sum --check android/app/build/outputs/apk/debug/app-debug.apk.sha256" in workflow


def test_windows_helper_does_not_claim_windows_7_is_supported():
    helper = (ROOT / "android/build_debug_win.bat").read_text(encoding="utf-8")
    assert 'findstr /C:"6.1."' in helper
    assert "Windows 7 may fail" in helper
    assert "Gradle 8.9" in helper
    assert "android-35" in helper
    assert "build-tools\\34.0.0" in helper


def test_build_guide_discloses_unperformed_build_and_windows_7_limit():
    guide = (ROOT / "ANDROID_BUILD_GUIDE_v0_91_AR.md").read_text(encoding="utf-8")
    assert "لم يُنتج APK" in guide
    assert "Windows 7" in guide
    assert "لم يُشغّل GitHub Actions" in guide
