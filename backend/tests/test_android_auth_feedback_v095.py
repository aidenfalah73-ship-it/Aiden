"""Regression checks for Android authentication form feedback and release identity."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN_ACTIVITY = ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt"
APP_GRADLE = ROOT / "android/app/build.gradle.kts"
ANDROID_WORKFLOW = ROOT / ".github/workflows/android-debug-apk.yml"


def test_registration_password_rules_are_visible_and_enforced_before_request():
    source = MAIN_ACTIVITY.read_text(encoding="utf-8")
    assert "password.length in 12..128" in source
    assert "كلمة المرور يجب أن تكون من 12 إلى 128 حرفاً." in source
    assert "enabled = !busy && passwordValid" in source


def test_auth_validation_and_duplicate_account_errors_are_not_reported_as_network_failures():
    source = MAIN_ACTIVITY.read_text(encoding="utf-8")
    assert "409 -> \"البريد الإلكتروني أو اسم المستخدم مسجل مسبقاً.\"" in source
    assert "422 -> if (registerMode)" in source
    assert "بيانات التسجيل غير مطابقة للشروط." in source


def test_android_release_identity_matches_ci_artifact_label():
    gradle = APP_GRADLE.read_text(encoding="utf-8")
    workflow = ANDROID_WORKFLOW.read_text(encoding="utf-8")
    assert "versionCode = 95" in gradle
    assert 'versionName = "0.95.0"' in gradle
    assert "AIDEN-v0.95.0-debug-apk" in workflow
