# دليل بناء Android — AIDEN v0.91

## إعدادات الإصدار
- Android Gradle Plugin: `8.7.3`
- Gradle: `8.9`
- JDK: `17`
- `compileSdk`: `35`
- Android SDK Platform: `35`
- Build Tools: `34.0.0`
- Kotlin: `2.0.21`
- `versionCode`: `91`
- `versionName`: `0.91.0`

## بناء APK عبر GitHub Actions
شغّل سير العمل `AIDEN Android Debug APK` من Actions بعد رفع المشروع إلى مستودع GitHub. ينفذ السير العمل `:app:assembleDebug`، ثم ينشئ SHA-256، ويتحقق من أن APK وملف البصمة موجودان وغير فارغين، ويتحقق من تطابق البصمة قبل رفعهما كـ Artifact باسم `AIDEN-v0.91.0-debug-apk`.

## التحقق بعد التنزيل
على Linux/macOS:
```sh
sha256sum --check app-debug.apk.sha256
```
على Windows PowerShell:
```powershell
$expected = (Get-Content .\app-debug.apk.sha256).Split(' ')[0]
$actual = (Get-FileHash .\app-debug.apk -Algorithm SHA256).Hash.ToLower()
if ($actual -ne $expected) { throw 'APK SHA-256 mismatch' }
'APK SHA-256 verified'
```

## الحدود
هذا الدليل يصف إعدادات البناء فقط. لا يعني أن APK قد بُني أو اختُبر. في هذه الدورة لم يتوفر Gradle ولا Android SDK، ولم يتم تشغيل GitHub Actions.

لم يُنتج APK في بيئة إعداد هذه النسخة، ولم يُشغّل GitHub Actions بعد. Windows 7 قد لا يكون مناسباً لسلسلة البناء الحديثة؛ يوصى بتشغيل البناء على بيئة Linux مدعومة أو Windows أحدث.
