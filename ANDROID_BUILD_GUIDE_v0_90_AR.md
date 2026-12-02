# دليل بناء Android — AIDEN v0.90

## إعداد البناء المثبّت

- Android Gradle Plugin: `8.7.3`
- Gradle: `8.9`
- JDK: `17`
- `compileSdk`: `35`
- Android SDK Platform: `35`
- Android Build Tools: `34.0.0`
- Kotlin Android / Compose: `2.0.21`

## بناء APK عبر GitHub Actions

شغّل workflow **AIDEN Android Debug APK** بعد رفع المشروع إلى GitHub. ينفذ البناء:

`gradle --no-daemon --stacktrace --warning-mode all -p android :app:assembleDebug`

بعد نجاح البناء، ينشئ workflow ملف `app-debug.apk.sha256` باستخدام `sha256sum`، ثم يرفع APK وملف البصمة معاً ضمن Artifact باسم `AIDEN-v0.90.0-debug-apk` لمدة 14 يوماً.

للتحقق بعد تنزيل الملفين على Linux أو macOS، ضع الملفين في المجلد نفسه وشغّل:

`sha256sum -c app-debug.apk.sha256`

على Windows يمكن استخدام PowerShell:

`(Get-FileHash .\app-debug.apk -Algorithm SHA256).Hash`

قارن الناتج مع قيمة SHA-256 الموجودة في ملف `app-debug.apk.sha256` (احذف اسم الملف والمسافتين من سطر الملف عند المقارنة).

## البناء المحلي على Windows 7

يوجد فاحص/مشغّل `android/build_debug_win.bat`، لكنه لا يضمن توافق سلسلة البناء الحديثة مع Windows 7. المسار الموصى به هو GitHub Actions. يحتاج البناء المحلي إلى JDK 17 وGradle 8.9 وAndroid SDK Platform 35 وBuild Tools 34.0.0.

## حدود التحقق في هذه النسخة

لم يُنتج APK فعلي في بيئة هذه الجلسة. إضافة البصمة إلى workflow وإعداداتها لا تعني أن APK قد بُني فعلياً. لم يُنفذ `assembleDebug`، ولم يُشغّل GitHub Actions لأن المستودع غير موصول بهذه الجلسة؛ لذلك لا يوجد APK فعلي أو بصمة APK ناتجة عن بناء حقيقي بعد.
