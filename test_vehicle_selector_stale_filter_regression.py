from pathlib import Path

SOURCE = Path(__file__).parent / "android/app/src/main/java/iq/aiden/app/MainActivity.kt"


def test_vehicle_option_reload_accepts_explicit_filter_snapshot():
    text = SOURCE.read_text(encoding="utf-8")
    assert "fun reloadOptions(" in text
    assert "makeFilter: String?, modelFilter: String?, yearFilter: String?" in text
    assert "vehicleApi.options(accessToken, makeFilter, modelFilter, yearFilter, engineFilter, marketFilter)" in text


def test_vehicle_selector_reloads_using_newly_selected_values():
    text = SOURCE.read_text(encoding="utf-8")
    assert "val nextMake = if (picker == \"make\") option else make" in text
    assert "val nextModel = when (picker)" in text
    assert "val nextYear = when (picker)" in text
    assert "val nextEngine = when (picker)" in text
    assert "val nextMarket = when (picker)" in text
    assert "reloadOptions(nextMake.ifBlank { null }, nextModel.ifBlank { null }, nextYear.ifBlank { null }," in text


def test_vehicle_selection_invalidates_previous_module_and_confirmation():
    text = SOURCE.read_text(encoding="utf-8")
    block = text[text.index("fun reloadOptions("):text.index("LaunchedEffect(accessToken)")]
    assert "vehicleConfirmed = false" in block
    assert 'selectedModule = ""' in block
