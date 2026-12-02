from pathlib import Path
root = Path(__file__).parent
main = (root/'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
gradle = (root/'android/app/build.gradle.kts').read_text(encoding='utf-8')
checks = {
    'dashboard is shown after successful sign-in': 'AidenDashboard(' in main and 'signedInName = result.displayName' in main,
    'vehicle manufacturer field exists': 'label = { Text("الشركة المصنعة") }' in main,
    'vehicle model field exists': 'label = { Text("الموديل") }' in main,
    'vehicle year field exists': 'label = { Text("سنة الصنع") }' in main,
    'engine identity field exists': 'label = { Text("المحرك / السعة / الرمز") }' in main,
    'market or trim field exists': 'label = { Text("السوق / الفئة") }' in main,
    'technical modules are present': all(x in main for x in ['أكواد الأعطال','علب الفيوزات والريليات','الحساسات وطرق الفحص','المخططات الكهربائية','مساعد AIDEN الذكي']),
    'technical module access is gated by vehicle confirmation': 'if (vehicleConfirmed) key else "VEHICLE_REQUIRED"' in main,
    'unverified content is explicitly withheld': 'لن نعرض أرقاماً أو قيماً غير متحققة' in main,
    'logout still clears local session': 'vault.clear(); signedInName = ""; signedInRole = ""' in main,
    'Android version incremented': 'versionCode = 11' in gradle and 'versionName = "0.11.0"' in gradle,
}
for name, ok in checks.items(): print(('PASS' if ok else 'FAIL') + ' - ' + name)
print(f'RESULT: {sum(checks.values())}/{len(checks)} PASS')
if not all(checks.values()): raise SystemExit(1)
