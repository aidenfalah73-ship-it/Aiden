# AIDEN v0.90 — تقرير العمل الفعلي

التاريخ: 2026-12-01  
النسخة الأساسية: AIDEN v0.89

## التغيير

- رفع Android `versionCode` إلى `90` و`versionName` إلى `0.90.0`.
- تعديل GitHub Actions لإنشاء SHA-256 للـ APK بعد نجاح `assembleDebug`.
- رفع APK وملف `.sha256` معاً ضمن Artifact موحد باسم `AIDEN-v0.90.0-debug-apk`.
- إضافة دليل تحقق للبصمة على Linux/macOS وWindows PowerShell.
- إضافة اختبارات ثابتة لحراسة إعدادات البصمة ومسار رفع الملفين.

## التحقق

- مجموعة Backend: 155 اختباراً ناجحاً و3 اختبارات فرعية ناجحة؛ النتيجة في `TEST_RESULTS_v0_90.txt`.
- اختبارات Android الثابتة: 12 اختباراً ناجحاً؛ النتيجة في `TEST_RESULTS_v0_90.txt`.
- فحص YAML وملفات ZIP.

## الحدود

- لم يُنفذ Gradle `assembleDebug` لعدم توفر Gradle وAndroid SDK محلياً.
- لم يُشغّل GitHub Actions؛ لا يوجد مستودع موصول بهذه الجلسة.
- لا يوجد APK مبني أو SHA-256 لملف APK فعلي.
- لم تتغير قاعدة بيانات السيارات أو القيم الفنية أو migrations أو الميزات الوظيفية.
