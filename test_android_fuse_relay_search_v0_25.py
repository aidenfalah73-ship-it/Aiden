from pathlib import Path

ROOT = Path(__file__).parent
MAIN = ROOT / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt'

def test_fuse_relay_search_ui_exists():
    source = MAIN.read_text(encoding='utf-8')
    assert 'var searchQuery by remember { mutableStateOf("") }' in source
    assert 'ابحث برقم الفيوز أو الوظيفة أو العلبة' in source
    assert 'ابحث برقم الريليه أو الوظيفة أو الموضع' in source
    assert 'filteredFuses = data.fuses.filter' in source
    assert 'filteredRelays = data.relays.filter' in source
    assert 'ماكو نتائج تطابق البحث.' in source

def test_search_is_limited_to_returned_approved_records():
    source = MAIN.read_text(encoding='utf-8')
    assert 'data.fuses.filter' in source and 'data.relays.filter' in source
    assert 'تُعرض السجلات المنشورة والمعتمدة لهذه التهيئة فقط' in source
