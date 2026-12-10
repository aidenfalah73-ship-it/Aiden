from pathlib import Path


def test_android_back_returns_to_previous_aiden_entry_choice_instead_of_exiting():
    root = Path(__file__).resolve().parents[2]
    source = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")

    assert "import androidx.activity.compose.BackHandler" in source
    assert "BackHandler(enabled = showAccount || (usageMode.isNotBlank() && signedInName.isBlank()))" in source
    assert "usageMode = \"\"" in source
    assert "showAccount = false" in source
    assert "BackHandler(enabled = selectedModule.isNotBlank()) { selectedModule = \"\" }" in source


def test_dashboard_parent_does_not_wrap_vehicle_picker_in_vertical_scroll():
    root = Path(__file__).resolve().parents[2]
    source = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")

    # The dashboard owns its own scrollable vehicle picker. A second parent
    # verticalScroll caused nested Compose scrolling and emulator unresponsiveness.
    assert 'then(if (signedInName.isNotBlank() || (usageMode.isNotBlank() && !showAccount)) Modifier else Modifier.verticalScroll(rememberScrollState()))' in source


def test_emulator_smoke_waits_for_slow_compose_cold_start_before_tapping():
    root = Path(__file__).resolve().parents[2]
    script = (root / "scripts/android-emulator-smoke.sh").read_text(encoding="utf-8")

    assert "wait_for_text()" in script
    assert 'seq 1 18' in script
    assert 'sleep 5' in script
    assert 'wait_for_text "$1"' in script
