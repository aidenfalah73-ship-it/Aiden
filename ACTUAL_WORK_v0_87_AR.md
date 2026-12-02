# AIDEN v0.87 — تقرير العمل الفعلي

التاريخ: 2026-12-01  
النسخة الأساسية: AIDEN v0.86

## الهدف

تجهيز مسار واضح وقابل لإعادة التنفيذ لبناء تطبيق Android، مع مراعاة أن جهاز المستخدم Windows 7 وأن بيئة العمل الحالية لا تحتوي Gradle أو Android SDK.

## التغييرات الفعلية

1. إضافة `.github/workflows/android-debug-apk.yml` لبناء Debug APK على GitHub-hosted Ubuntu runner.
2. تثبيت JDK 17 وGradle 8.9 وAndroid SDK Platform 35 وBuild Tools 34.0.0 داخل الـ workflow.
3. رفع `app-debug.apk` كـ Artifact عند نجاح البناء.
4. إضافة `android/build_debug_win.bat` لفحص JDK وGradle وSDK قبل محاولة البناء محلياً، مع تحذير ظاهر عند اكتشاف Windows 7.
5. إضافة `ANDROID_BUILD_GUIDE_v0_87_AR.md` يشرح المتطلبات، الأوامر، إعداد API URL، وحدود التوافق.
6. إضافة اختبارات ثابتة تتحقق من عدم اختلاف نسخة Gradle عن احتياج AGP، ومن وجود مسار حفظ APK، ومن أن التوثيق لا يدّعي إنشاء APK.

## التوافق الموثق

- AGP `8.7.3` يستخدم حد Gradle الأدنى `8.9` حسب جدول توافق Android الرسمي.
- AGP 8.x يتطلب JDK 17.
- AGP 8.7 يدعم API level 35، وBuild Tools الافتراضية لسلسلة 8.7 هي 34.0.0.
- توثيق Gradle الحالي يدرج Windows 10 وWindows 11 ضمن المنصات المدعومة، ولا يدرج Windows 7؛ لذلك لا ندعي دعم Windows 7.

## نتائج التحقق الفعلية

- اختبارات Backend: 155 passed, 3 subtests passed.
- اختبارات تجهيز Android pipeline: 4/4 passed.
- Python compileall: passed.
- فحص بنية YAML: passed.
- فحص الملفات المطلوبة ضمن الحزمة: passed.
- فحص ZIP: passed.

## ما لم يتم

- لم نشغّل GitHub Actions؛ لم يتم إنشاء مستودع أو رفع المشروع إليه.
- لم يتم تنزيل Gradle أو Android SDK داخل بيئة العمل؛ الاتصال الشبكي المباشر من بيئة الحاوية غير متاح.
- لم يتم تنفيذ `assembleDebug`، ولم يتم إنتاج APK.
- لم يتم الاختبار على Windows 7 أو هاتف Android فعلي.
- لم يتم نشر Backend أو تعيين API URL حقيقي.

## نطاق التغييرات

لم تتغير كودات DTC، خطوات التشخيص، مواصفات السيارات، قاعدة البيانات، migrations، أو ميزات التطبيق. v0.87 تجهيز بناء وتوثيق واختبارات ثابتة فقط.
