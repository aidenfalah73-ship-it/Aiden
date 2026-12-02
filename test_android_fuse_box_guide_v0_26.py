from pathlib import Path

ROOT = Path(__file__).parent
MAIN = ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt"
GRADLE = ROOT / "android/app/build.gradle.kts"


def test_fuse_box_guide_groups_approved_records_by_box_and_location():
    text = MAIN.read_text(encoding="utf-8")
    assert 'Text("دليل علب الفيوزات"' in text
    assert 'data.fuses.groupBy { it.boxName to it.locationType }' in text
    assert 'عدد الفيوزات الموثقة' in text


def test_missing_box_location_is_not_guessed():
    text = MAIN.read_text(encoding="utf-8")
    assert 'غير محدد بالمصدر' in text
    assert 'وصف الموقع التفصيلي غير متوفر في البيانات المعتمدة.' in text
    assert 'الصور غير متاحة ما لم يرفقها مصدر موثق.' in text


def test_version_is_026():
    text = GRADLE.read_text(encoding="utf-8")
    assert 'versionCode = 26' in text
    assert 'versionName = "0.26.0"' in text
