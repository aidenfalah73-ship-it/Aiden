from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_android_build_toolchain_is_consistent_across_project_and_ci():
    app_gradle = _read("android/app/build.gradle.kts")
    root_gradle = _read("android/build.gradle.kts")
    workflow = _read(".github/workflows/android-debug-apk.yml")

    assert "compileSdk = 35" in app_gradle
    assert "targetSdk = 35" in app_gradle
    assert "minSdk = 26" in app_gradle
    assert "com.android.application\") version \"8.7.3\"" in root_gradle
    assert "java-version: '17'" in workflow
    assert "gradle-version: '8.9'" in workflow
    assert 'sdkmanager "platforms;android-35" "build-tools;34.0.0"' in workflow
    assert ":app:assembleDebug" in workflow


def test_android_ci_checks_and_uploads_nonempty_apk_with_checksum():
    workflow = _read(".github/workflows/android-debug-apk.yml")
    assert "sha256sum android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "test -s android/app/build/outputs/apk/debug/app-debug.apk" in workflow
    assert "sha256sum --check android/app/build/outputs/apk/debug/app-debug.apk.sha256" in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "if-no-files-found: error" in workflow


def test_android_artifact_label_matches_application_version():
    app_gradle = _read("android/app/build.gradle.kts")
    workflow = _read(".github/workflows/android-debug-apk.yml")
    version = re.search(r'versionName\s*=\s*"([^"]+)"', app_gradle)
    artifact = re.search(r'name:\s*AIDEN-([\w.-]+)-debug-apk', workflow)
    assert version is not None
    assert artifact is not None
    assert artifact.group(1).removeprefix("v") == version.group(1)


def test_android_api_endpoint_is_not_hardcoded_to_a_fake_or_insecure_host():
    app_gradle = _read("android/app/build.gradle.kts")
    api_config = _read("android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt")
    manifest = _read("android/app/src/main/AndroidManifest.xml")
    assert 'providers.gradleProperty("AIDEN_API_BASE_URL")' in app_gradle
    assert 'providers.environmentVariable("AIDEN_API_BASE_URL")' in app_gradle
    assert "aiden-backend-production.up.railway.app" in app_gradle
    assert 'equals("https", ignoreCase = true)' in api_config
    assert 'equals("example.invalid", ignoreCase = true)' in api_config
    assert 'android:usesCleartextTraffic="false"' in manifest


def test_emulator_smoke_test_waits_for_online_booted_device_before_install():
    workflow = _read(".github/workflows/android-debug-apk.yml")
    assert "api-level: 30" in workflow
    smoke_script = _read("scripts/android-emulator-smoke.sh")
    assert "sys.boot_completed" in smoke_script
    assert "timeout 120s adb install -r" in smoke_script
    assert "bash scripts/android-emulator-smoke.sh" in workflow
    assert "scripts/android-emulator-smoke.sh" in workflow
