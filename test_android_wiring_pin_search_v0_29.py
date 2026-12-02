from pathlib import Path

p = Path('android/app/src/main/java/iq/aiden/app/MainActivity.kt')
s = p.read_text(encoding='utf-8')
checks = {
    'pin search state': 'var pinQuery by remember { mutableStateOf("") }' in s,
    'search field label': 'بحث داخل الفيش والأطراف والوظائف' in s,
    'connector and pin filtering': 'pin.connector, pin.pin, pin.function, pin.color, pin.circuit' in s,
    'diagram system/title filtering': 'diagram.system, diagram.title' in s,
    'empty search feedback': 'لم نعثر على تطابق ضمن المخططات المعتمدة.' in s,
    'source attribution retained': 'pin.sourceTitle} — ${pin.publisher}' in s,
    'safety notice retained': 'data.safety' in s,
}
for name, ok in checks.items():
    print(('PASS' if ok else 'FAIL') + ' ' + name)
assert all(checks.values())
print(f'{sum(checks.values())}/{len(checks)} checks passed')
