from pathlib import Path


def test_empty_approved_vehicle_catalog_has_a_clear_android_message():
    root = Path(__file__).resolve().parents[2]
    source = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")

    assert "options.makes.isEmpty()" in source
    assert "!loadingOptions && options.makes.isEmpty() && vehicleError.isBlank()" in source
    assert "لا توجد حالياً سيارات معتمدة في قاعدة البيانات" in source
    assert "سجلات المسودة لا تظهر ضمن الاستخدام المجاني" in source
