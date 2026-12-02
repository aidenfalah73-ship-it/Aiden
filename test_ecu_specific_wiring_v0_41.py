from pathlib import Path
ROOT = Path(__file__).resolve().parent
backend = (ROOT / 'backend/app/main.py').read_text(encoding='utf-8')
api = (ROOT / 'android/app/src/main/java/iq/aiden/app/auth/WiringApi.kt').read_text(encoding='utf-8')
ui = (ROOT / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
gradle = (ROOT / 'android/app/build.gradle.kts').read_text(encoding='utf-8')
checks = {
    'ECU-specific wiring requires explicit selection': 'status":"ecu_required' in backend and 'ecu_options' in backend,
    'ECU options restricted to approved modules and diagrams': "e.review_state='approved'" in backend and "d.review_state='approved'" in backend,
    'Android parses ECU option identifiers': 'data class EcuOption' in api and 'ecu_options' in api,
    'Android sends selected ECU id': 'body.put("ecu_id", ecuId)' in api,
    'Android exposes ECU choice and reload action': 'رقم ECU من القائمة' in ui and 'تحميل مخططات ECU المحدد' in ui,
    'Android version metadata updated': 'versionCode = 42' in gradle and 'versionName = "0.42.0"' in gradle,
}
for name, ok in checks.items():
    print(('PASS' if ok else 'FAIL') + ' ' + name)
assert all(checks.values())
print(f'{sum(checks.values())}/{len(checks)} checks passed')
