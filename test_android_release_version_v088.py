from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def test_android_version_metadata_matches_release_and_artifact():
    app = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/android-debug-apk.yml").read_text(encoding="utf-8")
    guide = (ROOT / "ANDROID_BUILD_GUIDE_v0_91_AR.md").read_text(encoding="utf-8")
    assert "versionCode = 91" in app
    assert 'versionName = "0.91.0"' in app
    assert "AIDEN-v0.91.0-debug-apk" in workflow
    assert "AIDEN-v0.91.0-debug-apk" in guide
    assert "0.67.0" not in app + workflow + guide
