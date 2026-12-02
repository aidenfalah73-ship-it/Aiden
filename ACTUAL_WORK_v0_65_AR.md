# AIDEN v0.65 — تقرير العمل الفعلي

## المهمة المنفذة
إضافة مزامنة دورية لأحداث سحب المصادر في Android باستخدام AndroidX WorkManager، مع الاعتماد على جلسة محفوظة مشفرة بدلاً من Access Token الموجود مؤقتاً في واجهة Compose.

## التغييرات
- إضافة `WithdrawalSyncScheduler.kt` لجدولة عمل دوري فريد كل 6 ساعات، بشرط توفر اتصال شبكة، وبسياسة إعادة محاولة exponential backoff تبدأ من 30 ثانية.
- إضافة `WithdrawalSyncWorker.kt` لتجديد Access Token من `/v1/auth/refresh`، وحفظ Refresh Token الدوّار فور استلامه، ثم تشغيل `WithdrawalSyncClient` لسحب أحداث المصادر.
- إضافة `AuthApi.refresh()` و`RefreshResult` لاستخدام عقد refresh الموجود في Backend.
- إضافة `TokenVault.withSessionLock` لتسلسل تدوير Refresh Token مع عمليات تسجيل الخروج/تغيير الجلسة داخل عملية التطبيق.
- جدولة العمل عند وجود جلسة محفوظة بعد تشغيل التطبيق، وبعد نجاح تسجيل الدخول.
- إلغاء العمل الدوري عند تسجيل الخروج، أو عند غياب الجلسة، أو عند رفض المصادقة 401/403.
- أخطاء الشبكة وHTTP 408/429/5xx تعيد المحاولة؛ أخطاء إعداد عنوان API أو الأخطاء الدائمة لا تتحول إلى تخطي صامت.
- تحديث Android `versionCode=65` و`versionName=0.65.0`.
- استخدام WorkManager 2.12.0 وفق صفحة إصدارات Android الرسمية؛ التطبيق يحدد `minSdk=26` بينما WorkManager 2.12 يتطلب API 24 أو أحدث.

## الاختبارات المنفذة
- `pytest -q`: 107 passed و3 subtests ضمن مجموعة backend المحددة في `pytest.ini`.
- `pytest -q test_android_withdrawal_workmanager_v0_65.py`: 6 passed.
- اختبار Kotlin منفصل للملفات الفعلية `AuthApi.kt` و`TokenVault.kt` و`WithdrawalSyncScheduler.kt` و`WithdrawalSyncWorker.kt` باستخدام `kotlinc` مع stubs محلية لواجهات Android وWorkManager وJSON: نجح.
- اختبارات العقد تحققت من جدولة العمل الفريد، شرط الشبكة، interval ست ساعات، backoff، refresh token rotation، وتفعيل/إلغاء الجدولة في دورة الجلسة.

## القيود والمخاطر المعروفة
- لم يتم تشغيل Gradle أو بناء APK: لا يوجد Gradle wrapper أو Gradle executable أو Android SDK مضبوط في البيئة.
- فحص Kotlin استخدم stubs، وليس مكتبة WorkManager الفعلية أو Android framework runtime.
- لم يتم اختبار worker على جهاز حقيقي أو عبر خادم HTTPS منشور.
- Backend الحالي يدوّر Refresh Token عند كل refresh ويرفض إعادة استخدام الرمز السابق. توجد نافذة فشل صغيرة إذا نجح تدوير الرمز على الخادم ثم انقطعت العملية قبل حفظ الرمز الجديد محلياً؛ قد يؤدي تكرار الرمز القديم إلى إبطال الجلسة وفق سياسة الخادم. حفظ الرمز الجديد فور الاستجابة وتقليل عدد مرات التجديد يخففان الخطر ولا يلغِيانه. يلزم تصميم idempotency/recovery على Backend قبل اعتماد هذا المسار إنتاجياً.
- WorkManager جدولة تقريبية؛ قد يتأخر التنفيذ بسبب Doze أو قيود النظام أو غياب الشبكة، ولا يضمن التنفيذ في ساعة ثابتة.
- لم تتغير أي بيانات فنية للسيارات أو أكواد DTC أو قيم فيوزات أو مواصفات حساسات أو pinouts.

## الملفات المعدلة/المضافة
- `android/app/build.gradle.kts`
- `android/app/src/main/java/iq/aiden/app/MainActivity.kt`
- `android/app/src/main/java/iq/aiden/app/auth/AuthApi.kt`
- `android/app/src/main/java/iq/aiden/app/auth/TokenVault.kt`
- `android/app/src/main/java/iq/aiden/app/auth/WithdrawalSyncScheduler.kt` (جديد)
- `android/app/src/main/java/iq/aiden/app/auth/WithdrawalSyncWorker.kt` (جديد)
- `test_android_withdrawal_workmanager_v0_65.py` (جديد)
- `WORKMANAGER_WITHDRAWAL_SYNC_CONTRACT_v0_65.json` (جديد)
- `README_v0_65_AR.md` و`AIDEN_v0_65_RELEASE_NOTE_AR.md` و`TEST_RESULTS_v0_65.txt` و`MANIFEST_v0_65.json` (جديد)
