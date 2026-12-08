from pathlib import Path


def test_android_back_returns_to_previous_aiden_entry_choice_instead_of_exiting():
    root = Path(__file__).resolve().parents[2]
    source = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")

    assert "import androidx.activity.compose.BackHandler" in source
    assert "BackHandler(enabled = showAccount || (usageMode.isNotBlank() && signedInName.isBlank()))" in source
    assert "usageMode = \"\"" in source
    assert "showAccount = false" in source
    assert "BackHandler(enabled = selectedModule.isNotBlank()) { selectedModule = \"\" }" in source
